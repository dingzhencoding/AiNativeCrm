#!/usr/bin/env python3
"""Render verified resume JSON into an editable ASu content shell."""

from __future__ import annotations

import argparse
import html
import json
import re
from pathlib import Path
from typing import Any


FORBIDDEN_PUBLIC = re.compile(
    r"\b(?:claim-|artifact-|route_id|L[0-4]|R\d{1,2}|H\d{1,2}|RT\d{1,2}|S\d{1,2})\b|"
    r"Artifact Status|Scenario Extension|Design-only|【待补|\[待补"
)
SOURCE_BRAND = re.compile(r"Mini\s*Claw|Miniclaw|Craft\s*Agents|CraftAgents", re.IGNORECASE)
STAR_LABEL = re.compile(
    r"(?:^|[\s；;。])(?:S|T|A|R|Situation|Task|Action|Result)\s*[:：]", re.IGNORECASE
)
BOLD_BULLET = re.compile(r"^\*\*([^*\n]+)\*\*(.*)$", re.DOTALL)
SLASH = re.compile(r"[/／]")


def esc(value: Any) -> str:
    return html.escape(str(value or ""), quote=True)


def require_text(value: Any, field: str, errors: list[str]) -> str:
    if not isinstance(value, str) or not value.strip():
        errors.append(f"{field} 必须是非空字符串")
        return ""
    if FORBIDDEN_PUBLIC.search(value):
        errors.append(f"{field} 包含内部标记或待补占位符")
    return value.strip()


def validate_data(data: Any) -> list[str]:
    errors: list[str] = []
    if not isinstance(data, dict):
        return ["根节点必须是对象"]
    profile = data.get("profile")
    if not isinstance(profile, dict):
        errors.append("profile 必须是对象")
    else:
        require_text(profile.get("name"), "profile.name", errors)
        require_text(profile.get("target_role"), "profile.target_role", errors)
        contacts = profile.get("contacts", [])
        if not isinstance(contacts, list) or not all(isinstance(x, str) and x.strip() for x in contacts):
            errors.append("profile.contacts 必须是字符串数组")
    for field in ("education", "experience", "projects", "skills"):
        value = data.get(field, [])
        if not isinstance(value, list):
            errors.append(f"{field} 必须是数组")
    for collection in ("experience", "projects"):
        collection_value = data.get(collection, [])
        if not isinstance(collection_value, list):
            continue
        for index, item in enumerate(collection_value):
            path = f"{collection}[{index}]"
            if not isinstance(item, dict):
                errors.append(f"{path} 必须是对象")
                continue
            require_text(item.get("name"), f"{path}.name", errors)
            bullets = item.get("bullets")
            if not isinstance(bullets, list) or not bullets:
                errors.append(f"{path}.bullets 必须是非空数组")
            else:
                for bullet_index, bullet in enumerate(bullets):
                    require_text(bullet, f"{path}.bullets[{bullet_index}]", errors)
            if collection == "projects":
                name = item.get("name")
                if isinstance(name, str):
                    if SOURCE_BRAND.search(name):
                        errors.append(f"{path}.name 不得直接使用源码项目品牌")
                    if SLASH.search(name):
                        errors.append(f"{path}.name 禁止使用斜杠")
                if isinstance(bullets, list) and not 4 <= len(bullets) <= 6:
                    errors.append(f"{path}.bullets 必须包含 4–6 条已选择候选")
                for bullet_index, bullet in enumerate(bullets or []):
                    if not isinstance(bullet, str):
                        continue
                    match = BOLD_BULLET.fullmatch(bullet.strip())
                    if not match:
                        errors.append(f"{path}.bullets[{bullet_index}] 必须以 **主卖点摘要** 开头")
                        continue
                    if SLASH.search(match.group(1)):
                        errors.append(f"{path}.bullets[{bullet_index}] 的主卖点摘要禁止使用斜杠")
                    if STAR_LABEL.search(bullet):
                        errors.append(f"{path}.bullets[{bullet_index}] 不得显示 STAR 标签")
    serialized = json.dumps(data, ensure_ascii=False)
    if FORBIDDEN_PUBLIC.search(serialized):
        errors.append("简历数据包含内部标记或待补占位符")
    if SOURCE_BRAND.search(serialized):
        errors.append("简历数据不得包含源码项目品牌")
    return sorted(set(errors))


