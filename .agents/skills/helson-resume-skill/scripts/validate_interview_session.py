#!/usr/bin/env python3
"""Validate exported interview ledgers (v2, with read compatibility for v1)."""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import date
from pathlib import Path, PurePosixPath
from typing import Any


STATUSES = {"verified", "partial", "unverified", "contradictory", "not_covered"}
MASTERY_STATES = {"unverified", "partial", "source_verified", "implementation_verified"}
FEEDBACK_POLICIES = {"deferred", "immediate"}
HINT_POLICIES = {"on_request", "available"}
AGENT_LAYERS = {"External Knowledge", "Harness", "Runtime", "Memory", "Eval", "Workflow"}
OWNERSHIP_SCOPES = {"personal", "team", "project", "scenario", "unknown"}
ARTIFACT_STATUSES = {"Implemented", "Prototype", "Scenario Extension", "Design-only"}
EVIDENCE_LEVELS = {
    "documentation_only", "project_source", "source_plus_test", "user_attested",
    "scenario_design", "executable_proof",
}
ATTACK_MODES = {
    "architecture", "implementation", "source_anchor", "ownership", "tradeoff",
    "failure", "counterfactual", "domain_artifact", "trace_eval",
    "contradiction", "implementation_task", "evidence_gap",
}
PROOF_KEYS = {
    "domain_schema", "fixture", "connector_or_tool", "workflow", "trace",
    "eval_dataset", "reviewer_or_approval", "tests",
}
REQUIRED_SESSION = {
    "session_id", "role", "round", "duration_minutes", "feedback_policy",
    "hint_policy", "max_followups_per_claim", "updated_at", "active_claim_id",
}
REQUIRED_CLAIM_V1 = {
    "claim_id", "status", "evidence_found", "missing", "contradictions",
    "followup_depth", "last_question_id",
}
REQUIRED_CLAIM_V2 = REQUIRED_CLAIM_V1 | {
    "project_id", "bullet_id", "agent_layer", "scenario_route", "claim_text",
    "artifact_status", "mastery_state", "risk_score", "source_anchors",
    "evidence_level", "ownership_scope", "required_evidence",
    "implementation_proof", "no_new_evidence_turns", "asked_question_ids",
    "attack_history", "branch_closed", "closure_reason",
}


def _strings(value: Any, path: str, errors: list[str], *, allow_empty: bool = True) -> None:
    if not isinstance(value, list):
        errors.append(f"{path} 必须是数组")
        return
    if not allow_empty and not value:
        errors.append(f"{path} 不得为空")
    for index, item in enumerate(value):
        if not isinstance(item, str) or not item.strip():
            errors.append(f"{path}[{index}] 必须是非空字符串")


def _date(value: Any, path: str, errors: list[str]) -> None:
    if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        errors.append(f"{path} 必须是 YYYY-MM-DD")
        return
    try:
        date.fromisoformat(value)
    except ValueError:
        errors.append(f"{path} 不是合法日期")


def _safe_relative_path(value: Any) -> bool:
    if not isinstance(value, str) or not value.strip() or "\\" in value:
        return False
    path = PurePosixPath(value)
    return not path.is_absolute() and ".." not in path.parts


def _validate_session_header(session: Any, errors: list[str], *, v2: bool) -> None:
    if not isinstance(session, dict):
        errors.append("session 必须是对象")
        return
    required = REQUIRED_SESSION if v2 else REQUIRED_SESSION - {"active_claim_id"}
    missing = required - set(session)
    if missing:
        errors.append(f"session 缺少字段：{sorted(missing)}")
    if not isinstance(session.get("session_id"), str) or not session.get("session_id", "").strip():
        errors.append("session.session_id 必须是非空字符串")
    if not isinstance(session.get("duration_minutes"), int) or session.get("duration_minutes", 0) <= 0:
        errors.append("session.duration_minutes 必须是正整数")
    if session.get("feedback_policy") not in FEEDBACK_POLICIES:
        errors.append("session.feedback_policy 非法")
    if session.get("hint_policy") not in HINT_POLICIES:
        errors.append("session.hint_policy 非法")
    if not isinstance(session.get("max_followups_per_claim"), int) or session.get("max_followups_per_claim", -1) < 1:
        errors.append("session.max_followups_per_claim 必须是正整数")
    if "updated_at" in session:
        _date(session["updated_at"], "session.updated_at", errors)
    if v2 and session.get("active_claim_id") is not None and (
        not isinstance(session.get("active_claim_id"), str) or not session["active_claim_id"].strip()
    ):
        errors.append("session.active_claim_id 必须是 null 或非空字符串")


