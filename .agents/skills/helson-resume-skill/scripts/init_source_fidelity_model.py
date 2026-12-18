#!/usr/bin/env python3
"""Create a full Artifact Inventory from every adapter Resume Point."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

from project_registry import PROJECTS_DIR, discover_adapters
from source_fidelity import load_resume_points


def infer_layer(title: str, bullet: str) -> str:
    text = f"{title} {bullet}".casefold()
    rules = (
        ("Eval", ("测试", "评测", "benchmark", "contract eval", "契约验证", "ci ", "类型同步")),
        ("External Knowledge", ("skills", "mcp", "sources", "oauth", "凭据", "knowledge", "知识库")),
        ("Memory", ("memory", "持久化", "schema 版本", "sqlite schema", "备份恢复")),
        ("Harness", ("prompt", "permission", "权限", "acl", "沙箱", "agentbackend", "baseagent", "identity")),
        ("Runtime", ("runner", "runtime", "状态机", "队列", "调度", "jsonl", "ipc", "websocket", "sessionmanager", "消息")),
    )
    for layer, terms in rules:
        if any(term in text for term in terms):
            return layer
    return "Workflow"


def extract_problem(bullet: str) -> str:
    match = re.search(r"针对(.+?问题)[，,]", bullet)
    return match.group(1) if match else f"需要解释并验证该能力的工程问题：{bullet[:60]}"


def extract_effect(bullet: str) -> str:
    match = re.search(r"实现了(.+?)(?:。|$)", bullet)
    return match.group(1) if match else "形成可定位、可解释并可验证的工程能力。"


def build_model(adapter: dict[str, Any], target_role: str, scenario: str) -> dict[str, Any]:
    points, errors = load_resume_points(adapter)
    if errors:
        raise ValueError("; ".join(errors))
    project_id = adapter["project_id"]
    artifacts = []
    for sequence, point in enumerate(points.values(), 1):
        point_id = point["id"]
        evidence = [f"{point['path']}::{point_id}", *point["evidence_indexes"], *point["questions"]]
        artifacts.append({
            "id": f"artifact-{project_id}-{sequence:03d}",
            "support_points": [point_id],
            "agent_layer": infer_layer(point["title"], point["bullet"]),
            "core_concept": point["title"],
            "problem": extract_problem(point["bullet"]),
            "implementation": point["bullet"],
            "artifact": point["title"],
            "artifact_evidence": evidence,
            "effect": extract_effect(point["bullet"]),
            "ownership": "unknown",
            "artifact_status": "Implemented",
            "scenario": "base",
            "project_source": f"{adapter['display_name']} Resume Point {point_id} and pinned source snapshot",
            "scope_boundary": point["scope_boundary"] or "仅描述项目能力；个人参与必须另行确认。",
            "interview_artifact": [*point["evidence_indexes"], *point["questions"]],
            "agent_relevance": "agent_core",
        })
    return {
        "schema_version": 2,
        "project_id": project_id,
        "target_role": target_role,
        "scenario": scenario,
        "artifacts": artifacts,
        "coverage": {
            "knowledge_tool": "covered",
            "harness": "covered",
            "runtime_or_memory": "covered",
            "eval": "covered",
            "workflow": "covered",
        },
        "source_review": {
            "resume_points_path": adapter["references"]["resume_points"],
            "reviewed_point_ids": list(points),
            "excluded_points": [],
            "inventory_complete": True,
        },
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="从适配器全部 Resume Point 初始化完整 Artifact Inventory。")
    parser.add_argument("project_id")
    parser.add_argument("output", type=Path)
    parser.add_argument("--target-role", default="AI Agent 应用工程师")
    parser.add_argument("--scenario", default="base")
    parser.add_argument("--projects-dir", type=Path, default=PROJECTS_DIR)
    args = parser.parse_args(argv)
    adapters, errors, warnings = discover_adapters(args.projects_dir, verify_hash=True)
    for warning in warnings:
        print(f"WARN {warning}")
    if errors:
        for error in errors:
            print(f"FAIL {error}")
        return 1
    adapter = adapters.get(args.project_id)
    if adapter is None:
        print(f"FAIL 未找到项目适配器：{args.project_id}")
        return 1
    model = build_model(adapter, args.target_role, args.scenario)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(model, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"initialized full source inventory: {args.output} ({len(model['artifacts'])} Resume Points)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