def render_bullet(item: str, *, project: bool = False) -> str:
    if project:
        match = BOLD_BULLET.fullmatch(item.strip())
        if match:
            return f"<strong>{esc(match.group(1))}</strong>{esc(match.group(2))}"
    return esc(item)


def list_items(items: list[str], *, project: bool = False) -> str:
    return "<ul>" + "".join(
        f"<li>{render_bullet(item, project=project)}</li>" for item in items
    ) + "</ul>"


def render_entries(title: str, entries: list[dict[str, Any]], *, project: bool = False) -> str:
    if not entries:
        return ""
    parts = [f'<section class="section"><h2 class="section-title">{esc(title)}</h2>']
    for entry in entries:
        name = esc(entry.get("name"))
        role = esc(entry.get("role"))
        dates = esc(entry.get("dates"))
        subtitle = esc(entry.get("subtitle"))
        url = entry.get("url")
        label = name if not url else f'<a href="{esc(url)}">{name}</a>'
        parts.append(
            '<div class="company">'
            f'<div class="company-name">{label}{(" · " + role) if role else ""}</div>'
            f'<div class="company-meta">{dates}</div></div>'
        )
        if subtitle:
            parts.append(f'<div class="project-title">{subtitle}</div>')
        parts.append(list_items(entry.get("bullets", []), project=project))
    parts.append("</section>")
    return "".join(parts)


def render_shell(data: dict[str, Any]) -> str:
    profile = data["profile"]
    contacts = '<span class="separator">|</span>'.join(
        f"<span>{esc(item)}</span>" for item in profile.get("contacts", [])
    )
    education = []
    for item in data.get("education", []):
        education.append({
            "name": item.get("school", ""),
            "role": item.get("degree_major", ""),
            "dates": item.get("dates", ""),
            "bullets": item.get("bullets", []),
        })
    skills = data.get("skills", [])
    skill_section = ""
    if skills:
        skill_section = (
            '<section class="section"><h2 class="section-title">技能与其他</h2>'
            + list_items(skills) + "</section>"
        )
    return f'''<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <base href="../">
  <title>{esc(profile["name"])} | {esc(profile["target_role"])}</title>
  <link rel="stylesheet" href="frame/asu/base.css">
</head>
<body data-page-mode="paged">
  <!-- @ASU_TOOLBAR -->
  <main class="sheet" contenteditable="true">
    <header class="header-grid">
      <div>
        <h1>{esc(profile["name"])}</h1>
        <div class="meta-row"><strong>{esc(profile["target_role"])}</strong></div>
        <div class="meta-row">{contacts}</div>
      </div>
      <div class="profile-photo-slot" contenteditable="false" role="button" tabindex="0" aria-label="选择或替换证件照">
        <span class="photo-placeholder">证件照<br>预留位置</span>
      </div>
    </header>
    {render_entries("教育经历", education)}
    {render_entries("实习 / 工作经历", data.get("experience", []))}
    {render_entries("项目经历", data.get("projects", []), project=True)}
    {skill_section}
  </main>
  <!-- @ASU_EDITOR -->
</body>
</html>
'''


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="把已确认简历 JSON 渲染为 ASu 内容壳。")
    parser.add_argument("data", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args(argv)
    try:
        data = json.loads(args.data.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        print(f"resume data read failed: {exc}")
        return 1
    errors = validate_data(data)
    if errors:
        for error in errors:
            print(f"FAIL {error}")
        return 1
    if args.output.resolve() == args.data.resolve():
        print("FAIL 输出不能覆盖输入数据")
        return 1
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(render_shell(data), encoding="utf-8")
    print(f"rendered resume shell: {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
