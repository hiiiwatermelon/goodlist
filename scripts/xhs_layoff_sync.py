#!/usr/bin/env python3
"""把小红书「裁员」TOP10 抓取结果合并进 data/layoffs.json 与当日 md。"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LAYDATA = ROOT / "data" / "layoffs.json"
DATE = "2026-12-07"
SRC = Path("/tmp/xhs_detail.json")

raw = json.loads(SRC.read_text(encoding="utf-8"))


def clean_summary(desc: str, limit: int = 220) -> str:
    txt = re.sub(r"#[^\s#]+", " ", desc or "")
    txt = re.sub(r"\s+", " ", txt).strip()
    if len(txt) > limit:
        txt = txt[:limit].rstrip() + "…"
    return txt


# 无标题图文笔记，用正文首句作标题
TITLE_FALLBACK = {
    "6b14b3cf00000000140206fc": "和一个被裁员的 P8 聊天：年薪 200-300 万，如今各处奔波",
}

NO_BODY_HINT = "视频/图文笔记，正文仅含话题标签"

items = []
for r in raw:
    nid = r["id"]
    title = (r.get("title") or "").strip() or TITLE_FALLBACK.get(nid, "")
    summary = clean_summary(r.get("desc", ""))
    if not summary:
        summary = NO_BODY_HINT + ("：" + "、".join(r.get("tags", [])) if r.get("tags") else "")
    likes = (r.get("likes") or r.get("like") or "").strip()
    author = (r.get("author") or "").strip()
    url = (
        "https://www.xiaohongshu.com/explore/" + nid
        + "?xsec_token=" + r["token"] + "&xsec_source=pc_search"
    )
    items.append({
        "category": "小红书",
        "title": title,
        "summary": summary,
        "source": f"小红书 @{author} · 热度{likes}",
        "url": url,
        "date": r.get("date", "") or DATE,
        "tags": (r.get("tags") or [])[:6],
    })

data = json.loads(LAYDATA.read_text(encoding="utf-8"))
days = data["days"]
day = next((d for d in days if d["date"] == DATE), None)
if day is None:
    day = {"date": DATE, "items": []}
    days.append(day)

# 幂等：同 URL 不重复写入
existing = {i["url"].split("?")[0] for i in day["items"]}
added = 0
for it in items:
    if it["url"].split("?")[0] in existing:
        continue
    day["items"].append(it)
    added += 1

days.sort(key=lambda d: d["date"], reverse=True)
data["updated"] = max(d["date"] for d in days)
LAYDATA.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

# ---- markdown ----
md = ROOT / "data" / "layoffs" / f"{DATE}.md"
head = (
    f"# 每日裁员新闻 · {DATE}（周一）\n\n"
    "> 来源：小红书搜索结果（关键词「裁员」）。数据为抓取时点快照，热度为点赞数，以原链接为准。\n\n"
    f"## 小红书热帖 TOP10（关键词：裁员）\n\n"
    f"> 抓取时间 {DATE} 08:5x，小红书搜索相关度排序前 10 条，逐篇进详情页取正文。\n\n"
)
body = []
for idx, it in enumerate(items, 1):
    body.append(
        f"### {idx}. {it['title']}\n"
        f"- **作者**：{it['source']}\n"
        f"- **发布时间**：{it['date']}\n"
        f"- **摘要**：{it['summary']}\n"
        f"- **标签**：{'、'.join(it['tags']) if it['tags'] else '—'}\n"
        f"- **链接**：{it['url']}\n"
    )
md.write_text(head + "\n".join(body), encoding="utf-8")

total = sum(len(d["items"]) for d in days)
print(f"新增 {added} 条；{DATE} 共 {len(day['items'])} 条；全库 {total} 条")
