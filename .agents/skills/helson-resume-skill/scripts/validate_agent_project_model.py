#!/usr/bin/env python3
"""Validate a project model against dynamically discovered adapters."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

from project_registry import PROJECTS_DIR, discover_adapters
from source_fidelity import archive_members, evidence_member, load_resume_points, normalize


LAYERS = {"External Knowledge", "Harness", "Runtime", "Memory", "Eval", "Workflow"}
STATUSES = {"Implemented", "Prototype", "Scenario Extension", "Design-only"}
OWNERSHIP = {"owner", "participated", "collaborated", "unknown"}
RELEVANCE = {"agent_core", "agent_supporting", "ordinary_infra"}
COVERAGE = {"covered", "weak", "absent", "not_applicable"}
TRACKS = {"access_knowledge", "harness_runtime", "eval_quality"}
TRACK_LIMITS = {
    "access_knowledge": (4, 6),
    "harness_runtime": (5, 8),
    "eval_quality": (3, 4),
}
DOMINANT_SIGNALS = {
    "artifact", "architecture_decision", "failure_handling",
    "verification", "workflow", "measurable_result",
}
STAR_SEMANTICS = {"situation", "task", "action", "result"}
REQUIRED_ROOT = {"schema_version", "project_id", "target_role", "scenario", "artifacts", "coverage"}
REQUIRED_ARTIFACT = {
    "id", "support_points", "agent_layer", "core_concept", "problem", "implementation",
    "artifact", "artifact_evidence", "effect", "ownership", "artifact_status", "scenario",
    "project_source", "scope_boundary", "interview_artifact", "agent_relevance",
}
REQUIRED_COVERAGE = {"knowledge_tool", "harness", "runtime_or_memory", "eval", "workflow"}
PRODUCTION_WORDS = re.compile(r"已上线|投产|生产运行|线上运行|实际提升|实际降低|业务提升")
COMPLETION_WORDS = re.compile(r"实现了|构建了|开发了|部署了|交付了|完成了|打通了|落地了|投入使用")
PLACEHOLDER_WORDS = re.compile(r"TODO|TBD|示例文本")
SLASH = re.compile(r"[/／]")
SOURCE_BRAND = re.compile(r"Mini\s*Claw|Miniclaw|Craft\s*Agents|CraftAgents", re.IGNORECASE)
STAR_LABEL = re.compile(
    r"(?:^|[\s；;。])(?:S|T|A|R|Situation|Task|Action|Result)\s*[:：]", re.IGNORECASE
)
AGENT_CAPABILITY = re.compile(
    r"Agent|Harness|Runtime|MCP|Skill|Tool|Prompt|Context|Memory|Workflow|Eval|Benchmark|Trace|"
    r"Knowledge\s*Base|RAG|LLM|Wiki|Reviewer|Session|模型|知识库|向量库|工具调用|上下文|记忆|评测|工作流|沙箱|调度",
    re.IGNORECASE,
)
REQUIRED_CANDIDATE = {
    "id", "track", "artifact_refs", "primary_artifact_ref", "summary_title",
    "agent_capability", "star_semantics", "dominant_signal", "teaching_bullet",
    "resume_bullet", "implementation_anchors", "mechanism_chain", "domain_artifact",
    "distinctive_mechanism", "scenario_overlay", "selected",
    "source_point_refs", "source_evidence_refs", "source_fidelity",
}
REQUIRED_SOURCE_REVIEW = {
    "resume_points_path", "reviewed_point_ids", "excluded_points", "inventory_complete",
}
REQUIRED_FIDELITY = {
    "source_facts", "resume_facts", "tradeoff", "failure_path",
    "verification_path", "result_or_boundary",
}
MIN_TEACHING_CHARS = 180
MIN_RESUME_CHARS = 120
PROBLEM_OPENING = re.compile(r"^(?:面对|针对|围绕)")
CONNECTOR = re.compile(r"面对|针对|围绕|负责|承担|通过|借助|以|再|随后|最终|使|从而")


def _nonempty(value: Any, path: str, errors: list[str]) -> None:
    if not isinstance(value, str) or not value.strip():
        errors.append(f"{path} 必须是非空字符串")


def _strings(value: Any, path: str, errors: list[str], *, allow_empty: bool = False) -> None:
    if not isinstance(value, list):
        errors.append(f"{path} 必须是数组")
        return
    if not allow_empty and not value:
        errors.append(f"{path} 不能为空")
    for index, item in enumerate(value):
        _nonempty(item, f"{path}[{index}]", errors)


def _point_valid(point: str, namespaces: dict[str, int]) -> bool:
    for prefix in sorted(namespaces, key=len, reverse=True):
        match = re.fullmatch(re.escape(prefix) + r"(\d+)", point)
        if match:
            return 1 <= int(match.group(1)) <= namespaces[prefix]
    return False


def _connector_signature(bullet: str, title: str) -> tuple[str, ...]:
    body = bullet.removeprefix(f"**{title}**").strip()
    return tuple(CONNECTOR.findall(body))


def _validate_source_review(
    review: Any,
    artifacts: list[dict[str, Any]],
    source_points: dict[str, dict[str, Any]],
    expected_path: str | None,
    errors: list[str],
) -> None:
    if not isinstance(review, dict):
        errors.append("source_review 必须是对象")
        return
    missing = REQUIRED_SOURCE_REVIEW - set(review)
    if missing:
        errors.append(f"source_review 缺少字段：{sorted(missing)}")
    if review.get("resume_points_path") != expected_path:
        errors.append("source_review.resume_points_path 必须等于适配器声明的 resume_points 路径")
    if review.get("inventory_complete") is not True:
        errors.append("source_review.inventory_complete 必须为 true")
    reviewed = review.get("reviewed_point_ids")
    _strings(reviewed, "source_review.reviewed_point_ids", errors)
    reviewed_set = set(reviewed) if isinstance(reviewed, list) else set()
    expected = set(source_points)
    if reviewed_set != expected:
        missing_points = sorted(expected - reviewed_set)
        extra_points = sorted(reviewed_set - expected)
        if missing_points:
            errors.append(f"source_review 未审阅 Resume Point：{missing_points}")
        if extra_points:
            errors.append(f"source_review 包含未知 Resume Point：{extra_points}")

    excluded = review.get("excluded_points")
    if not isinstance(excluded, list):
        errors.append("source_review.excluded_points 必须是数组")
        excluded_ids: set[str] = set()
    else:
        excluded_ids = set()
        for index, item in enumerate(excluded):
            path = f"source_review.excluded_points[{index}]"
            if not isinstance(item, dict):
                errors.append(f"{path} 必须是对象")
                continue
            point_id = item.get("id")
            reason = item.get("reason")
            _nonempty(point_id, f"{path}.id", errors)
            _nonempty(reason, f"{path}.reason", errors)
            if isinstance(point_id, str):
                if point_id not in expected:
                    errors.append(f"{path}.id 不是当前适配器 Resume Point：{point_id}")
                if point_id in excluded_ids:
                    errors.append(f"{path}.id 重复：{point_id}")
                excluded_ids.add(point_id)

    mapped = {
        point
        for artifact in artifacts
        for point in artifact.get("support_points", [])
        if point in expected
    }
    overlap = mapped & excluded_ids
    if overlap:
        errors.append(f"Resume Point 不能同时映射 Artifact 又被排除：{sorted(overlap)}")
    uncovered = expected - mapped - excluded_ids
    if uncovered:
        errors.append(f"Resume Point 未映射 Artifact 且未说明排除原因：{sorted(uncovered)}")


def _validate_candidate_menu(
    menu: Any,
    artifact_map: dict[str, dict[str, Any]],
    artifact_scenarios: dict[str, str],
    source_points: dict[str, dict[str, Any]],
    source_members: set[str],
    adapter: dict[str, Any],
    errors: list[str],
    warnings: list[str],
) -> None:
    if not isinstance(menu, dict):
        errors.append("candidate_menu 必须是对象")
        return
    for field in ("project_name", "project_intro"):
        _nonempty(menu.get(field), f"candidate_menu.{field}", errors)
    project_name = menu.get("project_name")
    if isinstance(project_name, str):
        if SLASH.search(project_name):
            errors.append("candidate_menu.project_name 禁止使用斜杠")
        if SOURCE_BRAND.search(project_name):
            errors.append("candidate_menu.project_name 不得直接使用源码项目品牌")

    artifact_ids = set(artifact_map)
    items = menu.get("items")
    if not isinstance(items, list):
        errors.append("candidate_menu.items 必须是数组")
        return
    if not 12 <= len(items) <= 18:
        errors.append("candidate_menu.items 必须包含 12–18 条候选")

    track_counts = {track: 0 for track in TRACKS}
    selected_counts = {track: 0 for track in TRACKS}
    seen_ids: set[str] = set()
    seen_titles: set[str] = set()
    seen_teaching: set[str] = set()
    seen_resume: set[str] = set()
    selected_items: list[dict[str, Any]] = []
    primary_counts: dict[str, int] = {}
    for index, item in enumerate(items):
        path = f"candidate_menu.items[{index}]"
        if not isinstance(item, dict):
            errors.append(f"{path} 必须是对象")
            continue
        missing = REQUIRED_CANDIDATE - set(item)
        if missing:
            errors.append(f"{path} 缺少字段：{sorted(missing)}")
        for field in (
            "id", "primary_artifact_ref", "agent_capability", "summary_title",
            "teaching_bullet", "resume_bullet", "domain_artifact", "distinctive_mechanism",
        ):
            if field in item:
                _nonempty(item[field], f"{path}.{field}", errors)

        candidate_id = item.get("id")
        if isinstance(candidate_id, str):
            if candidate_id in seen_ids:
                errors.append(f"{path}.id 重复：{candidate_id}")
            seen_ids.add(candidate_id)
        track = item.get("track")
        if track not in TRACKS:
            errors.append(f"{path}.track 必须是：{sorted(TRACKS)}")
        else:
            track_counts[track] += 1

        refs = item.get("artifact_refs")
        _strings(refs, f"{path}.artifact_refs", errors)
        if isinstance(refs, list):
            unknown = [ref for ref in refs if ref not in artifact_ids]
            if unknown:
                errors.append(f"{path}.artifact_refs 引用了未知 Artifact：{unknown}")
        primary = item.get("primary_artifact_ref")
        if isinstance(primary, str):
            if not isinstance(refs, list) or primary not in refs:
                errors.append(f"{path}.primary_artifact_ref 必须包含在 artifact_refs 中")
            primary_counts[primary] = primary_counts.get(primary, 0) + 1

        point_refs = item.get("source_point_refs")
        _strings(point_refs, f"{path}.source_point_refs", errors)
        if isinstance(point_refs, list):
            unknown_points = [point for point in point_refs if point not in source_points]
            if unknown_points:
                errors.append(f"{path}.source_point_refs 包含未知 Resume Point：{unknown_points}")
            linked_points: set[str] = set()
            if isinstance(refs, list):
                linked_points = {
                    point
                    for ref in refs if ref in artifact_map
                    for point in artifact_map[ref].get("support_points", [])
                }
            missing_links = set(point_refs) - linked_points
            if missing_links:
                errors.append(f"{path}.source_point_refs 未由引用 Artifact 支撑：{sorted(missing_links)}")

        evidence_refs = item.get("source_evidence_refs")
        _strings(evidence_refs, f"{path}.source_evidence_refs", errors)
        if isinstance(evidence_refs, list):
            if len(evidence_refs) < 2:
                errors.append(f"{path}.source_evidence_refs 至少需要源码与测试两个定位")
            for evidence_ref in evidence_refs:
                if not isinstance(evidence_ref, str):
                    continue
                member = evidence_member(evidence_ref, adapter)
                if member not in source_members:
                    errors.append(f"{path}.source_evidence_refs 源码归档中不存在：{evidence_ref}")

        title = item.get("summary_title")
        capability = item.get("agent_capability")
        if isinstance(capability, str) and not AGENT_CAPABILITY.search(capability):
            errors.append(f"{path}.agent_capability 必须是可识别的 Agent 系统能力")
        if isinstance(title, str):
            normalized_title = re.sub(r"\s+", "", title).casefold()
            if SLASH.search(title):
                errors.append(f"{path}.summary_title 禁止使用斜杠")
            if normalized_title in seen_titles:
                errors.append(f"{path}.summary_title 与其他候选重复")
            if isinstance(capability, str) and capability.casefold() not in title.casefold():
                errors.append(f"{path}.summary_title 必须包含 agent_capability")
            seen_titles.add(normalized_title)

        anchors = item.get("implementation_anchors")
        _strings(anchors, f"{path}.implementation_anchors", errors)
        if isinstance(anchors, list) and len(anchors) < 2:
            errors.append(f"{path}.implementation_anchors 至少需要 2 个技术锚点")
        chain = item.get("mechanism_chain")
        _strings(chain, f"{path}.mechanism_chain", errors)
        if isinstance(chain, list) and len(chain) < 3:
            errors.append(f"{path}.mechanism_chain 至少需要 3 个实现步骤")

        semantics = item.get("star_semantics")
        if not isinstance(semantics, dict):
            errors.append(f"{path}.star_semantics 必须是对象")
        else:
            missing_semantics = STAR_SEMANTICS - set(semantics)
            if missing_semantics:
                errors.append(f"{path}.star_semantics 缺少字段：{sorted(missing_semantics)}")
            for field in STAR_SEMANTICS:
                if field in semantics:
                    _nonempty(semantics[field], f"{path}.star_semantics.{field}", errors)

        signal = item.get("dominant_signal")
        if signal not in DOMINANT_SIGNALS:
            errors.append(f"{path}.dominant_signal 必须是：{sorted(DOMINANT_SIGNALS)}")
        if track == "eval_quality" and signal != "verification":
            errors.append(f"{path}：Eval 候选必须以 verification 为主卖点")

        for bullet_field, seen in (("teaching_bullet", seen_teaching), ("resume_bullet", seen_resume)):
            bullet = item.get(bullet_field)
            if not isinstance(bullet, str):
                continue
            normalized = re.sub(r"\s+", "", bullet).casefold()
            if "\n" in bullet.strip():
                errors.append(f"{path}.{bullet_field} 必须是一段连续自然语言")
            if STAR_LABEL.search(bullet):
                errors.append(f"{path}.{bullet_field} 不得显示 STAR 标签")
            if isinstance(title, str) and not bullet.startswith(f"**{title}**"):
                errors.append(f"{path}.{bullet_field} 必须以对应黑体摘要开头")
            if isinstance(capability, str) and capability.casefold() not in bullet.casefold():
                errors.append(f"{path}.{bullet_field} 必须写出 agent_capability")
            if isinstance(anchors, list):
                hits = sum(
                    1 for anchor in anchors
                    if isinstance(anchor, str) and anchor.casefold() in bullet.casefold()
                )
                if hits < 2:
                    errors.append(f"{path}.{bullet_field} 至少写出 2 个 implementation_anchors")
            if normalized in seen:
                errors.append(f"{path}.{bullet_field} 与其他候选重复")
            seen.add(normalized)

        teaching = item.get("teaching_bullet")
        resume = item.get("resume_bullet")
        fidelity = item.get("source_fidelity")
        if not isinstance(fidelity, dict):
            errors.append(f"{path}.source_fidelity 必须是对象")
        else:
            missing_fidelity = REQUIRED_FIDELITY - set(fidelity)
            if missing_fidelity:
                errors.append(f"{path}.source_fidelity 缺少字段：{sorted(missing_fidelity)}")
            source_facts = fidelity.get("source_facts")
            resume_facts = fidelity.get("resume_facts")
            _strings(source_facts, f"{path}.source_fidelity.source_facts", errors)
            _strings(resume_facts, f"{path}.source_fidelity.resume_facts", errors)
            if isinstance(source_facts, list) and len(source_facts) < 6:
                errors.append(f"{path}.source_fidelity.source_facts 至少需要 6 个来源事实锚点")
            if isinstance(resume_facts, list) and len(resume_facts) < 4:
                errors.append(f"{path}.source_fidelity.resume_facts 至少需要 4 个终稿保留事实")
            if isinstance(source_facts, list) and isinstance(resume_facts, list):
                if not set(resume_facts).issubset(set(source_facts)):
                    errors.append(f"{path}.source_fidelity.resume_facts 必须是 source_facts 子集")
                source_text = " ".join(
                    source_points[point]["bullet"]
                    for point in point_refs if isinstance(point_refs, list) and point in source_points
                )
                for fact in source_facts:
                    if isinstance(fact, str) and normalize(fact) not in normalize(source_text):
                        errors.append(f"{path}.source_fidelity.source_facts 不存在于引用 Resume Point：{fact!r}")
                    if isinstance(fact, str) and isinstance(teaching, str) and normalize(fact) not in normalize(teaching):
                        errors.append(f"{path}.teaching_bullet 丢失来源事实：{fact!r}")
                for fact in resume_facts:
                    if isinstance(fact, str) and isinstance(resume, str) and normalize(fact) not in normalize(resume):
                        errors.append(f"{path}.resume_bullet 丢失终稿保留事实：{fact!r}")
            for field in ("tradeoff", "failure_path", "verification_path", "result_or_boundary"):
                value = fidelity.get(field)
                _nonempty(value, f"{path}.source_fidelity.{field}", errors)
                if isinstance(value, str) and isinstance(teaching, str) and normalize(value) not in normalize(teaching):
                    errors.append(f"{path}.teaching_bullet 缺少 {field}：{value!r}")
            result = fidelity.get("result_or_boundary")
            if isinstance(result, str) and isinstance(resume, str) and normalize(result) not in normalize(resume):
                errors.append(f"{path}.resume_bullet 缺少结果或边界：{result!r}")

        if isinstance(teaching, str) and len(teaching) < MIN_TEACHING_CHARS:
            errors.append(f"{path}.teaching_bullet 少于 {MIN_TEACHING_CHARS} 字，无法承载完整机制与验证链")
        if isinstance(resume, str) and len(resume) < MIN_RESUME_CHARS:
            errors.append(f"{path}.resume_bullet 少于 {MIN_RESUME_CHARS} 字，信息密度不足")
        if isinstance(teaching, str) and isinstance(resume, str):
            if len(teaching) < len(resume) + 40:
                errors.append(f"{path}.teaching_bullet 必须比 resume_bullet 至少多 40 字")
            if normalize(teaching) == normalize(resume):
                errors.append(f"{path}.teaching_bullet 不能与 resume_bullet 相同")
        if isinstance(chain, list) and isinstance(teaching, str):
            missing_steps = [step for step in chain if isinstance(step, str) and normalize(step) not in normalize(teaching)]
            if missing_steps:
                errors.append(f"{path}.teaching_bullet 未展开 mechanism_chain：{missing_steps}")
        if isinstance(chain, list) and isinstance(resume, str):
            resume_step_hits = sum(
                1 for step in chain if isinstance(step, str) and normalize(step) in normalize(resume)
            )
            if resume_step_hits < 2:
                errors.append(f"{path}.resume_bullet 至少保留 2 个 mechanism_chain 步骤")

        for field in ("scenario_overlay", "selected"):
            if field in item and not isinstance(item[field], bool):
                errors.append(f"{path}.{field} 必须是布尔值")
        if item.get("selected") is True and track in TRACKS:
            selected_counts[track] += 1
            selected_items.append(item)
        if item.get("scenario_overlay") is True and isinstance(refs, list):
            scenarios = {artifact_scenarios.get(ref) for ref in refs if ref in artifact_scenarios}
            if "base" not in scenarios or not any(value and value != "base" for value in scenarios):
                errors.append(f"{path}：场景候选必须同时引用 base Artifact 和领域 Artifact")

    for track, (minimum, maximum) in TRACK_LIMITS.items():
        if not minimum <= track_counts[track] <= maximum:
            errors.append(f"candidate_menu 中 {track} 必须有 {minimum}–{maximum} 条")
    selected_total = sum(selected_counts.values())
    if not 4 <= selected_total <= 6:
        errors.append("candidate_menu 必须选择 4–6 条成稿")
    if selected_counts["access_knowledge"] < 1:
        errors.append("成稿至少选择 1 条能力与知识接入候选")
    if not 2 <= selected_counts["harness_runtime"] <= 3:
        errors.append("成稿必须选择 2–3 条 Agent Harness 与 Runtime 候选")
    if selected_counts["eval_quality"] < 1:
        errors.append("成稿至少选择 1 条 Agent Eval 与质量保障候选")
    if not any(item.get("dominant_signal") == "artifact" for item in selected_items):
        errors.append("成稿至少选择 1 条 artifact 驱动候选")
    if not any(item.get("dominant_signal") in {"architecture_decision", "failure_handling"} for item in selected_items):
        errors.append("成稿至少选择 1 条 architecture_decision 或 failure_handling 驱动候选")

    problem_openings = 0
    for item in selected_items:
        title = item.get("summary_title")
        bullet = item.get("resume_bullet")
        if isinstance(title, str) and isinstance(bullet, str):
            body = bullet.removeprefix(f"**{title}**").strip()
            problem_openings += int(bool(PROBLEM_OPENING.search(body)))
    if problem_openings > 2:
        errors.append("成稿以问题词开头的 Bullet 最多 2 条")

    for left, right in zip(selected_items, selected_items[1:]):
        values = (
            left.get("summary_title"), right.get("summary_title"),
            left.get("resume_bullet"), right.get("resume_bullet"),
        )
        if not all(isinstance(value, str) for value in values):
            continue
        left_signature = _connector_signature(left["resume_bullet"], left["summary_title"])
        right_signature = _connector_signature(right["resume_bullet"], right["summary_title"])
        if len(left_signature) >= 2 and left_signature == right_signature:
            errors.append(
                f"成稿相邻候选 {left.get('id')} 与 {right.get('id')} 复用了相同连接词链：{left_signature}"
            )
    for artifact_id, count in primary_counts.items():
        if count > 2:
            warnings.append(
                f"candidate_menu：{artifact_id} 被 {count} 条候选重复作为主要 Artifact，请对抗检查是否拆分过度"
            )


def validate_model(document: Any, adapters: dict[str, dict[str, Any]]) -> tuple[int, list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    if not isinstance(document, dict):
        return 0, ["文档根节点必须是对象"], warnings
    missing = REQUIRED_ROOT - set(document)
    if missing:
        errors.append(f"根节点缺少字段: {sorted(missing)}")
    if document.get("schema_version") != 2:
        errors.append("schema_version 必须是 2")
    project_id = document.get("project_id")
    adapter = adapters.get(project_id)
    if adapter is None:
        errors.append(f"project_id 没有对应适配器: {project_id!r}")
        namespaces: dict[str, int] = {}
        source_points: dict[str, dict[str, Any]] = {}
        source_members: set[str] = set()
    else:
        namespaces = adapter["support_point_namespaces"]
        source_points, source_errors = load_resume_points(adapter)
        errors.extend(f"resume_points: {item}" for item in source_errors)
        source_members, archive_errors = archive_members(adapter)
        errors.extend(f"source_archive: {item}" for item in archive_errors)
    for field in ("target_role", "scenario"):
        if field in document:
            _nonempty(document[field], field, errors)

    coverage = document.get("coverage")
    if not isinstance(coverage, dict):
        errors.append("coverage 必须是对象")
    else:
        missing_coverage = REQUIRED_COVERAGE - set(coverage)
        if missing_coverage:
            errors.append(f"coverage 缺少字段: {sorted(missing_coverage)}")
        for field in REQUIRED_COVERAGE:
            if field in coverage and coverage[field] not in COVERAGE:
                errors.append(f"coverage.{field} 必须是: {sorted(COVERAGE)}")

    artifacts = document.get("artifacts")
    if not isinstance(artifacts, list):
        errors.append("artifacts 必须是数组")
        return 0, errors, warnings
    seen_ids: set[str] = set()
    artifact_scenarios: dict[str, str] = {}
    artifact_map: dict[str, dict[str, Any]] = {}
    for index, artifact in enumerate(artifacts):
        path = f"artifacts[{index}]"
        if not isinstance(artifact, dict):
            errors.append(f"{path} 必须是对象")
            continue
        missing_artifact = REQUIRED_ARTIFACT - set(artifact)
        if missing_artifact:
            errors.append(f"{path} 缺少字段: {sorted(missing_artifact)}")
        for field in (
            "id", "core_concept", "problem", "implementation", "artifact", "effect",
            "scenario", "project_source", "scope_boundary",
        ):
            if field in artifact:
                _nonempty(artifact[field], f"{path}.{field}", errors)
                if isinstance(artifact[field], str) and PLACEHOLDER_WORDS.search(artifact[field]):
                    errors.append(f"{path}.{field} 包含未完成占位符")
        artifact_id = artifact.get("id")
        if isinstance(artifact_id, str):
            expected_prefix = f"artifact-{project_id}-" if isinstance(project_id, str) else "artifact-"
            if not artifact_id.startswith(expected_prefix):
                errors.append(f"{path}.id 必须以 {expected_prefix!r} 开头")
            if artifact_id in seen_ids:
                errors.append(f"{path}.id 重复: {artifact_id}")
            seen_ids.add(artifact_id)
            artifact_map[artifact_id] = artifact
            if isinstance(artifact.get("scenario"), str):
                artifact_scenarios[artifact_id] = artifact["scenario"]
        for field, allowed in (
            ("agent_layer", LAYERS), ("artifact_status", STATUSES),
            ("ownership", OWNERSHIP), ("agent_relevance", RELEVANCE),
        ):
            if field in artifact and artifact[field] not in allowed:
                errors.append(f"{path}.{field} 必须是: {sorted(allowed)}")
        points = artifact.get("support_points")
        _strings(points, f"{path}.support_points", errors, allow_empty=True)
        if isinstance(points, list):
            for point in points:
                if isinstance(point, str) and not _point_valid(point, namespaces):
                    errors.append(f"{path}.support_points 不属于项目 {project_id}: {point!r}")
        _strings(artifact.get("artifact_evidence"), f"{path}.artifact_evidence", errors)
        _strings(artifact.get("interview_artifact"), f"{path}.interview_artifact", errors)

        status = artifact.get("artifact_status")
        combined = " ".join(str(artifact.get(field, "")) for field in ("implementation", "effect"))
        evidence = artifact.get("artifact_evidence")
        if status == "Implemented" and isinstance(evidence, list) and not evidence:
            errors.append(f"{path}: Implemented 必须有 artifact_evidence")
        if status in {"Scenario Extension", "Design-only"} and PRODUCTION_WORDS.search(combined):
            errors.append(f"{path}: {status} 不能声称生产落地或实际业务提升")
        if status in {"Scenario Extension", "Design-only"} and COMPLETION_WORDS.search(combined):
            errors.append(f"{path}: {status} 不能使用完成式实现动词")
        if artifact.get("ownership") == "unknown":
            warnings.append(f"{path}: ownership 未确认，不能生成个人 Owner 表述")
        if artifact.get("agent_relevance") == "ordinary_infra":
            warnings.append(f"{path}: ordinary_infra 默认不进入 Agent 核心 Bullet")
    if "candidate_menu" in document:
        expected_path = None
        if isinstance(adapter, dict) and isinstance(adapter.get("references"), dict):
            expected_path = adapter["references"].get("resume_points")
        _validate_source_review(
            document.get("source_review"), artifacts, source_points, expected_path, errors
        )
        _validate_candidate_menu(
            document["candidate_menu"], artifact_map, artifact_scenarios,
            source_points, source_members, adapter or {}, errors, warnings
        )
    return len(artifacts), errors, warnings


def load_model(path: Path, adapters: dict[str, dict[str, Any]]) -> tuple[Any | None, int, list[str], list[str]]:
    try:
        document = json.loads(path.read_text(encoding="utf-8-sig"))
    except OSError as exc:
        return None, 0, [f"无法读取 {path}: {exc}"], []
    except (UnicodeError, json.JSONDecodeError) as exc:
        return None, 0, [f"{path} 不是合法 UTF-8 JSON: {exc}"], []
    count, errors, warnings = validate_model(document, adapters)
    return document, count, errors, warnings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="校验 Agent Project Model。")
    parser.add_argument("model", type=Path)
    parser.add_argument("--projects-dir", type=Path, default=PROJECTS_DIR)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    adapters, adapter_errors, adapter_warnings = discover_adapters(args.projects_dir, verify_hash=False)
    _, count, errors, warnings = load_model(args.model, adapters)
    errors = adapter_errors + errors
    warnings = adapter_warnings + warnings
    result = {"ok": not errors, "artifact_count": count, "errors": errors, "warnings": warnings}
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"agent project model validation: {'passed' if not errors else 'failed'} ({count} artifact(s))")
        for warning in warnings:
            print(f"  WARN  {warning}")
        for error in errors:
            print(f"  FAIL  {error}")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
