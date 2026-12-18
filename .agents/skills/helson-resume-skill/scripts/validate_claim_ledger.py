#!/usr/bin/env python3
"""Validate the cross-project Claim-Evidence Ledger."""

from __future__ import annotations

import argparse
import json
import re
from datetime import date
from pathlib import Path
from typing import Any

from project_registry import PROJECTS_DIR, discover_adapters


CLAIM_BASES = {"project_source", "user_attested", "contribution", "scenario_design", "jd_assumption"}
CLAIM_TYPES = {"ownership", "technical", "architecture", "metric", "result"}
ATTRIBUTION_SCOPES = {"personal", "team", "project", "scenario"}
RESPONSIBILITY_LEVELS = {"participated", "module_owner", "delivery_lead", "project_owner", "not_applicable"}
RESULT_TYPES = {"personal_actual", "team_actual", "phase_result", "estimate", "usage_reach", "deliverable", "none"}
VERIFICATION_STATUSES = {"confirmed", "pending", "stale", "excluded"}
ALLOWED_USES = {"audit", "resume_draft", "resume_final", "interview"}
REQUIRED_PROFILE = {"candidate_id", "target_roles", "updated_at"}
REQUIRED_CLAIM = {
    "id", "project_id", "artifact_refs", "support_points", "claim_types", "claim_basis",
    "source_fact", "candidate_wording", "sources", "attribution_scope",
    "responsibility_level", "result_type", "verification_status", "allowed_uses",
    "interview_details", "boundary", "risk_notes", "last_verified",
}
REQUIRED_SOURCE = {"type", "location", "public"}
REQUIRED_INTERVIEW = {"decisions", "difficulties", "verification", "result"}
STRONG_WORDS = re.compile(r"主导|负责人|Owner|owner|0\s*[→到-]\s*1")
IMPLEMENTATION_WORDS = re.compile(r"上线|投产|生产环境|已实现|落地运行|实际提升|实际降低")
NUMBER_PATTERN = re.compile(r"(?<![A-Za-z])\d+(?:\.\d+)?\s*%?|\d+\s*万|\d+\s*人")
METRIC_SOURCE_TYPES = {
    "user-attested", "metric-source", "pull-request", "ci", "review",
    "project-source", "source-code",
}


def _nonempty(value: Any, path: str, errors: list[str]) -> None:
    if not isinstance(value, str) or not value.strip():
        errors.append(f"{path} 必须是非空字符串")


def _strings(value: Any, path: str, errors: list[str]) -> None:
    if not isinstance(value, list):
        errors.append(f"{path} 必须是数组")
        return
    for index, item in enumerate(value):
        _nonempty(item, f"{path}[{index}]", errors)


def _valid_date(value: Any, path: str, errors: list[str], nullable: bool = False) -> None:
    if value is None and nullable:
        return
    try:
        if not isinstance(value, str):
            raise ValueError
        date.fromisoformat(value)
    except ValueError:
        errors.append(f"{path} 必须是合法 YYYY-MM-DD" + (" 或 null" if nullable else ""))


def _point_valid(point: str, namespaces: dict[str, int]) -> bool:
    for prefix in sorted(namespaces, key=len, reverse=True):
        match = re.fullmatch(re.escape(prefix) + r"(\d+)", point)
        if match:
            return 1 <= int(match.group(1)) <= namespaces[prefix]
    return False


