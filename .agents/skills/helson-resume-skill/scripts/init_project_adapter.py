#!/usr/bin/env python3
"""Create a minimal, discoverable project adapter without changing core files."""

from __future__ import annotations

import argparse
import json
from datetime import date
from pathlib import Path

from project_registry import PROJECTS_DIR, PROJECT_ID_RE


PROFILE = """# {display_name} Project Profile

Describe the project's users, Agent architecture, strongest artifacts, and evidence routing.
"""

BOUNDARIES = """# {display_name} Technical Boundaries

- Record what the source proves.
- Record similar capabilities that must not be claimed without additional evidence.
"""

REFERENCE = """# {title}

This adapter reference is intentionally empty until verified project evidence is added.
"""


def initialize(projects_dir: Path, project_id: str, display_name: str) -> Path:
    if not PROJECT_ID_RE.fullmatch(project_id):
        raise ValueError("project-id 必须使用小写字母、数字和连字符")
    target = projects_dir / project_id
    if target.exists():
        raise FileExistsError(f"适配器已存在: {target}")
    (target / "references").mkdir(parents=True)
    (target / "assets").mkdir()
    manifest = {
        "schema_version": 1,
        "project_id": project_id,
        "display_name": display_name,
        "aliases": [display_name],
        "source": {
            "archive": None,
            "root_directory": None,
            "sha256": None,
            "snapshot_date": date.today().isoformat(),
            "source_commit": None,
        },
        "entrypoints": [],
        "references": {
            "profile": "project-profile.md",
            "technical_boundaries": "technical-boundaries.md",
            "resume_points": "references/resume-points.md",
            "interview_qa": "references/interview-qa.md",
            "code_index": "references/codewiki-index.md",
        },
        "support_point_namespaces": {"R": 1},
        "agent_layers": [
            "External Knowledge", "Harness", "Runtime", "Memory", "Eval", "Workflow"
        ],
        "scenario_overrides": {},
        "validators": [],
    }
    (target / "project.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (target / "project-profile.md").write_text(
        PROFILE.format(display_name=display_name), encoding="utf-8"
    )
    (target / "technical-boundaries.md").write_text(
        BOUNDARIES.format(display_name=display_name), encoding="utf-8"
    )
    for filename, title in (
        ("resume-points.md", "Resume Points"),
        ("interview-qa.md", "Interview Q&A"),
        ("codewiki-index.md", "Source Index"),
    ):
        (target / "references" / filename).write_text(
            REFERENCE.format(title=title), encoding="utf-8"
        )
    return target


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="初始化 Helson Resume 项目适配器。")
    parser.add_argument("project_id")
    parser.add_argument("--display-name", required=True)
    parser.add_argument("--projects-dir", type=Path, default=PROJECTS_DIR)
    args = parser.parse_args(argv)
    try:
        target = initialize(args.projects_dir.resolve(), args.project_id, args.display_name.strip())
    except (ValueError, FileExistsError, OSError) as exc:
        print(f"project adapter init failed: {exc}")
        return 1
    print(f"created project adapter: {target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