def _validate_common_claim(claim: dict[str, Any], path: str, errors: list[str], required: set[str]) -> None:
    missing = required - set(claim)
    if missing:
        errors.append(f"{path} 缺少字段：{sorted(missing)}")
    claim_id = claim.get("claim_id")
    if not isinstance(claim_id, str) or not claim_id.strip():
        errors.append(f"{path}.claim_id 必须是非空字符串")
    if claim.get("status") not in STATUSES:
        errors.append(f"{path}.status 非法")
    for field in ("evidence_found", "missing", "contradictions"):
        if field in claim:
            _strings(claim[field], f"{path}.{field}", errors)
    if not isinstance(claim.get("followup_depth"), int) or claim.get("followup_depth", -1) < 0:
        errors.append(f"{path}.followup_depth 必须是非负整数")
    if not isinstance(claim.get("last_question_id"), str) or not claim.get("last_question_id", "").strip():
        errors.append(f"{path}.last_question_id 必须是非空字符串")


def _validate_v2_claim(
    claim: dict[str, Any], path: str, errors: list[str], max_followups: int,
    artifact_root: Path | None,
) -> None:
    _validate_common_claim(claim, path, errors, REQUIRED_CLAIM_V2)
    for field in ("project_id", "bullet_id", "claim_text", "scenario_route"):
        if not isinstance(claim.get(field), str) or not claim.get(field, "").strip():
            errors.append(f"{path}.{field} 必须是非空字符串")
    if claim.get("agent_layer") not in AGENT_LAYERS:
        errors.append(f"{path}.agent_layer 非法")
    if claim.get("artifact_status") not in ARTIFACT_STATUSES:
        errors.append(f"{path}.artifact_status 非法")
    if claim.get("mastery_state") not in MASTERY_STATES:
        errors.append(f"{path}.mastery_state 非法")
    if claim.get("evidence_level") not in EVIDENCE_LEVELS:
        errors.append(f"{path}.evidence_level 非法")
    if claim.get("ownership_scope") not in OWNERSHIP_SCOPES:
        errors.append(f"{path}.ownership_scope 非法")
    if not isinstance(claim.get("risk_score"), int) or not 0 <= claim.get("risk_score", -1) <= 100:
        errors.append(f"{path}.risk_score 必须是 0..100 整数")
    if not isinstance(claim.get("no_new_evidence_turns"), int) or claim.get("no_new_evidence_turns", -1) < 0:
        errors.append(f"{path}.no_new_evidence_turns 必须是非负整数")
    if not isinstance(claim.get("branch_closed"), bool):
        errors.append(f"{path}.branch_closed 必须是布尔值")
    closure = claim.get("closure_reason")
    if closure is not None and (not isinstance(closure, str) or not closure.strip()):
        errors.append(f"{path}.closure_reason 必须是 null 或非空字符串")
    if claim.get("branch_closed") and not closure:
        errors.append(f"{path} 已关闭但缺少 closure_reason")

    anchors = claim.get("source_anchors")
    if not isinstance(anchors, list):
        errors.append(f"{path}.source_anchors 必须是数组")
    else:
        for index, anchor in enumerate(anchors):
            anchor_path = f"{path}.source_anchors[{index}]"
            if not isinstance(anchor, dict):
                errors.append(f"{anchor_path} 必须是对象")
                continue
            if not _safe_relative_path(anchor.get("path")):
                errors.append(f"{anchor_path}.path 必须是安全的项目相对路径")
            if not isinstance(anchor.get("locator"), str) or not anchor.get("locator", "").strip():
                errors.append(f"{anchor_path}.locator 必须指向符号、测试或行为")
            if anchor.get("kind") not in {"source", "test", "contract", "trace", "user-evidence"}:
                errors.append(f"{anchor_path}.kind 非法")
            if not isinstance(anchor.get("verified"), bool):
                errors.append(f"{anchor_path}.verified 必须是布尔值")

    required = claim.get("required_evidence")
    required_keys: set[str] = set()
    if not isinstance(required, list) or not required:
        errors.append(f"{path}.required_evidence 必须是非空数组")
    else:
        for index, item in enumerate(required):
            item_path = f"{path}.required_evidence[{index}]"
            if not isinstance(item, dict):
                errors.append(f"{item_path} 必须是对象")
                continue
            key = item.get("key")
            if not isinstance(key, str) or not key.strip():
                errors.append(f"{item_path}.key 必须是非空字符串")
            elif key in required_keys:
                errors.append(f"{item_path}.key 重复：{key}")
            else:
                required_keys.add(key)
            if not isinstance(item.get("description"), str) or not item.get("description", "").strip():
                errors.append(f"{item_path}.description 必须是非空字符串")
            if not isinstance(item.get("satisfied"), bool):
                errors.append(f"{item_path}.satisfied 必须是布尔值")
            _strings(item.get("evidence"), f"{item_path}.evidence", errors)
            if item.get("satisfied") and not item.get("evidence"):
                errors.append(f"{item_path} 已满足但缺少证据")

    proof = claim.get("implementation_proof")
    if not isinstance(proof, dict):
        errors.append(f"{path}.implementation_proof 必须是对象")
    else:
        missing_proof = PROOF_KEYS - set(proof)
        if missing_proof:
            errors.append(f"{path}.implementation_proof 缺少：{sorted(missing_proof)}")
        for key in PROOF_KEYS & set(proof):
            _strings(proof[key], f"{path}.implementation_proof.{key}", errors)
            if isinstance(proof[key], list):
                for index, proof_path in enumerate(proof[key]):
                    proof_item_path = f"{path}.implementation_proof.{key}[{index}]"
                    if not _safe_relative_path(proof_path):
                        errors.append(f"{proof_item_path} 必须是安全的相对路径")
                    elif artifact_root is not None:
                        root = artifact_root.resolve()
                        target = (root / Path(*PurePosixPath(proof_path).parts)).resolve()
                        try:
                            target.relative_to(root)
                        except ValueError:
                            errors.append(f"{proof_item_path} 路径越界")
                        else:
                            if not target.is_file():
                                errors.append(f"{proof_item_path} 文件不存在")

    asked = claim.get("asked_question_ids")
    _strings(asked, f"{path}.asked_question_ids", errors)
    if isinstance(asked, list) and len(asked) != len(set(asked)):
        errors.append(f"{path}.asked_question_ids 包含重复问题")
    history = claim.get("attack_history")
    if not isinstance(history, list):
        errors.append(f"{path}.attack_history 必须是数组")
    else:
        for index, attack in enumerate(history):
            attack_path = f"{path}.attack_history[{index}]"
            if not isinstance(attack, dict):
                errors.append(f"{attack_path} 必须是对象")
                continue
            if attack.get("attack_mode") not in ATTACK_MODES:
                errors.append(f"{attack_path}.attack_mode 非法")
            if not isinstance(attack.get("question_id"), str) or not attack.get("question_id", "").strip():
                errors.append(f"{attack_path}.question_id 必须是非空字符串")
            if not isinstance(attack.get("new_evidence_count"), int) or attack.get("new_evidence_count", -1) < 0:
                errors.append(f"{attack_path}.new_evidence_count 必须是非负整数")

    depth = claim.get("followup_depth")
    if isinstance(depth, int):
        if isinstance(asked, list) and depth != len(asked):
            errors.append(f"{path}.followup_depth 必须等于 asked_question_ids 数量")
        if isinstance(history, list) and depth != len(history):
            errors.append(f"{path}.followup_depth 必须等于 attack_history 数量")
        if depth > max_followups:
            errors.append(f"{path}.followup_depth 超过会话上限")
        if depth and isinstance(asked, list) and claim.get("last_question_id") != asked[-1]:
            errors.append(f"{path}.last_question_id 必须等于最后已问问题")

    if claim.get("no_new_evidence_turns", 0) >= 2 and not claim.get("branch_closed"):
        errors.append(f"{path} 连续两轮无新证据时必须关闭分支")
    scenario = claim.get("scenario_route") not in (None, "", "base")
    mastery = claim.get("mastery_state")
    if mastery == "source_verified" and scenario:
        errors.append(f"{path} 场景 Claim 不得以 source_verified 冒充实现验证")
    if mastery == "implementation_verified":
        if not scenario:
            errors.append(f"{path} 基座 Claim 不应标记 implementation_verified")
        if claim.get("artifact_status") != "Implemented":
            errors.append(f"{path} implementation_verified 需要 Implemented 状态")
        if not isinstance(proof, dict) or any(not proof.get(key) for key in PROOF_KEYS):
            errors.append(f"{path} implementation_verified 缺少完整竖切实现证据")
    if claim.get("status") == "verified" and mastery not in {"source_verified", "implementation_verified"}:
        errors.append(f"{path} verified 状态未通过成熟度门控")
    if mastery in {"source_verified", "implementation_verified"}:
        verified_anchors = (
            isinstance(anchors, list) and bool(anchors)
            and all(isinstance(anchor, dict) and anchor.get("verified") is True for anchor in anchors)
        )
        required_complete = (
            isinstance(required, list) and bool(required)
            and all(
                isinstance(item, dict) and item.get("satisfied") is True and bool(item.get("evidence"))
                for item in required
            )
        )
        if claim.get("ownership_scope") not in {"personal", "team"}:
            errors.append(f"{path} 成熟度验证缺少个人或团队 Ownership")
        if not verified_anchors:
            errors.append(f"{path} 成熟度验证缺少已核验源码锚点")
        if not required_complete:
            errors.append(f"{path} 成熟度验证仍有 required_evidence 缺口")
        if claim.get("contradictions"):
            errors.append(f"{path} 存在矛盾时不得通过成熟度验证")
    if claim.get("status") == "verified" and not claim.get("branch_closed"):
        errors.append(f"{path} verified 后必须关闭当前分支")


