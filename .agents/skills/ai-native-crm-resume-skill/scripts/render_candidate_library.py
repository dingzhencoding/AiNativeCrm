#!/usr/bin/env python3
"""Render the readable point bank from its authoritative JSON; standard library only."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LABELS = {"data": "数据层", "harness": "Harness 层", "evo": "Evo 层", "product": "产品交互", "delivery": "部署与交付"}
ROLES = {"agent": "纯 Agent", "fullstack": "AI 全栈"}

def render(root=ROOT):
    root = Path(root)
    bank = json.loads((root / "assets/candidate-bank.json").read_text(encoding="utf-8"))
    ledger = json.loads((root / "assets/evidence-ledger.json").read_text(encoding="utf-8"))
    evidence = {e["id"]: e for e in ledger["evidence"]}
    candidates = bank["candidates"]
    lines = ["# CRM 简历要点库", "", f"当前 {len(candidates)} 个稳定候选，分别面向纯 Agent 与 AI 全栈。JSON 是权威数据，本页由 scripts/render_candidate_library.py 生成。", "",
             "每项包含场景问题、设计取舍、机制、可核验结果、项目级 STAR 示例与源码追问。要点库先于简历，正文按岗位、篇幅及确认贡献选择；库的丰富程度不决定成稿条数。", "",
             "外置开源接入保留 Pi Agent Core、Mem0、WeKnora、Langfuse 的名称与职责，CRM 的适配与状态权威单独说明。技术事实不等于个人贡献或生产验收。", "",
             "[开源服务职责](open-source-integrations.md) · [CodeWiki 挖掘方法](codewiki-enrichment.md) · [STAR 写法](star-bullet-writing.md)", ""]
    for layer, label in LABELS.items():
        subset = [c for c in candidates if c.get("agent_layer", c.get("default_agent_layer", "harness")) == layer]
        lines += [f"## {label}：{len(subset)} 个候选", ""]
        for c in subset:
            lines += [f"### {c['id']} · {c['title']}", "",
                      "适合方向：" + " / ".join(ROLES[r] for r in c["roles"]) + "；个人归因：待确认。", "",
                      "**场景与问题**：" + c["business_constraint"], "",
                      "**决策与取舍**：" + c["decision"] + "。" + c["architecture_review"]["tradeoff"], "",
                      "**实现机制**：" + c["mechanism"], "",
                      "**工程结果**：" + c["engineering_result"], ""]
            projects = c.get("open_source_projects") or c.get("resume_named_integrations", [])
            projects = ["Pi Agent Core" if name == "Pi" else name for name in projects]
            if projects:
                lines += ["**开源接入**：" + "、".join(projects), ""]
            bullet = c["project_level_bullet"]
            if not bullet.startswith("**"):
                bullet = "**" + c["title"] + "**：" + bullet
            lines += ["**项目级 STAR 示例**", "", "- " + bullet, "",
                      "**使用边界**：" + c["limitations"], "",
                      "**源码证据**：" + "；".join(f"{eid} `{evidence[eid]['path']}`" for eid in c["evidence_ids"]), ""]
            if c.get("wiki_pages"):
                lines += ["**CodeWiki 导航**：" + "、".join(c["wiki_pages"]), ""]
            if c.get("differentiation"):
                lines += ["**独立价值**：" + c["differentiation"], ""]
            if c.get("related_candidate_ids"):
                lines += ["相邻候选：" + "、".join(c["related_candidate_ids"]) + "；合并或替换时避免重复同一故事。", ""]
            lines += ["**面试追问**", ""] + ["- " + q for q in c["interview_questions"]] + [""]
    output = root / "references/crm-candidate-library.md"
    output.write_text("\n".join(lines), encoding="utf-8")
    return {"candidate_count": len(candidates), "path": str(output)}

if __name__ == "__main__":
    print(json.dumps(render(), ensure_ascii=False))
