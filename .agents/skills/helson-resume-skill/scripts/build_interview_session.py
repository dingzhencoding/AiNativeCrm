#!/usr/bin/env python3
"""Build a generic interview-session v2 from Claim Ledger and Project Models."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import zipfile
from datetime import date
from pathlib import Path, PurePosixPath
from typing import Any


PROOF_KEYS = (
    "domain_schema", "fixture", "connector_or_tool", "workflow",
    "trace", "eval_dataset", "reviewer_or_approval", "tests",
)
REQUIRED_EVIDENCE = (
    ("architecture", "输入、边界、状态变化与输出"),
    ("implementation", "文件、符号、关键分支与测试"),
    ("tradeoff", "被放弃的方案、选择理由与代价"),
    ("failure", "失败路径、可观测信号与恢复边界"),
    ("ownership", "个人动作、团队动作与上游事实分界"),
)


def _safe_source_anchor(raw: Any) -> dict[str, Any] | None:
    if not isinstance(raw, str):
        return None
    value = raw.strip()
    if not value or value.startswith(("R", "W", "S", "acceptance", "agriculture")):
        return None
    if "::" in value:
        path_text, locator = value.split("::", 1)
    else:
        match = re.match(r"^([^\s]+\.(?:ts|tsx|js|py|json|md))(?:\s+(.+))?$", value)
        if not match:
            return None
        path_text, locator = match.group(1), match.group(2) or "file"
    path_text = path_text.strip()
    path = PurePosixPath(path_text)
    if path.is_absolute() or ".." in path.parts or "\\" in path_text:
        return None
    kind = "test" if "test" in path_text.lower() else "source"
    return {"path": path_text, "locator": locator.strip(), "kind": kind, "verified": False}


def _verified_source_indexes(projects_root: Path) -> dict[str, set[str]]:
    """Read adapters dynamically and return archive paths only after SHA verification."""
    indexes: dict[str, set[str]] = {}
    for manifest_path in sorted(projects_root.glob("*/project.json")):
        manifest = json.loads(manifest_path.read_text(encoding="utf-8-sig"))
        project_id = manifest.get("project_id")
        source = manifest.get("source", {})
        archive = manifest_path.parent / source.get("archive", "")
        expected_hash = source.get("sha256")
        root_directory = source.get("root_directory", "")
        if not isinstance(project_id, str) or not archive.is_file() or not expected_hash:
            continue
        actual_hash = hashlib.sha256(archive.read_bytes()).hexdigest()
        if actual_hash != expected_hash:
            raise ValueError(f"{project_id} 源码 ZIP 哈希不匹配")
        with zipfile.ZipFile(archive) as source_zip:
            members = set(source_zip.namelist())
        indexes[project_id] = {
            member[len(root_directory):] if member.startswith(root_directory) else member
            for member in members
        }
    return indexes


def build_session(
    ledger: dict[str, Any], models: list[dict[str, Any]], *,
    session_id: str, role: str, duration_minutes: int = 30,
    projects_root: Path | None = None,
) -> dict[str, Any]:
    source_indexes = _verified_source_indexes(projects_root) if projects_root else {}
    artifacts: dict[tuple[str, str], dict[str, Any]] = {}
    for model in models:
        project_id = model.get("project_id")
        for artifact in model.get("artifacts", []):
            if isinstance(project_id, str) and isinstance(artifact, dict):
                artifacts[(project_id, artifact.get("id"))] = artifact

    claims: list[dict[str, Any]] = []
    for source_claim in ledger.get("claims", []):
        if not isinstance(source_claim, dict) or "interview" not in source_claim.get("allowed_uses", []):
            continue
        project_id = source_claim.get("project_id")
        linked = [
            artifacts[(project_id, ref)] for ref in source_claim.get("artifact_refs", [])
            if (project_id, ref) in artifacts
        ]
        if not linked:
            raise ValueError(f"Claim 没有可用 Artifact：{source_claim.get('id')}")
        scenario_artifacts = [item for item in linked if item.get("scenario") not in (None, "", "base")]
        scenario_route = scenario_artifacts[0].get("scenario") if scenario_artifacts else "base"
        primary = scenario_artifacts[0] if scenario_artifacts else linked[0]
        anchors: list[dict[str, Any]] = []
        seen_anchors: set[tuple[str, str]] = set()
        for artifact in linked:
            for raw in artifact.get("artifact_evidence", []):
                anchor = _safe_source_anchor(raw)
                if anchor and (anchor["path"], anchor["locator"]) not in seen_anchors:
                    anchor["verified"] = anchor["path"] in source_indexes.get(project_id, set())
                    anchors.append(anchor)
                    seen_anchors.add((anchor["path"], anchor["locator"]))
        ownership = source_claim.get("attribution_scope", "unknown")
        if ownership not in {"personal", "team", "project", "scenario"}:
            ownership = "unknown"
        evidence_level = "scenario_design" if scenario_route != "base" else (
            "source_plus_test" if any(anchor["kind"] == "test" for anchor in anchors) else "project_source"
        )
        claims.append({
            "claim_id": source_claim["id"],
            "project_id": project_id,
            "bullet_id": source_claim["id"].replace("claim-", "bullet-", 1),
            "agent_layer": primary.get("agent_layer"),
            "scenario_route": scenario_route,
            "claim_text": source_claim.get("candidate_wording", ""),
            "artifact_status": primary.get("artifact_status", "Design-only"),
            "status": "not_covered",
            "mastery_state": "unverified",
            "risk_score": 85 if scenario_route != "base" else 65,
            "source_anchors": anchors,
            "evidence_level": evidence_level,
            "ownership_scope": ownership,
            "required_evidence": [
                {"key": key, "description": description, "satisfied": False, "evidence": []}
                for key, description in REQUIRED_EVIDENCE
            ],
            "evidence_found": [],
            "missing": ["尚未开始提问"],
            "contradictions": [],
            "implementation_proof": {key: [] for key in PROOF_KEYS},
            "followup_depth": 0,
            "no_new_evidence_turns": 0,
            "last_question_id": f"{source_claim['id']}-seed",
            "asked_question_ids": [],
            "attack_history": [],
            "branch_closed": False,
            "closure_reason": None,
        })
    return {
        "schema_version": 2,
        "session": {
            "session_id": session_id,
            "role": role,
            "round": "技术面",
            "duration_minutes": duration_minutes,
            "feedback_policy": "deferred",
            "hint_policy": "on_request",
            "max_followups_per_claim": 5,
            "active_claim_id": None,
            "updated_at": date.today().isoformat(),
        },
        "claims": claims,
    }


def _load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="从 Claim Ledger 与 Project Model 生成 Interview Session v2")
    parser.add_argument("--ledger", type=Path, required=True)
    parser.add_argument("--model", type=Path, action="append", required=True)
    parser.add_argument("--session-id", required=True)
    parser.add_argument("--role", default="AI Agent 应用工程师")
    parser.add_argument("--duration", type=int, default=30)
    parser.add_argument(
        "--projects-root", type=Path,
        default=Path(__file__).resolve().parents[1] / "projects",
        help="用于重新校验源码 ZIP 哈希与锚点存在性",
    )
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        document = build_session(
            _load(args.ledger), [_load(path) for path in args.model],
            session_id=args.session_id, role=args.role, duration_minutes=args.duration,
            projects_root=args.projects_root,
        )
        args.output.write_text(json.dumps(document, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"interview session: {len(document['claims'])} claims -> {args.output}")
        return 0
    except (OSError, json.JSONDecodeError, KeyError, ValueError) as exc:
        print(f"build interview session: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