def validate_ledger(document: Any, adapters: dict[str, dict[str, Any]]) -> tuple[int, list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    if not isinstance(document, dict):
        return 0, ["文档根节点必须是对象"], warnings
    if document.get("schema_version") != 2:
        errors.append("schema_version 必须是 2")
    profile = document.get("profile")
    if not isinstance(profile, dict):
        errors.append("profile 必须是对象")
    else:
        missing = REQUIRED_PROFILE - set(profile)
        if missing:
            errors.append(f"profile 缺少字段: {sorted(missing)}")
        if "candidate_id" in profile:
            _nonempty(profile["candidate_id"], "profile.candidate_id", errors)
        if "target_roles" in profile:
            _strings(profile["target_roles"], "profile.target_roles", errors)
        if "updated_at" in profile:
            _valid_date(profile["updated_at"], "profile.updated_at", errors)
    claims = document.get("claims")
    if not isinstance(claims, list):
        errors.append("claims 必须是数组")
        return 0, errors, warnings
    seen: set[str] = set()
    for index, claim in enumerate(claims):
        path = f"claims[{index}]"
        if not isinstance(claim, dict):
            errors.append(f"{path} 必须是对象")
            continue
        missing = REQUIRED_CLAIM - set(claim)
        if missing:
            errors.append(f"{path} 缺少字段: {sorted(missing)}")
        for field in ("id", "source_fact", "candidate_wording", "boundary"):
            if field in claim:
                _nonempty(claim[field], f"{path}.{field}", errors)
        claim_id = claim.get("id")
        if isinstance(claim_id, str):
            if claim_id in seen:
                errors.append(f"{path}.id 重复: {claim_id}")
            seen.add(claim_id)

        project_id = claim.get("project_id")
        adapter = adapters.get(project_id)
        if adapter is None:
            errors.append(f"{path}.project_id 没有对应适配器: {project_id!r}")
            namespaces: dict[str, int] = {}
        else:
            namespaces = adapter["support_point_namespaces"]
        for field, allowed in (
            ("claim_basis", CLAIM_BASES), ("attribution_scope", ATTRIBUTION_SCOPES),
            ("responsibility_level", RESPONSIBILITY_LEVELS), ("result_type", RESULT_TYPES),
            ("verification_status", VERIFICATION_STATUSES),
        ):
            if field in claim and claim[field] not in allowed:
                errors.append(f"{path}.{field} 必须是: {sorted(allowed)}")

        points = claim.get("support_points")
        _strings(points, f"{path}.support_points", errors)
        if isinstance(points, list):
            for point in points:
                if isinstance(point, str) and not _point_valid(point, namespaces):
                    errors.append(f"{path}.support_points 不属于项目 {project_id}: {point!r}")
        refs = claim.get("artifact_refs")
        _strings(refs, f"{path}.artifact_refs", errors)
        if isinstance(refs, list):
            if not refs:
                errors.append(f"{path}.artifact_refs 不能为空")
            prefix = f"artifact-{project_id}-"
            for ref in refs:
                if isinstance(ref, str) and not ref.startswith(prefix):
                    errors.append(f"{path}.artifact_refs 跨项目或格式错误: {ref!r}")

        for field, allowed in (("claim_types", CLAIM_TYPES), ("allowed_uses", ALLOWED_USES)):
            value = claim.get(field)
            _strings(value, f"{path}.{field}", errors)
            if isinstance(value, list):
                for item in value:
                    if item not in allowed:
                        errors.append(f"{path}.{field} 包含非法值: {item!r}")
        _strings(claim.get("risk_notes"), f"{path}.risk_notes", errors)

        sources = claim.get("sources")
        source_types: set[str] = set()
        if not isinstance(sources, list):
            errors.append(f"{path}.sources 必须是数组")
        else:
            for source_index, source in enumerate(sources):
                source_path = f"{path}.sources[{source_index}]"
                if not isinstance(source, dict):
                    errors.append(f"{source_path} 必须是对象")
                    continue
                missing_source = REQUIRED_SOURCE - set(source)
                if missing_source:
                    errors.append(f"{source_path} 缺少字段: {sorted(missing_source)}")
                for field in ("type", "location"):
                    if field in source:
                        _nonempty(source[field], f"{source_path}.{field}", errors)
                if isinstance(source.get("type"), str):
                    source_types.add(source["type"])
                if "public" in source and not isinstance(source["public"], bool):
                    errors.append(f"{source_path}.public 必须是布尔值")

        interview = claim.get("interview_details")
        if not isinstance(interview, dict):
            errors.append(f"{path}.interview_details 必须是对象")
        else:
            missing_interview = REQUIRED_INTERVIEW - set(interview)
            if missing_interview:
                errors.append(f"{path}.interview_details 缺少字段: {sorted(missing_interview)}")
            for field in ("decisions", "difficulties", "verification"):
                if field in interview:
                    _strings(interview[field], f"{path}.interview_details.{field}", errors)
            if interview.get("result") is not None and not isinstance(interview.get("result"), str):
                errors.append(f"{path}.interview_details.result 必须是字符串或 null")
        if "last_verified" in claim:
            _valid_date(claim["last_verified"], f"{path}.last_verified", errors, nullable=True)

        wording = claim.get("candidate_wording")
        status = claim.get("verification_status")
        uses = claim.get("allowed_uses", [])
        basis = claim.get("claim_basis")
        responsibility = claim.get("responsibility_level")
        result_type = claim.get("result_type")
        if status == "confirmed" and isinstance(wording, str) and "待补" in wording:
            errors.append(f"{path}.candidate_wording: confirmed Claim 不能包含待补占位符")
        if status != "confirmed" and isinstance(uses, list) and "resume_final" in uses:
            errors.append(f"{path}.allowed_uses: 非 confirmed Claim 不能进入 resume_final")
        if responsibility in {"participated", "module_owner"} and isinstance(wording, str) and STRONG_WORDS.search(wording):
            errors.append(f"{path}.candidate_wording: 责任等级不足以支撑主导/负责人/Owner")
        if basis in {"scenario_design", "jd_assumption"} and isinstance(wording, str) and IMPLEMENTATION_WORDS.search(wording):
            errors.append(f"{path}.candidate_wording: 场景设计/JD 假设不能写成上线或实际结果")
        if isinstance(wording, str) and NUMBER_PATTERN.search(wording) and not (source_types & METRIC_SOURCE_TYPES):
            message = f"{path}.candidate_wording: 数字缺少 user-attested/metric-source/PR/CI/Review 证据"
            if isinstance(uses, list) and "resume_final" in uses:
                errors.append(message)
            else:
                warnings.append(message)
        if basis in {"scenario_design", "jd_assumption"} and NUMBER_PATTERN.search(str(wording)) and result_type not in {"estimate", "deliverable", "none"}:
            errors.append(f"{path}.result_type: 场景数字必须是估算、交付物计数或无结果")
    return len(claims), errors, warnings


def load_ledger(path: Path, adapters: dict[str, dict[str, Any]]) -> tuple[Any | None, int, list[str], list[str]]:
    try:
        document = json.loads(path.read_text(encoding="utf-8-sig"))
    except OSError as exc:
        return None, 0, [f"无法读取 {path}: {exc}"], []
    except (UnicodeError, json.JSONDecodeError) as exc:
        return None, 0, [f"{path} 不是合法 UTF-8 JSON: {exc}"], []
    count, errors, warnings = validate_ledger(document, adapters)
    return document, count, errors, warnings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="校验跨项目 Claim-Evidence Ledger。")
    parser.add_argument("ledger", type=Path)
    parser.add_argument("--projects-dir", type=Path, default=PROJECTS_DIR)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    adapters, adapter_errors, adapter_warnings = discover_adapters(args.projects_dir, verify_hash=False)
    _, count, errors, warnings = load_ledger(args.ledger, adapters)
    errors = adapter_errors + errors
    warnings = adapter_warnings + warnings
    result = {"ok": not errors, "claim_count": count, "errors": errors, "warnings": warnings}
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"claim ledger validation: {'passed' if not errors else 'failed'} ({count} claim(s))")
        for warning in warnings:
            print(f"  WARN  {warning}")
        for error in errors:
            print(f"  FAIL  {error}")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
