#!/usr/bin/env python3
"""Discover and validate Helson Resume project adapters."""

from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from pathlib import Path
from typing import Any


SKILL_ROOT = Path(__file__).resolve().parent.parent
PROJECTS_DIR = SKILL_ROOT / "projects"
PROJECT_ID_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
POINT_PREFIX_RE = re.compile(r"^[A-Z][A-Z0-9]*$")
AGENT_LAYERS = {
    "External Knowledge", "Harness", "Runtime", "Memory", "Eval", "Workflow"
}
REQUIRED_REFERENCES = {
    "profile", "technical_boundaries", "resume_points", "interview_qa", "code_index"
}


def read_json(path: Path) -> tuple[Any | None, list[str]]:
    try:
        return json.loads(path.read_text(encoding="utf-8-sig")), []
    except OSError as exc:
        return None, [f"无法读取 {path}: {exc}"]
    except (UnicodeError, json.JSONDecodeError) as exc:
        return None, [f"{path} 不是合法 UTF-8 JSON: {exc}"]


def inside(root: Path, candidate: Path) -> bool:
    try:
        candidate.resolve().relative_to(root.resolve())
        return True
    except ValueError:
        return False


def resolve_member(root: Path, value: Any, field: str, errors: list[str]) -> Path | None:
    if not isinstance(value, str) or not value.strip():
        errors.append(f"{field} 必须是非空相对路径")
        return None
    path = root / value
    if Path(value).is_absolute() or not inside(root, path):
        errors.append(f"{field} 必须留在适配器目录内: {value!r}")
        return None
    return path


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def validate_adapter(adapter_dir: Path, *, verify_hash: bool = True) -> tuple[dict[str, Any] | None, list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    manifest_path = adapter_dir / "project.json"
    document, load_errors = read_json(manifest_path)
    errors.extend(load_errors)
    if not isinstance(document, dict):
        if not load_errors:
            errors.append(f"{manifest_path} 根节点必须是对象")
        return None, errors, warnings

    required = {
        "schema_version", "project_id", "display_name", "aliases", "source",
        "entrypoints", "references", "support_point_namespaces", "agent_layers",
        "scenario_overrides", "validators",
    }
    missing = required - set(document)
    if missing:
        errors.append(f"project.json 缺少字段: {sorted(missing)}")
    if document.get("schema_version") != 1:
        errors.append("schema_version 必须是 1")

    project_id = document.get("project_id")
    if not isinstance(project_id, str) or not PROJECT_ID_RE.fullmatch(project_id):
        errors.append("project_id 必须使用小写字母、数字和连字符")
    elif project_id != adapter_dir.name:
        errors.append(f"project_id {project_id!r} 必须与目录名 {adapter_dir.name!r} 一致")

    if not isinstance(document.get("display_name"), str) or not document["display_name"].strip():
        errors.append("display_name 必须是非空字符串")
    aliases = document.get("aliases")
    if not isinstance(aliases, list) or not aliases or not all(isinstance(x, str) and x.strip() for x in aliases):
        errors.append("aliases 必须是非空字符串数组")
    elif len({x.strip().casefold() for x in aliases}) != len(aliases):
        errors.append("aliases 不能包含忽略大小写后的重复值")

    source = document.get("source")
    if not isinstance(source, dict):
        errors.append("source 必须是对象")
    else:
        source_required = {"archive", "root_directory", "sha256", "snapshot_date", "source_commit"}
        if source_required - set(source):
            errors.append(f"source 缺少字段: {sorted(source_required - set(source))}")
        archive_value = source.get("archive")
        if archive_value is None:
            warnings.append("source.archive 为空，源码级主张必须标记未核验")
            if source.get("sha256") not in (None, ""):
                errors.append("source.archive 为空时 sha256 必须为 null 或空字符串")
        else:
            archive = resolve_member(adapter_dir, archive_value, "source.archive", errors)
            if archive is not None:
                if not archive.is_file():
                    errors.append(f"source.archive 不存在: {archive_value}")
                elif verify_hash:
                    expected = source.get("sha256")
                    if not isinstance(expected, str) or not re.fullmatch(r"[0-9a-f]{64}", expected):
                        errors.append("source.sha256 必须是 64 位小写十六进制")
                    else:
                        actual = sha256_file(archive)
                        if actual != expected:
                            errors.append(f"source.sha256 不匹配: expected={expected}, actual={actual}")
            if not isinstance(source.get("root_directory"), str) or not source["root_directory"].strip():
                errors.append("source.root_directory 必须是非空字符串")
        snapshot = source.get("snapshot_date")
        try:
            if not isinstance(snapshot, str):
                raise ValueError
            date.fromisoformat(snapshot)
        except ValueError:
            errors.append("source.snapshot_date 必须是合法 YYYY-MM-DD")
        if source.get("source_commit") is not None and not isinstance(source.get("source_commit"), str):
            errors.append("source.source_commit 必须是字符串或 null")

    entrypoints = document.get("entrypoints")
    if not isinstance(entrypoints, list) or not all(isinstance(x, str) and x.strip() for x in entrypoints):
        errors.append("entrypoints 必须是字符串数组")

    references = document.get("references")
    if not isinstance(references, dict):
        errors.append("references 必须是对象")
    else:
        missing_refs = REQUIRED_REFERENCES - set(references)
        if missing_refs:
            errors.append(f"references 缺少字段: {sorted(missing_refs)}")
        for name, value in references.items():
            ref_path = resolve_member(adapter_dir, value, f"references.{name}", errors)
            if ref_path is not None and not ref_path.is_file():
                errors.append(f"references.{name} 不存在: {value}")

    namespaces = document.get("support_point_namespaces")
    if not isinstance(namespaces, dict) or not namespaces:
        errors.append("support_point_namespaces 必须是非空对象")
    else:
        for prefix, limit in namespaces.items():
            if not isinstance(prefix, str) or not POINT_PREFIX_RE.fullmatch(prefix):
                errors.append(f"非法编号前缀: {prefix!r}")
            if isinstance(limit, bool) or not isinstance(limit, int) or limit < 1:
                errors.append(f"编号上限必须是正整数: {prefix!r}")

    layers = document.get("agent_layers")
    if not isinstance(layers, list) or not layers:
        errors.append("agent_layers 必须是非空数组")
    else:
        unknown = set(layers) - AGENT_LAYERS
        if unknown:
            errors.append(f"agent_layers 包含非法值: {sorted(unknown)}")
        if len(set(layers)) != len(layers):
            errors.append("agent_layers 不能重复")

    overrides = document.get("scenario_overrides")
    if not isinstance(overrides, dict):
        errors.append("scenario_overrides 必须是对象")
    else:
        for scenario, value in overrides.items():
            if not isinstance(scenario, str) or not scenario.strip():
                errors.append("scenario_overrides 的键必须是非空字符串")
            ref_path = resolve_member(adapter_dir, value, f"scenario_overrides.{scenario}", errors)
            if ref_path is not None and not ref_path.is_file():
                errors.append(f"scenario_overrides.{scenario} 不存在: {value}")

    validators = document.get("validators")
    if not isinstance(validators, list):
        errors.append("validators 必须是数组")
    else:
        for index, value in enumerate(validators):
            validator = resolve_member(adapter_dir, value, f"validators[{index}]", errors)
            if validator is not None and not validator.is_file():
                errors.append(f"validators[{index}] 不存在: {value}")

    return document, errors, warnings


def discover_adapters(projects_dir: Path = PROJECTS_DIR, *, verify_hash: bool = False) -> tuple[dict[str, dict[str, Any]], list[str], list[str]]:
    adapters: dict[str, dict[str, Any]] = {}
    errors: list[str] = []
    warnings: list[str] = []
    alias_owners: dict[str, str] = {}
    if not projects_dir.is_dir():
        return {}, [f"项目目录不存在: {projects_dir}"], []
    for manifest in sorted(projects_dir.glob("*/project.json")):
        adapter_dir = manifest.parent
        document, adapter_errors, adapter_warnings = validate_adapter(adapter_dir, verify_hash=verify_hash)
        errors.extend(f"{adapter_dir.name}: {item}" for item in adapter_errors)
        warnings.extend(f"{adapter_dir.name}: {item}" for item in adapter_warnings)
        if document is None or adapter_errors:
            continue
        document["_adapter_dir"] = str(adapter_dir.resolve())
        project_id = document["project_id"]
        if project_id in adapters:
            errors.append(f"重复 project_id: {project_id}")
            continue
        adapters[project_id] = document
        names = [project_id, document["display_name"], *document["aliases"]]
        for name in names:
            key = name.strip().casefold()
            previous = alias_owners.get(key)
            if previous and previous != project_id:
                errors.append(f"项目别名冲突 {name!r}: {previous}, {project_id}")
            alias_owners[key] = project_id
    if not adapters and not errors:
        errors.append("没有发现任何项目适配器")
    return adapters, errors, warnings
