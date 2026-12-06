#!/usr/bin/env python3
"""抓取指定 51 条商品的销量，低频匿名，结果存 data/keep51_sold.json（断点续传）。"""
import json
import re
import subprocess
import time
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = Path("/tmp/keep51.json")
OUT = ROOT / "data" / "keep51_sold.json"
TMP_IN = ROOT / "data" / ".keep51_in.json"
TMP_OUT = ROOT / "data" / ".keep51_out.json"
UA = "Mozilla/5.0 (iPhone; CPU iPhone OS 16_0 like Mac OS X) AppleWebKit/605.1.15 Mobile/15E148 Safari/604.1"


def resolve(url):
    for attempt in range(3):
        try:
            r = subprocess.run(
                ["curl", "-sL", "--max-time", "18", "-w", "\n@@URL@@%{url_effective}", "-A", UA, url],
                capture_output=True, text=True, timeout=22,
            )
            m = re.search(r"@@URL@@(.+)", r.stdout)
            real = m.group(1).strip() if m else None
            if real and "goods-detail" in real:
                return real
        except Exception:
            pass
        time.sleep(2 * (attempt + 1))
    return None


JS = r"""
const fs = await import("node:fs/promises");
const records = JSON.parse(await fs.readFile("__IN__", "utf8"));
const task = await taskSpace("scrape keep51 sold");
const page = task.page("p1");
const results = [];
for (const r of records) {
  try {
    await page.goto(r.real_url, { waitUntil: "commit", timeout: 30000 });
    await page.waitForTimeout(1600);
    const txt = await page.evaluate(() => document.body.innerText.slice(0, 1000).replace(/\s+/g, " "));
    const m = txt.match(/已售\s*([\d.万亿]+)/);
    let sold = null;
    if (m) {
      const raw = m[1];
      if (raw.includes("万")) sold = Math.round(parseFloat(raw) * 10000);
      else if (raw.includes("亿")) sold = Math.round(parseFloat(raw) * 100000000);
      else sold = parseInt(raw, 10) || null;
    }
    const clean = txt.slice(0, 60).replace(/[\uD800-\uDBFF](?![\uDC00-\uDFFF])/g, "").replace(/(^|[^\uD800-\uDBFF])[\uDC00-\uDFFF]/g, "$1");
    results.push({ no: r.no, sold, title: clean });
  } catch (e) {
    results.push({ no: r.no, sold: null, title: "" });
  }
  await page.waitForTimeout(600);
}
await fs.writeFile("__OUT__", JSON.stringify(results));
await page.close();
await task.finish({ keep: [] });
"""


def scrape(records):
    if not records:
        return []
    TMP_IN.write_text(json.dumps(records, ensure_ascii=False), encoding="utf-8")
    if TMP_OUT.exists():
        TMP_OUT.unlink()
    js = JS.replace("__IN__", str(TMP_IN)).replace("__OUT__", str(TMP_OUT))
    subprocess.run(["ego-browser", "nodejs"], input=js, text=True, capture_output=True, timeout=900)
    if TMP_OUT.exists():
        out = json.loads(TMP_OUT.read_text(encoding="utf-8"))
        TMP_OUT.unlink()
        return out
    return []


def main():
    items = json.loads(SRC.read_text(encoding="utf-8"))
    done = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
    todo = [x for x in items if str(x["no"]) not in done]
    print(f"共 {len(items)} 条, 已有 {len(done)}, 待抓 {len(todo)}", flush=True)

    BATCH = 12
    for i in range(0, len(todo), BATCH):
        batch = todo[i:i + BATCH]
        print(f"\n=== 批次 {i//BATCH+1}: {[x['no'] for x in batch]} ===", flush=True)
        records = []
        for x in batch:
            real = resolve(x["url"])
            print(f"  #{x['no']} 解析: {'OK' if real else 'FAIL'}", flush=True)
            if real:
                records.append({"no": x["no"], "real_url": real})
            time.sleep(random.uniform(1.5, 3.0))
        if not records:
            print("  本批全部解析失败，休眠 60s", flush=True)
            time.sleep(60)
            continue
        results = scrape(records)
        for r in results:
            title = r.get("title", "")
            if isinstance(title, str):
                title = title.encode("utf-8", "ignore").decode("utf-8")
            done[str(r["no"])] = {"sold": r.get("sold"), "title": title}
        OUT.write_text(json.dumps(done, ensure_ascii=False, indent=2), encoding="utf-8")
        got = sum(1 for r in results if r.get("sold"))
        print(f"  本批完成: {got}/{len(records)} 有销量, 累计 {len(done)}/{len(items)}", flush=True)
        time.sleep(5)

    valid = sum(1 for v in done.values() if isinstance(v.get("sold"), int) and v["sold"] > 0)
    print(f"\n全部完成: {len(done)} 条, 有效销量 {valid}", flush=True)


if __name__ == "__main__":
    main()
