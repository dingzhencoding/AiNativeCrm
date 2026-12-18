#!/usr/bin/env python3
"""Measure Resume Point -> Artifact -> Candidate -> Claim fidelity and coverage."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from project_registry import PROJECTS_DIR, discover_adapters
from source_fidelity import load_resume_points, normalize
from validate_agent_project_model import validate_model
from validate_claim_ledger import validate_ledger
from validate_resume_package import validate_package


def _read(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def _public_text(path: Path) -> str:
    raw = path.read_text(encoding="utf-8-sig")
    try:
        document = json.loads(raw)
    except json.JSONDecodeError:
        return raw
    values: list[str] = []

    def visit(value: Any) -> None:
        if isinstance(value, str):
            values.append(value)
        elif isinstance(value, list):
            for item in value:
                visit(item)
        elif isinstance(value, dict):
            for item in value.values():
                visit(item)

    visit(document)
    return "\n".join(values)


def _project_audit(model: dict[str, Any], adapter: dict[str, Any], claims: list[dict[str, Any]]) -> dict[str, Any]:
    points, point_errors = load_resume_points(adapter)
    artifacts = [value for value in model.get("artifacts", []) if isinstance(value, dict)]
    menu = model.get("candidate_menu", {})
    candidates = [value for value in menu.get("items", []) if isinstance(value, dict)] if isinstance(menu, dict) else []
    reviewed = set(model.get("source_review", {}).get("reviewed_point_ids", []))
    mapped = {
        point
        for artifact in artifacts
        for point in artifact.get("support_points", [])
        if point in points
    }
    candidate_points = {
        point
        for item in candidates
        for point in item.get("source_point_refs", [])
        if point in points
    }
    selected = [item for item in candidates if item.get("selected") is True]
    project_claims = [claim for claim in claims if claim.get("project_id") == model.get("project_id")]
    claim_by_wording = {claim.get("candidate_wording"): claim for claim in project_claims}
    selected_details = []
    for item in selected:
        fidelity = item.get("source_fidelity", {})
        teaching = normalize(item.get("teaching_bullet", ""))
        resume = normalize(item.get("resume_bullet", ""))
        source_facts = fidelity.get("source_facts", [])
        resume_facts = fidelity.get("resume_facts", [])
        claim = claim_by_wording.get(item.get("resume_bullet"))
        selected_details.append({
            "candidate_id": item.get("id"),
            "source_point_refs": item.get("source_point_refs", []),
            "source_evidence_refs": item.get("source_evidence_refs", []),
            "teaching_chars": len(item.get("teaching_bullet", "")),
            "resume_chars": len(item.get("resume_bullet", "")),
            "source_fact_count": len(source_facts),
            "resume_fact_count": len(resume_facts),
            "teaching_fact_retention": sum(normalize(fact) in teaching for fact in source_facts),
            "resume_fact_retention": sum(normalize(fact) in resume for fact in resume_facts),
            "claim_linked": bool(claim),
            "claim_source_points_linked": bool(claim) and set(item.get("source_point_refs", [])).issubset(set(claim.get("support_points", []))),
            "claim_evidence_linked": bool(claim) and set(item.get("source_evidence_refs", [])).issubset({source.get("location") for source in claim.get("sources", []) if isinstance(source, dict)}),
        })
    total = len(points)
    return {
        "project_id": model.get("project_id"),
        "resume_points_total": total,
        "resume_points_reviewed": len(reviewed & set(points)),
        "resume_points_mapped_to_artifact": len(mapped),
        "resume_points_represented_in_candidate_menu": len(candidate_points),
        "artifact_count": len(artifacts),
        "candidate_count": len(candidates),
        "selected_candidate_count": len(selected),
        "claim_count": len(project_claims),
        "inventory_coverage": round(len(mapped) / total, 4) if total else 0,
        "review_coverage": round(len(reviewed & set(points)) / total, 4) if total else 0,
        "candidate_source_coverage": round(len(candidate_points) / total, 4) if total else 0,
        "point_parse_errors": point_errors,
        "selected_details": selected_details,
    }


def audit(models: list[dict[str, Any]], ledger: dict[str, Any], adapters: dict[str, dict[str, Any]], resume_text: str | None) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []
    for model in models:
        _, model_errors, model_warnings = validate_model(model, adapters)
        errors.extend(f"{model.get('project_id')}: {value}" for value in model_errors)
        warnings.extend(f"{model.get('project_id')}: {value}" for value in model_warnings)
    _, ledger_errors, ledger_warnings = validate_ledger(ledger, adapters)
    errors.extend(ledger_errors)
    warnings.extend(ledger_warnings)
    package_errors, package_warnings = validate_package(models, ledger, adapters, resume_text)
    errors.extend(package_errors)
    warnings.extend(package_warnings)
    claims = [value for value in ledger.get("claims", []) if isinstance(value, dict)]
    projects = [
        _project_audit(model, adapters[model["project_id"]], claims)
        for model in models
        if model.get("project_id") in adapters
    ]
    for project in projects:
        model = next((value for value in models if value.get("project_id") == project["project_id"]), {})
        provenance = model.get("generation_provenance")
        if not isinstance(provenance, dict):
            errors.append(f"{project['project_id']}: 真实验收缺少 generation_provenance")
        elif provenance.get("uses_test_fixtures") is not False or provenance.get("kind") == "test_fixture":
            errors.append(f"{project['project_id']}: 测试夹具不得参与真实来源保真验收")
        if project["review_coverage"] != 1.0 or project["inventory_coverage"] != 1.0:
            errors.append(f"{project['project_id']}: Resume Point 审阅或 Artifact Inventory 覆盖率不是 100%")
        for detail in project["selected_details"]:
            if detail["teaching_fact_retention"] != detail["source_fact_count"]:
                errors.append(f"{project['project_id']}/{detail['candidate_id']}: Teaching Bullet 丢失来源事实")
            if detail["resume_fact_retention"] != detail["resume_fact_count"]:
                errors.append(f"{project['project_id']}/{detail['candidate_id']}: Resume Bullet 丢失保留事实")
            if not all((detail["claim_linked"], detail["claim_source_points_linked"], detail["claim_evidence_linked"])):
                errors.append(f"{project['project_id']}/{detail['candidate_id']}: Candidate -> Claim 链不完整")
    return {
        "schema_version": 1,
        "chain": "Resume Point -> Artifact -> Candidate -> Claim",
        "passed": not errors,
        "projects": projects,
        "errors": errors,
        "warnings": warnings,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="审计 Resume Point 到 Claim 的覆盖率与信息保真度。")
    parser.add_argument("--model", action="append", required=True, type=Path)
    parser.add_argument("--ledger", required=True, type=Path)
    parser.add_argument("--resume", type=Path, help="公开 resume-data.json 或可贴简历文本")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--projects-dir", type=Path, default=PROJECTS_DIR)
    args = parser.parse_args()
    adapters, adapter_errors, adapter_warnings = discover_adapters(args.projects_dir, verify_hash=True)
    models = [_read(path) for path in args.model]
    ledger = _read(args.ledger)
    resume_text = _public_text(args.resume) if args.resume else None
    result = audit(models, ledger, adapters, resume_text)
    result["errors"] = adapter_errors + result["errors"]
    result["warnings"] = adapter_warnings + result["warnings"]
    result["passed"] = not result["errors"]
    rendered = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.write_text(rendered, encoding="utf-8")
    print(rendered, end="")
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
