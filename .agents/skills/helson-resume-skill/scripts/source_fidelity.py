#!/usr/bin/env python3
"""Load adapter Resume Points and verify source-evidence paths."""

from __future__ import annotations

import re
import zipfile
from pathlib import Path
from typing import Any


POINT_ID = re.compile(r"^[A-Z][A-Z0-9]*\d+$")


def adapter_root(adapter: dict[str, Any]) -> Path | None:
    value = adapter.get("_adapter_dir")
    return Path(value) if isinstance(value, str) and value else None


def load_resume_points(adapter: dict[str, Any]) -> tuple[dict[str, dict[str, Any]], list[str]]:
    errors: list[str] = []
    root = adapter_root(adapter)
    references = adapter.get("references", {})
    relative = references.get("resume_points") if isinstance(references, dict) else None
    if root is None or not isinstance(relative, str):
        return {}, ["适配器缺少可解析的 resume_points 路径"]
    path = root / relative
    try:
        lines = path.read_text(encoding="utf-8-sig").splitlines()
    except (OSError, UnicodeError) as exc:
        return {}, [f"无法读取 Resume Points: {exc}"]
    points: dict[str, dict[str, Any]] = {}
    for line_number, line in enumerate(lines, 1):
        columns = line.split("|")
        if len(columns) < 8:
            continue
        point_id = columns[1].strip()
        if not POINT_ID.fullmatch(point_id):
            continue
        if point_id in points:
            errors.append(f"Resume Point 重复：{point_id}")
            continue
        points[point_id] = {
            "id": point_id,
            "title": columns[2].strip(),
            "risk": columns[3].strip(),
            "bullet": columns[4].strip(),
            "questions": columns[5].strip().split(),
            "evidence_indexes": columns[6].strip().split(),
            "scope_boundary": columns[7].strip(),
            "line": line_number,
            "path": relative,
        }
    if not points:
        errors.append("resume_points 未解析到任何编号行")
    return points, errors


def archive_members(adapter: dict[str, Any]) -> tuple[set[str], list[str]]:
    root = adapter_root(adapter)
    source = adapter.get("source", {})
    archive = source.get("archive") if isinstance(source, dict) else None
    if root is None or not isinstance(archive, str):
        return set(), ["适配器缺少源码归档路径"]
    archive_path = root / archive
    try:
        with zipfile.ZipFile(archive_path) as bundle:
            return set(bundle.namelist()), []
    except (OSError, zipfile.BadZipFile) as exc:
        return set(), [f"无法读取源码归档：{exc}"]


def evidence_member(reference: str, adapter: dict[str, Any]) -> str:
    """Convert `project/path::symbol` to the exact archive member path."""
    relative = reference.split("::", 1)[0].strip().lstrip("/")
    source = adapter.get("source", {})
    root_directory = source.get("root_directory", "") if isinstance(source, dict) else ""
    return f"{root_directory}{relative}"


def normalize(value: str) -> str:
    return re.sub(r"\s+", "", value).casefold()