def validate_session(document: Any, artifact_root: Path | None = None) -> tuple[int, list[str]]:
    errors: list[str] = []
    if not isinstance(document, dict):
        return 0, ["文档根节点必须是对象"]
    version = document.get("schema_version")
    if version not in {1, 2}:
        errors.append("schema_version 必须是 1 或 2")
    v2 = version == 2
    session = document.get("session")
    _validate_session_header(session, errors, v2=v2)
    claims = document.get("claims")
    if not isinstance(claims, list):
        errors.append("claims 必须是数组")
        return 0, errors
    seen: set[str] = set()
    max_followups = session.get("max_followups_per_claim", 0) if isinstance(session, dict) else 0
    for index, claim in enumerate(claims):
        path = f"claims[{index}]"
        if not isinstance(claim, dict):
            errors.append(f"{path} 必须是对象")
            continue
        claim_id = claim.get("claim_id")
        if isinstance(claim_id, str) and claim_id in seen:
            errors.append(f"{path}.claim_id 重复：{claim_id}")
        elif isinstance(claim_id, str):
            seen.add(claim_id)
        if v2:
            _validate_v2_claim(claim, path, errors, max_followups, artifact_root)
        else:
            _validate_common_claim(claim, path, errors, REQUIRED_CLAIM_V1)
    if v2 and isinstance(session, dict):
        active = session.get("active_claim_id")
        if active is not None and active not in seen:
            errors.append("session.active_claim_id 不存在于 claims")
    return len(claims), errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="校验面试 Session Ledger。")
    parser.add_argument("session", type=Path)
    parser.add_argument("--json", action="store_true")
    parser.add_argument(
        "--artifact-root", type=Path,
        help="implementation_proof 相对路径的根目录；默认是 session 所在目录",
    )
    args = parser.parse_args(argv)
    try:
        document = json.loads(args.session.read_text(encoding="utf-8-sig"))
        count, errors = validate_session(document, args.artifact_root or args.session.parent)
    except OSError as exc:
        count, errors = 0, [f"无法读取 {args.session}：{exc}"]
    except (UnicodeError, json.JSONDecodeError) as exc:
        count, errors = 0, [f"{args.session} 不是合法 UTF-8 JSON：{exc}"]
    result = {"ok": not errors, "claim_count": count, "errors": errors}
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    elif errors:
        print(f"interview session validation: {len(errors)} error(s)", file=sys.stderr)
        for error in errors:
            print(f"  FAIL  {error}", file=sys.stderr)
    else:
        version = "v2" if isinstance(document, dict) and document.get("schema_version") == 2 else "legacy v1"
        print(f"interview session validation: {count} claims passed ({version})")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
