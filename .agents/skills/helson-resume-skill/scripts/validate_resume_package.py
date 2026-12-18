#!/usr/bin/env python3
"""Cross-validate project models, the shared ledger, and paste-ready text."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

from project_registry import PROJECTS_DIR, discover_adapters
from validate_agent_project_model import load_model
from validate_claim_ledger import load_ledger


COMPLETION_WORDS = re.compile(r"实现了|构建了|开发了|部署了|交付了|完成了|打通了|落地了|投入使用")
PRODUCTION_WORDS = re.compile(r"上线|投产|生产环境|线上运行|实际提升|实际降低|业务提升")
VALIDATION_WORDS = re.compile(r"验证了|完成验证|经验证")
VALIDATION_EVIDENCE = re.compile(r"测试|验证|trace|benchmark|test|eval", re.IGNORECASE)
PRODUCTION_EVIDENCE = re.compile(r"生产|上线|部署记录|监控|production", re.IGNORECASE)
OWNER_WORDS = re.compile(r"主导|负责人|Owner|owner|0\s*[→到-]\s*1")
INTERNAL_MARKERS = re.compile(
    r"\b(?:claim-|artifact-|route_id|L[0-4]|R\d{1,2}|H\d{1,2}|RT\d{1,2}|S\d{1,2})\b|"
    r"Artifact Status|Ownership|Scenario Extension|Design-only|\[待补|【待补"
)
STATUS_RANK = {"Design-only": 0, "Scenario Extension": 1, "Prototype": 2, "Implemented": 3}
SOURCE_BRANDS = re.compile(r"Mini\s*Claw|Miniclaw|Craft\s*Agents|CraftAgents", re.IGNORECASE)
TECH_STACK_FIELD = re.compile(r"^\s*(?:#{1,6}\s*)?技术栈\s*[:：]?", re.MULTILINE)
STAR_LABEL = re.compile(
    r"(?:^|[\s；;。])(?:S|T|A|R|Situation|Task|Action|Result)\s*[:：]", re.IGNORECASE
)
BOLD_SUMMARY = re.compile(r"\*\*([^*\n]+)\*\*")
SLASH = re.compile(r"[/／]")


def validate_package(
    models: list[Any], ledger: Any, adapters: dict[str, dict[str, Any]], resume_text: str | None = None
) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    artifact_map: dict[tuple[str, str], dict[str, Any]] = {}
    model_by_project: dict[str, dict[str, Any]] = {}
    seen_projects: set[str] = set()
    for model_index, model in enumerate(models):
        if not isinstance(model, dict):
            errors.append(f"models[{model_index}] 必须是对象")
            continue
        project_id = model.get("project_id")
        if project_id in seen_projects:
            errors.append(f"重复的项目模型: {project_id!r}")
        if isinstance(project_id, str):
            seen_projects.add(project_id)
            model_by_project[project_id] = model
        for artifact in model.get("artifacts", []):
            if isinstance(artifact, dict) and isinstance(artifact.get("id"), str):
                key = (project_id, artifact["id"])
                if key in artifact_map:
                    errors.append(f"重复 Artifact: {key}")
                artifact_map[key] = artifact

    if not isinstance(ledger, dict):
        return errors + ["ledger 必须是对象"], warnings
    for index, claim in enumerate(ledger.get("claims", [])):
        if not isinstance(claim, dict):
            continue
        path = f"claims[{index}]"
        project_id = claim.get("project_id")
        refs = claim.get("artifact_refs", [])
        linked: list[dict[str, Any]] = []
        for ref in refs if isinstance(refs, list) else []:
            artifact = artifact_map.get((project_id, ref))
            if artifact is None:
                other_projects = [pid for pid, aid in artifact_map if aid == ref and pid != project_id]
                if other_projects:
                    errors.append(f"{path}.artifact_refs 跨项目引用 {ref!r}: {other_projects}")
                else:
                    errors.append(f"{path}.artifact_refs 引用未知 Artifact: {ref!r}")
            else:
                linked.append(artifact)
        final = "resume_final" in claim.get("allowed_uses", [])
        if final and project_id not in seen_projects:
            errors.append(f"{path}: resume_final Claim 缺少项目模型 {project_id!r}")
        if final and not linked:
            errors.append(f"{path}: resume_final Claim 必须引用至少一个有效 Artifact")
            continue
        if not linked:
            continue
        weakest = min(linked, key=lambda item: STATUS_RANK.get(item.get("artifact_status"), -1))
        status = weakest.get("artifact_status")
        wording = str(claim.get("candidate_wording", ""))
        evidence_text = " ".join(
            str(value)
            for artifact in linked
            for value in artifact.get("artifact_evidence", [])
        )
        if final and claim.get("verification_status") != "confirmed":
            errors.append(f"{path}: resume_final Claim 必须 confirmed")
        if final and any(artifact.get("ownership") == "unknown" for artifact in linked):
            errors.append(f"{path}: ownership 未确认的 Artifact 不能进入 resume_final")
        if final and any(artifact.get("agent_relevance") == "ordinary_infra" for artifact in linked):
            errors.append(f"{path}: ordinary_infra 不能作为 Agent 核心 resume_final Claim")
        if status in {"Scenario Extension", "Design-only"} and COMPLETION_WORDS.search(wording):
            errors.append(f"{path}: {status} 不能使用完成式实现动词")
        if status != "Implemented" and PRODUCTION_WORDS.search(wording):
            errors.append(f"{path}: {status} 不能声称生产上线或实际业务提升")
        if status in {"Scenario Extension", "Design-only"} and VALIDATION_WORDS.search(wording) and not VALIDATION_EVIDENCE.search(evidence_text):
            errors.append(f"{path}: 缺少测试/Trace/Benchmark 证据时不能声称已验证")
        if status == "Prototype" and COMPLETION_WORDS.search(wording):
            warnings.append(f"{path}: Prototype 建议使用“搭建原型/打通局部链路”而非完成式措辞")
        if status == "Implemented" and PRODUCTION_WORDS.search(wording) and not PRODUCTION_EVIDENCE.search(evidence_text):
            errors.append(f"{path}: Implemented 不等于生产落地，缺少生产证据")
        if OWNER_WORDS.search(wording) and any(artifact.get("ownership") != "owner" for artifact in linked):
            errors.append(f"{path}: Artifact Ownership 不足以支撑 Owner/主导表述")

    if resume_text is not None:
        matches = sorted(set(match.group(0) for match in INTERNAL_MARKERS.finditer(resume_text)))
        if matches:
            errors.append(f"可贴简历包含内部标记或待补占位符: {matches}")
        if SOURCE_BRANDS.search(resume_text):
            errors.append("可贴简历不得直接使用源码项目品牌或写成平台二次扩展")
        if TECH_STACK_FIELD.search(resume_text):
            errors.append("可贴简历不得单列技术栈字段")
        if STAR_LABEL.search(resume_text):
            errors.append("可贴简历不得显示 STAR 标签")

        selected_candidates: list[tuple[str, dict[str, Any]]] = []
        for project_id, model in model_by_project.items():
            menu = model.get("candidate_menu")
            if not isinstance(menu, dict):
                errors.append(f"{project_id}: 生成可贴简历前必须提供 candidate_menu")
                continue
            project_name = menu.get("project_name")
            if isinstance(project_name, str) and project_name not in resume_text:
                errors.append(f"可贴简历缺少生成后的项目名：{project_name}")
            for item in menu.get("items", []):
                if isinstance(item, dict) and item.get("selected") is True:
                    selected_candidates.append((project_id, item))

        claims = [claim for claim in ledger.get("claims", []) if isinstance(claim, dict)]
        for project_id, item in selected_candidates:
            bullet = item.get("resume_bullet")
            if isinstance(bullet, str) and bullet not in resume_text:
                errors.append(f"可贴简历缺少已选择候选：{item.get('id', 'unknown')}")
            candidate_refs = set(item.get("artifact_refs", []))
            source_points = set(item.get("source_point_refs", []))
            source_evidence = set(item.get("source_evidence_refs", []))
            matching_claims = [
                claim for claim in claims
                if claim.get("project_id") == project_id
                and claim.get("verification_status") == "confirmed"
                and "resume_final" in claim.get("allowed_uses", [])
                and claim.get("candidate_wording") == bullet
                and set(claim.get("artifact_refs", [])) == candidate_refs
                and source_points.issubset(set(claim.get("support_points", [])))
                and source_evidence.issubset({
                    source.get("location")
                    for source in claim.get("sources", [])
                    if isinstance(source, dict)
                })
            ]
            if not matching_claims:
                errors.append(
                    f"{project_id}/{item.get('id', 'unknown')}: 已选择候选缺少措辞、Artifact、Resume Point 与源码证据完全一致的 confirmed resume_final Claim"
                )

        summaries = BOLD_SUMMARY.findall(resume_text)
        normalized = [re.sub(r"\s+", "", summary).casefold() for summary in summaries]
        if len(normalized) != len(set(normalized)):
            errors.append("可贴简历存在重复黑体摘要")
        slash_summaries = [summary for summary in summaries if SLASH.search(summary)]
        if slash_summaries:
            errors.append(f"可贴简历黑体摘要禁止使用斜杠：{slash_summaries}")
    return errors, warnings


def validate_candidate_pair(left: Any, right: Any) -> tuple[list[str], list[str]]:
    """Compare project menus to prevent two adapters from producing the same resume."""
    errors: list[str] = []
    warnings: list[str] = []
    left_menu = left.get("candidate_menu") if isinstance(left, dict) else None
    right_menu = right.get("candidate_menu") if isinstance(right, dict) else None
    if not isinstance(left_menu, dict) or not isinstance(right_menu, dict):
        return ["对比模型都必须包含 candidate_menu"], warnings
    if left_menu.get("project_name") == right_menu.get("project_name"):
        errors.append("两个项目不得使用相同项目名")

    def values(menu: dict[str, Any], field: str) -> set[str]:
        return {
            re.sub(r"\s+", "", str(item.get(field, ""))).casefold()
            for item in menu.get("items", [])
            if isinstance(item, dict) and str(item.get(field, "")).strip()
        }

    duplicate_titles = values(left_menu, "summary_title") & values(right_menu, "summary_title")
    if duplicate_titles:
        errors.append(f"两个项目存在相同候选摘要：{sorted(duplicate_titles)}")
    if values(left_menu, "resume_bullet") & values(right_menu, "resume_bullet"):
        errors.append("两个项目存在完全相同的候选 Bullet")
    duplicate_mechanisms = values(left_menu, "distinctive_mechanism") & values(right_menu, "distinctive_mechanism")
    if duplicate_mechanisms:
        warnings.append(f"两个项目存在相同差异化机制描述，请人工复核：{sorted(duplicate_mechanisms)}")
    return errors, warnings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="联合校验 Project Model、Claim Ledger 和简历文本。")
    parser.add_argument("model", type=Path)
    parser.add_argument("ledger", type=Path)
    parser.add_argument("--additional-model", action="append", type=Path, default=[])
    parser.add_argument("--resume", type=Path)
    parser.add_argument("--projects-dir", type=Path, default=PROJECTS_DIR)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    adapters, adapter_errors, adapter_warnings = discover_adapters(args.projects_dir, verify_hash=False)
    models: list[Any] = []
    errors = list(adapter_errors)
    warnings = list(adapter_warnings)
    for path in [args.model, *args.additional_model]:
        document, _, model_errors, model_warnings = load_model(path, adapters)
        errors.extend(f"{path}: {item}" for item in model_errors)
        warnings.extend(f"{path}: {item}" for item in model_warnings)
        if document is not None:
            models.append(document)
    ledger, _, ledger_errors, ledger_warnings = load_ledger(args.ledger, adapters)
    errors.extend(f"{args.ledger}: {item}" for item in ledger_errors)
    warnings.extend(f"{args.ledger}: {item}" for item in ledger_warnings)
    resume_text = None
    if args.resume:
        try:
            resume_text = args.resume.read_text(encoding="utf-8-sig")
        except OSError as exc:
            errors.append(f"无法读取 {args.resume}: {exc}")
    if ledger is not None:
        package_errors, package_warnings = validate_package(models, ledger, adapters, resume_text)
        errors.extend(package_errors)
        warnings.extend(package_warnings)
        for index, left in enumerate(models):
            for right in models[index + 1:]:
                if "candidate_menu" not in left and "candidate_menu" not in right:
                    continue
                pair_errors, pair_warnings = validate_candidate_pair(left, right)
                errors.extend(f"candidate_pair: {item}" for item in pair_errors)
                warnings.extend(f"candidate_pair: {item}" for item in pair_warnings)
    result = {"ok": not errors, "errors": errors, "warnings": warnings}
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"resume package validation: {'passed' if not errors else 'failed'}")
        for warning in warnings:
            print(f"  WARN  {warning}")
        for error in errors:
            print(f"  FAIL  {error}")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
