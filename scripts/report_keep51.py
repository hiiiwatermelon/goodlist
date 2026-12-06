#!/usr/bin/env python3
"""生成 51 条商品的销量排名清单（Markdown）。"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KEEP = ROOT / "data" / "keep_list.md"
SOLD = ROOT / "data" / "keep51_sold.json"
OUT = ROOT / "data" / "keep51_report.md"


def fmt(n):
    if not isinstance(n, int) or n <= 0:
        return "无数据"
    if n >= 10000:
        return f"{n/10000:.1f}万"
    return str(n)


def main():
    keep_text = KEEP.read_text(encoding="utf-8")
    sold = json.loads(SOLD.read_text(encoding="utf-8")) if SOLD.exists() else {}

    # 解析清单分类
    categories = {}
    current = None
    for line in keep_text.splitlines():
        if line.startswith("## "):
            current = line[3:].split("（")[0].strip()
            categories[current] = []
        elif line.startswith("- #") and current:
            m = re.match(r"- #(\d+) (.+)", line)
            if m:
                categories[current].append((int(m.group(1)), m.group(2)))

    out = ["# 51 条精选商品 · 销量排名", ""]
    out.append(f"> 数据来源：小红书商品页「已售」快照 · 生成时间见文件时间")
    out.append("")

    # 总榜
    all_items = []
    for cat, items in categories.items():
        for no, name in items:
            s = sold.get(str(no), {}).get("sold")
            all_items.append((no, name, s, cat))

    ranked = sorted([x for x in all_items if isinstance(x[2], int) and x[2] > 0],
                    key=lambda x: -x[2])
    none_items = [x for x in all_items if not (isinstance(x[2], int) and x[2] > 0)]

    out.append("## 🏆 总榜（按销量降序）")
    out.append("")
    out.append("| 排名 | 序号 | 商品 | 已售 | 类别 |")
    out.append("|---|---|---|---|---|")
    for i, (no, name, s, cat) in enumerate(ranked, 1):
        name_short = name[:45] + ("…" if len(name) > 45 else "")
        out.append(f"| {i} | #{no} | {name_short} | {fmt(s)} | {cat} |")
    out.append("")

    # 分类榜
    for cat, items in categories.items():
        cat_items = [(no, name, sold.get(str(no), {}).get("sold"))
                     for no, name in items]
        cat_ranked = sorted([x for x in cat_items if isinstance(x[2], int) and x[2] > 0],
                            key=lambda x: -x[2])
        out.append(f"## {cat}（{len(items)} 条）")
        out.append("")
        if cat_ranked:
            for i, (no, name, s) in enumerate(cat_ranked, 1):
                out.append(f"{i}. **#{no}** {name[:55]} — 已售 {fmt(s)}")
        else:
            out.append("_暂无销量数据_")
        out.append("")

    # 无数据
    if none_items:
        out.append(f"## 无销量数据（{len(none_items)} 条）")
        out.append("")
        for no, name, s, cat in none_items:
            out.append(f"- #{no} {name[:60]}")

    OUT.write_text("\n".join(out), encoding="utf-8")
    print(f"已生成 {OUT}")
    print(f"有销量 {len(ranked)} 条, 无数据 {len(none_items)} 条")


if __name__ == "__main__":
    main()
