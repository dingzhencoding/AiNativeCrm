#!/usr/bin/env python3
"""CLI validator for one adapter or every discovered adapter."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from project_registry import PROJECTS_DIR, discover_adapters, validate_adapter


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="校验 Helson Resume 项目适配器。")
    parser.add_argument("adapter", nargs="?", type=Path)
    parser.add_argument("--all", action="store_true", help="扫描 projects/*/project.json")
    parser.add_argument("--skip-hash", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    if args.all and args.adapter:
        parser.error("adapter 与 --all 不能同时使用")
    if not args.all and args.adapter is None:
        parser.error("请指定适配器目录或 --all")

    if args.all:
        adapters, errors, warnings = discover_adapters(PROJECTS_DIR, verify_hash=not args.skip_hash)
        count = len(adapters)
    else:
        document, errors, warnings = validate_adapter(
            args.adapter.resolve(), verify_hash=not args.skip_hash
        )
        count = int(document is not None and not errors)

    payload = {"ok": not errors, "adapter_count": count, "errors": errors, "warnings": warnings}
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(f"project adapter validation: {'passed' if not errors else 'failed'} ({count} adapter(s))")
        for warning in warnings:
            print(f"  WARN  {warning}")
        for error in errors:
            print(f"  FAIL  {error}")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
