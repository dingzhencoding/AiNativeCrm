#!/usr/bin/env python3
"""Deterministic routing hints for Helson Resume modes."""

from __future__ import annotations

import argparse
import json
import re


MODES = (
    "contributor", "evidence-recap", "project-onboard", "project-guide",
    "resume", "render", "interview", "full-flow",
)
ORDER = {mode: index for index, mode in enumerate(MODES)}
PATTERNS = {
    "contributor": ("开源贡献", "贡献项目", "提交 pr", "pull request", "first contribution"),
    "evidence-recap": ("证据复盘", "ai 编程对话", "ai编程对话", "交付记录", "还原证据"),
    "project-onboard": ("接入新项目", "项目适配器", "project adapter", "project-onboard"),
    "project-guide": ("项目导学", "源码课程", "调用链", "阅读路径", "项目面经", "project-guide"),
    "resume": (
        "生成简历", "双项目简历", "项目简历", "简历改写", "简历提升",
        "项目经历", "resume bullet", "resume generation", "great-resume",
    ),
    "render": (
        "html 简历", "html简历", "导出 pdf", "导出pdf", "生成 pdf",
        "生成pdf", "pdf", "简历模板", "排版", "make-resume",
    ),
    "interview": (
        "模拟面试", "简历追问", "面试 qa", "面试qa", "面试 q&a", "面试q&a",
        "review me", "问穿", "复练", "压力面", "interview",
    ),
    "full-flow": ("full-flow", "完整求职闭环", "从证据到 pdf", "从证据到pdf", "全流程生成"),
}


def route_request(prompt: str) -> list[str]:
    text = prompt.strip().casefold()
    explicit = re.search(r"\bmode\s*:\s*([a-z-]+)", text)
    if explicit:
        mode = explicit.group(1)
        if mode not in MODES:
            raise ValueError(f"unknown mode: {mode}")
        return [mode]
    matched = {
        mode for mode, phrases in PATTERNS.items()
        if any(phrase.casefold() in text for phrase in phrases)
    }
    if "full-flow" in matched:
        return ["full-flow"]
    if not matched:
        return ["resume"]
    return sorted(matched, key=ORDER.__getitem__)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="给 Helson Resume 请求提供确定性模式提示。")
    parser.add_argument("prompt")
    args = parser.parse_args(argv)
    try:
        modes = route_request(args.prompt)
    except ValueError as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False))
        return 1
    print(json.dumps({"ok": True, "modes": modes}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
