#!/usr/bin/env python3
"""Compile selected, verified project candidates into public resume data."""

from __future__ import annotations

import argparse
import json
from datetime import date
from pathlib import Path
from typing import Any

from project_registry import PROJECTS_DIR, discover_adapters
from render_resume import validate_data
from validate_agent_project_model import load_model
from validate_claim_ledger import load_ledger
from validate_resume_package import validate_candidate_pair, validate_package


BASE_FIELDS = ("profile", "education", "experience", "skills")


def compile_resume(
    base: Any,
    models: list[dict[str, Any]],
    ledger: dict[str, Any],
    adapters: dict[str, dict[str, Any]],
) -> tuple[dict[str, Any] | None, dict[str, Any], list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    if not isinstance(base, dict):
        return None, {}, ["base 根节点必须是对象"], warnings
    output: dict[str, Any] = {}
    for field in BASE_FIELDS:
        if field not in base:
            errors.append(f"base 缺少字段：{field}")
        else:
            output[field] = base[field]
    settings = base.get("project_settings", {})
    if not isinstance(settings, dict):
        errors.append("base.project_settings 必须是以 project_id 为键的对象")
        settings = {}

    package_errors, package_warnings = validate_package(models, ledger, adapters)
    errors.extend(package_errors)
    warnings.extend(package_warnings)
    for index, left in enumerate(models):
        for right in models[index + 1:]:
            pair_errors, pair_warnings = validate_candidate_pair(left, right)
            errors.extend(pair_errors)
            warnings.extend(pair_warnings)

    claims = [item for item in ledger.get("claims", []) if isinstance(item, dict)]
    public_projects: list[dict[str, Any]] = []
    audit_projects: list[dict[str, Any]] = []
    for model in models:
        project_id = model.get("project_id")
        menu = model.get("candidate_menu")
        if not isinstance(menu, dict):
            errors.append(f"{project_id}: 编译简历前必须生成 candidate_menu")
            continue
        selected = [
            item for item in menu.get("items", [])
            if isinstance(item, dict) and item.get("selected") is True
        ]
        project_setting = settings.get(project_id, {})
        if not isinstance(project_setting, dict):
            errors.append(f"base.project_settings.{project_id} 必须是对象")
            project_setting = {}
        public_project = {
            "name": menu.get("project_name", ""),
            "role": project_setting.get("role", ""),
            "dates": project_setting.get("dates", ""),
            "subtitle": menu.get("project_intro", ""),
            "url": project_setting.get("url", ""),
            "bullets": [item.get("resume_bullet", "") for item in selected],
        }
        public_projects.append(public_project)

        audit_items: list[dict[str, Any]] = []
        for item in selected:
            refs = set(item.get("artifact_refs", []))
            source_points = set(item.get("source_point_refs", []))
            source_evidence = set(item.get("source_evidence_refs", []))
            matches = [
                claim for claim in claims
                if claim.get("project_id") == project_id
                and claim.get("verification_status") == "confirmed"
                and "resume_final" in claim.get("allowed_uses", [])
                and claim.get("candidate_wording") == item.get("resume_bullet")
                and set(claim.get("artifact_refs", [])) == refs
                and source_points.issubset(set(claim.get("support_points", [])))
                and source_evidence.issubset({
                    source.get("location")
                    for source in claim.get("sources", [])
                    if isinstance(source, dict)
                })
            ]
            if len(matches) != 1:
                errors.append(
                    f"{project_id}/{item.get('id', 'unknown')}: 必须且只能匹配一个同文、同 Artifact、同 Resume Point 与同源码证据的 confirmed resume_final Claim"
                )
                continue
            audit_items.append({
                "candidate_id": item.get("id"),
                "claim_id": matches[0].get("id"),
                "artifact_refs": item.get("artifact_refs", []),
                "source_point_refs": item.get("source_point_refs", []),
                "source_evidence_refs": item.get("source_evidence_refs", []),
                "source_fidelity": item.get("source_fidelity", {}),
                "resume_bullet": item.get("resume_bullet"),
            })
        audit_projects.append({
            "project_id": project_id,
            "public_project_name": menu.get("project_name"),
            "selected_items": audit_items,
        })

    output["projects"] = public_projects
    resume_text = "\n".join(
        [str(project.get("name", "")) for project in public_projects]
        + [str(bullet) for project in public_projects for bullet in project.get("bullets", [])]
    )
    final_package_errors, final_package_warnings = validate_package(models, ledger, adapters, resume_text)
    errors.extend(final_package_errors)
    warnings.extend(final_package_warnings)
    errors.extend(validate_data(output))
    audit = {
        "schema_version": 1,
        "generated_at": date.today().isoformat(),
        "source": "selected candidate_menu items gated by exact confirmed resume_final Claims",
        "projects": audit_projects,
        "warnings": sorted(set(warnings)),
    }
    return (None if errors else output), audit, sorted(set(errors)), sorted(set(warnings))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="把候选菜单与 Claim 账本编译为公开简历数据。")
    parser.add_argument("--base", required=True, type=Path)
    parser.add_argument("--model", action="append", required=True, type=Path)
    parser.add_argument("--ledger", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--audit", type=Path)
    parser.add_argument("--projects-dir", type=Path, default=PROJECTS_DIR)
    args = parser.parse_args(argv)

    errors: list[str] = []
    warnings: list[str] = []
    adapters, adapter_errors, adapter_warnings = discover_adapters(args.projects_dir, verify_hash=True)
    errors.extend(adapter_errors)
    warnings.extend(adapter_warnings)
    try:
        base = json.loads(args.base.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        print(f"FAIL base read failed: {exc}")
        return 1
    models: list[dict[str, Any]] = []
    for path in args.model:
        model, _, model_errors, model_warnings = load_model(path, adapters)
        errors.extend(f"{path}: {item}" for item in model_errors)
        warnings.extend(f"{path}: {item}" for item in model_warnings)
        if isinstance(model, dict):
            models.append(model)
    ledger, _, ledger_errors, ledger_warnings = load_ledger(args.ledger, adapters)
    errors.extend(f"{args.ledger}: {item}" for item in ledger_errors)
    warnings.extend(f"{args.ledger}: {item}" for item in ledger_warnings)
    if errors or not isinstance(ledger, dict):
        for warning in warnings:
            print(f"WARN {warning}")
        for error in errors:
            print(f"FAIL {error}")
        return 1

    output, audit, compile_errors, compile_warnings = compile_resume(base, models, ledger, adapters)
    errors.extend(compile_errors)
    warnings.extend(compile_warnings)
    for warning in sorted(set(warnings)):
        print(f"WARN {warning}")
    if errors or output is None:
        for error in sorted(set(errors)):
            print(f"FAIL {error}")
        return 1
    input_paths = {args.base.resolve(), args.ledger.resolve(), *(path.resolve() for path in args.model)}
    output_path = args.output.resolve()
    audit_path = args.audit.resolve() if args.audit else None
    if output_path in input_paths:
        print("FAIL 输出不能覆盖输入文件")
        return 1
    if audit_path is not None and (audit_path in input_paths or audit_path == output_path):
        print("FAIL 审计文件不能覆盖输入文件或公开输出")
        return 1
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if args.audit:
        args.audit.parent.mkdir(parents=True, exist_ok=True)
        args.audit.write_text(json.dumps(audit, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"compiled resume data: {args.output}")
    if args.audit:
        print(f"wrote generation audit: {args.audit}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
