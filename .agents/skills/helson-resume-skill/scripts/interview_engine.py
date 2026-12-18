#!/usr/bin/env python3
"""Deterministic state machine for evidence-driven adversarial interviews.

The language model still evaluates a candidate answer and writes a small
assessment object.  This module owns the non-negotiable parts: one-question
turns, attack selection, evidence/no-progress accounting, and verification
gates.  It intentionally contains no project-specific branches.
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import sys
from datetime import date
from pathlib import Path, PurePosixPath
from typing import Any


AGENT_LAYERS = {
    "External Knowledge", "Harness", "Runtime", "Memory", "Eval", "Workflow"
}
INTERVIEW_STATUSES = {
    "verified", "partial", "unverified", "contradictory", "not_covered"
}
MASTERY_STATES = {
    "unverified", "partial", "source_verified", "implementation_verified"
}
ATTACK_MODES = {
    "architecture", "implementation", "source_anchor", "ownership", "tradeoff",
    "failure", "counterfactual", "domain_artifact", "trace_eval",
    "contradiction", "implementation_task", "evidence_gap", "close",
}
PROOF_KEYS = (
    "domain_schema", "fixture", "connector_or_tool", "workflow",
    "trace", "eval_dataset", "reviewer_or_approval", "tests",
)


def _nonempty_strings(value: Any) -> list[str]:
    if not isinstance(value, list):
        return []
    return [item.strip() for item in value if isinstance(item, str) and item.strip()]


def _has_verified_source(claim: dict[str, Any]) -> bool:
    anchors = claim.get("source_anchors", [])
    return bool(anchors) and all(
        isinstance(anchor, dict)
        and anchor.get("verified") is True
        and isinstance(anchor.get("path"), str)
        and bool(anchor["path"].strip())
        and isinstance(anchor.get("locator"), str)
        and bool(anchor["locator"].strip())
        for anchor in anchors
    )


def _proof_complete(claim: dict[str, Any]) -> bool:
    proof = claim.get("implementation_proof", {})
    return isinstance(proof, dict) and all(_nonempty_strings(proof.get(key)) for key in PROOF_KEYS)


def _required_evidence_complete(claim: dict[str, Any]) -> bool:
    required = claim.get("required_evidence", [])
    return bool(required) and all(
        isinstance(item, dict)
        and item.get("satisfied") is True
        and bool(_nonempty_strings(item.get("evidence")))
        for item in required
    )


def _scenario_claim(claim: dict[str, Any]) -> bool:
    return claim.get("scenario_route") not in (None, "", "base")


def recompute_state(claim: dict[str, Any]) -> None:
    """Recompute status/maturity without trusting a model-proposed verdict."""
    evidence = _nonempty_strings(claim.get("evidence_found"))
    contradictions = _nonempty_strings(claim.get("contradictions"))
    ownership = claim.get("ownership_scope")
    ownership_known = ownership in {"personal", "team"}
    source_ok = _has_verified_source(claim)
    required_ok = _required_evidence_complete(claim)

    if contradictions:
        claim["status"] = "contradictory"
        claim["mastery_state"] = "partial" if evidence else "unverified"
        return

    if _scenario_claim(claim):
        implementation_ok = (
            claim.get("artifact_status") == "Implemented"
            and ownership_known
            and source_ok
            and required_ok
            and _proof_complete(claim)
        )
        if implementation_ok:
            claim["status"] = "verified"
            claim["mastery_state"] = "implementation_verified"
        elif evidence:
            claim["status"] = "partial"
            claim["mastery_state"] = "partial"
        else:
            claim["status"] = "unverified"
            claim["mastery_state"] = "unverified"
        return

    source_claim_ok = ownership_known and source_ok and required_ok
    if source_claim_ok:
        claim["status"] = "verified"
        claim["mastery_state"] = "source_verified"
    elif evidence:
        claim["status"] = "partial"
        claim["mastery_state"] = "partial"
    elif claim.get("followup_depth", 0) > 0:
        claim["status"] = "unverified"
        claim["mastery_state"] = "unverified"
    else:
        claim["status"] = "not_covered"
        claim["mastery_state"] = "unverified"


def select_attack(claim: dict[str, Any]) -> tuple[str, str]:
    """Return the next attack mode and the exact evidence target."""
    if claim.get("branch_closed"):
        return "close", "该 Claim 分支已关闭"

    contradictions = _nonempty_strings(claim.get("contradictions"))
    if contradictions:
        return "contradiction", contradictions[0]

    if claim.get("ownership_scope") not in {"personal", "team"}:
        return "ownership", "个人动作、团队动作与上游项目能力的可核验证据"

    if not _has_verified_source(claim):
        return "source_anchor", "项目相对路径、符号或测试定位及其与回答的关系"

    for item in claim.get("required_evidence", []):
        if isinstance(item, dict) and not item.get("satisfied"):
            key = item.get("key", "evidence_gap")
            mode = key if key in ATTACK_MODES else "evidence_gap"
            return mode, item.get("description") or key

    if _scenario_claim(claim):
        proof = claim.get("implementation_proof", {})
        for key in PROOF_KEYS:
            if not _nonempty_strings(proof.get(key) if isinstance(proof, dict) else None):
                if key in {"domain_schema", "fixture", "connector_or_tool", "workflow"}:
                    return "domain_artifact", key
                if key in {"trace", "eval_dataset", "reviewer_or_approval"}:
                    return "trace_eval", key
                return "implementation_task", key
        if claim.get("artifact_status") not in {"Implemented", "Prototype"}:
            return "implementation_task", "可运行实现及状态升级证据"

    if claim.get("mastery_state") in {"source_verified", "implementation_verified"}:
        return "counterfactual", "改变关键前提后的边界、失败恢复与取舍"
    return "evidence_gap", "最关键的未闭合证据"


def _question_id(claim: dict[str, Any], mode: str) -> str:
    seed = f"{claim.get('claim_id')}:{claim.get('followup_depth', 0) + 1}:{mode}"
    suffix = hashlib.sha256(seed.encode("utf-8")).hexdigest()[:8]
    return f"{claim.get('claim_id')}-{mode}-{suffix}"


def choose_claim(document: dict[str, Any]) -> dict[str, Any] | None:
    claims = [claim for claim in document.get("claims", []) if isinstance(claim, dict)]
    open_claims = [claim for claim in claims if not claim.get("branch_closed")]
    if not open_claims:
        return None
    active_id = document.get("session", {}).get("active_claim_id")
    active = next((claim for claim in open_claims if claim.get("claim_id") == active_id), None)
    if active and active.get("status") not in {"verified", "contradictory"}:
        return active
    status_weight = {
        "contradictory": 50, "unverified": 40, "partial": 30,
        "not_covered": 20, "verified": 0,
    }
    return max(
        open_claims,
        key=lambda item: (
            status_weight.get(item.get("status"), 10) + int(item.get("risk_score", 0)),
            -int(item.get("followup_depth", 0)),
            str(item.get("claim_id", "")),
        ),
    )


def next_question(document: dict[str, Any]) -> dict[str, Any]:
    """Produce exactly one internal question contract, never an answer tree."""
    claim = choose_claim(document)
    if claim is None:
        return {"done": True, "reason": "没有未关闭的 Claim"}
    mode, target = select_attack(claim)
    if mode == "close":
        return {"done": True, "reason": "所有可继续分支均已关闭"}
    question_id = _question_id(claim, mode)
    return {
        "done": False,
        "question": {
            "question_id": question_id,
            "claim_id": claim["claim_id"],
            "project_id": claim["project_id"],
            "attack_mode": mode,
            "single_question_only": True,
            "target": target,
            "required_evidence": [
                item for item in claim.get("required_evidence", [])
                if isinstance(item, dict) and not item.get("satisfied")
            ],
            "source_anchors": claim.get("source_anchors", []),
            "ownership_scope": claim.get("ownership_scope", "unknown"),
            "scenario_route": claim.get("scenario_route", "base"),
            "instruction": (
                "只生成一个问句；不得透露完整追问树或示范答案。"
                "问题必须要求候选人给出目标证据，并允许其诚实降级。"
            ),
        },
    }


def _merge_unique(target: list[str], incoming: Any) -> int:
    additions = 0
    for item in _nonempty_strings(incoming):
        if item not in target:
            target.append(item)
            additions += 1
    return additions


def _validated_proof_paths(value: Any, base_dir: Path | None) -> list[str]:
    paths = _nonempty_strings(value)
    if not paths:
        return []
    if base_dir is None:
        raise ValueError("记录 implementation_proof 时必须提供 artifact root")
    root = base_dir.resolve()
    validated: list[str] = []
    for item in paths:
        rel = PurePosixPath(item)
        if rel.is_absolute() or ".." in rel.parts or "\\" in item:
            raise ValueError(f"implementation_proof 路径越界：{item}")
        target = (root / Path(*rel.parts)).resolve()
        try:
            target.relative_to(root)
        except ValueError as exc:
            raise ValueError(f"implementation_proof 路径越界：{item}") from exc
        if not target.is_file():
            raise ValueError(f"implementation_proof 文件不存在：{item}")
        validated.append(item)
    return validated


def record_turn(
    document: dict[str, Any], claim_id: str, assessment: dict[str, Any], *,
    artifact_root: Path | None = None,
) -> dict[str, Any]:
    """Apply a structured answer assessment and enforce all transition gates."""
    updated = copy.deepcopy(document)
    claims = updated.get("claims", [])
    claim = next((item for item in claims if item.get("claim_id") == claim_id), None)
    if claim is None:
        raise ValueError(f"未找到 Claim：{claim_id}")
    if claim.get("branch_closed"):
        raise ValueError(f"Claim 分支已关闭：{claim_id}")

    question_id = assessment.get("question_id")
    if not isinstance(question_id, str) or not question_id.strip():
        raise ValueError("assessment.question_id 必须是非空字符串")
    if question_id in claim.get("asked_question_ids", []):
        raise ValueError(f"问题不得重复：{question_id}")
    attack_mode = assessment.get("attack_mode")
    if attack_mode not in ATTACK_MODES - {"close"}:
        raise ValueError("assessment.attack_mode 非法")

    claim.setdefault("evidence_found", [])
    claim.setdefault("missing", [])
    claim.setdefault("contradictions", [])
    new_count = _merge_unique(claim["evidence_found"], assessment.get("new_evidence"))
    _merge_unique(claim["missing"], assessment.get("missing"))
    _merge_unique(claim["contradictions"], assessment.get("contradictions"))

    resolved = set(_nonempty_strings(assessment.get("resolved_missing")))
    if resolved:
        claim["missing"] = [item for item in claim["missing"] if item not in resolved]
    resolved_conflicts = set(_nonempty_strings(assessment.get("resolved_contradictions")))
    if resolved_conflicts:
        claim["contradictions"] = [
            item for item in claim["contradictions"] if item not in resolved_conflicts
        ]

    ownership = assessment.get("ownership_scope")
    if ownership in {"personal", "team", "project", "scenario", "unknown"}:
        if ownership != claim.get("ownership_scope"):
            new_count += 1
        claim["ownership_scope"] = ownership

    incoming_anchors = assessment.get("source_anchors", [])
    if isinstance(incoming_anchors, list):
        anchors = claim.setdefault("source_anchors", [])
        known_anchors = {
            (item.get("path"), item.get("locator"), item.get("kind"))
            for item in anchors if isinstance(item, dict)
        }
        for anchor in incoming_anchors:
            if not isinstance(anchor, dict) or anchor.get("verified") is not True:
                continue
            identity = (anchor.get("path"), anchor.get("locator"), anchor.get("kind"))
            if all(isinstance(value, str) and value.strip() for value in identity) and identity not in known_anchors:
                anchors.append(anchor)
                known_anchors.add(identity)
                new_count += 1

    evidence_level = assessment.get("evidence_level")
    if evidence_level in {
        "documentation_only", "project_source", "source_plus_test", "user_attested",
        "scenario_design", "executable_proof",
    }:
        claim["evidence_level"] = evidence_level

    satisfied_keys = set(_nonempty_strings(assessment.get("satisfied_evidence_keys")))
    evidence_by_key = assessment.get("evidence_by_key", {})
    for item in claim.get("required_evidence", []):
        if item.get("key") in satisfied_keys:
            proof = _nonempty_strings(evidence_by_key.get(item["key"])) if isinstance(evidence_by_key, dict) else []
            if proof:
                item["satisfied"] = True
                item["evidence"] = sorted(set(_nonempty_strings(item.get("evidence")) + proof))
                new_count += len(proof)

    proof_update = assessment.get("implementation_proof", {})
    if isinstance(proof_update, dict):
        proof = claim.setdefault("implementation_proof", {key: [] for key in PROOF_KEYS})
        for key in PROOF_KEYS:
            proof.setdefault(key, [])
            validated = _validated_proof_paths(proof_update.get(key), artifact_root)
            new_count += _merge_unique(proof[key], validated)

    requested_artifact_status = assessment.get("artifact_status")
    if requested_artifact_status in {"Implemented", "Prototype"} and _proof_complete(claim):
        claim["artifact_status"] = requested_artifact_status

    claim.setdefault("asked_question_ids", []).append(question_id)
    claim["last_question_id"] = question_id
    claim["followup_depth"] = int(claim.get("followup_depth", 0)) + 1
    claim["no_new_evidence_turns"] = 0 if new_count else int(claim.get("no_new_evidence_turns", 0)) + 1
    claim.setdefault("attack_history", []).append({
        "question_id": question_id,
        "attack_mode": attack_mode,
        "new_evidence_count": new_count,
        "result": assessment.get("result", "assessed"),
    })

    max_followups = int(updated.get("session", {}).get("max_followups_per_claim", 5))
    if claim["no_new_evidence_turns"] >= 2 or claim["followup_depth"] >= max_followups:
        claim["branch_closed"] = True
        claim["closure_reason"] = (
            "two_turns_without_new_evidence"
            if claim["no_new_evidence_turns"] >= 2 else "followup_budget_exhausted"
        )

    recompute_state(claim)
    if claim["status"] == "verified":
        claim["branch_closed"] = True
        claim["closure_reason"] = "verification_gate_passed"

    session = updated.setdefault("session", {})
    session["active_claim_id"] = None if claim.get("branch_closed") else claim_id
    session["updated_at"] = date.today().isoformat()
    return updated


def _load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="通用对抗式面试状态机")
    subparsers = parser.add_subparsers(dest="command", required=True)
    next_parser = subparsers.add_parser("next", help="选择下一个 Claim 与攻击模式")
    next_parser.add_argument("session", type=Path)
    record_parser = subparsers.add_parser("record", help="记录一轮评估并重算状态")
    record_parser.add_argument("session", type=Path)
    record_parser.add_argument("assessment", type=Path)
    record_parser.add_argument("--output", type=Path)
    record_parser.add_argument(
        "--artifact-root", type=Path,
        help="implementation_proof 相对路径的根目录；默认是 session 所在目录",
    )
    args = parser.parse_args(argv)

    try:
        document = _load(args.session)
        if args.command == "next":
            result = next_question(document)
        else:
            assessment = _load(args.assessment)
            result = record_turn(
                document, assessment["claim_id"], assessment,
                artifact_root=args.artifact_root or args.session.parent,
            )
            if args.output:
                args.output.write_text(
                    json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
                )
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    except (OSError, json.JSONDecodeError, KeyError, ValueError) as exc:
        print(f"interview engine: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
