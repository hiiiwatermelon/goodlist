#!/usr/bin/env python3
"""
批量抓取小红书商品「已售」销量快照。
流程：短链 -> curl 跟随重定向获取 goods-detail 真实 URL -> 浏览器渲染读取「已售 N」。
支持断点续传：结果写入 data/sold.json，每批保存一次。
"""
import json
import os
import re
import subprocess
import time
import concurrent.futures
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "products.json"
SOLD = ROOT / "data" / "sold.json"
TMP_IN = ROOT / "data" / ".scrape_in.json"
TMP_OUT = ROOT / "data" / ".scrape_out.json"
BATCH = 120
RESOLVE_WORKERS = 3
RESOLVE_RETRIES = 3

UA_MOBILE = "Mozilla/5.0 (iPhone; CPU iPhone OS 16_0 like Mac OS X) AppleWebKit/605.1.15 Mobile/15E148 Safari/604.1"


def resolve_short(url):
    """解析短链，失败时重试（退避），降低并发避免触发小红书限流。"""
    for attempt in range(RESOLVE_RETRIES):
        try:
            r = subprocess.run(
                ["curl", "-sL", "--max-time", "20", "-w", "\n@@URL@@%{url_effective}",
                 "-A", UA_MOBILE, url],
                capture_output=True, text=True, timeout=25,
            )
            m = re.search(r"@@URL@@(.+)", r.stdout)
            real = m.group(1).strip() if m else None
            if real and "goods-detail" in real:
                return real
        except Exception:
            pass
        if attempt < RESOLVE_RETRIES - 1:
            time.sleep(2 * (attempt + 1))
    return None


def build_js():
    # 注意：ego-browser 的 nodejs 脚本通过 stdin 传入，且不继承环境变量，
    # 因此输入/输出路径必须直接写进代码里。
    return """
const fs = await import("node:fs/promises");
const records = JSON.parse(await fs.readFile("__IN__", "utf8"));
const task = await taskSpace("scrape sold batch");
const pages = [task.page("p1")];
for (let i = 1; i < 4; i++) pages.push(await task.newPage());
const results = [];
let idx = 0;
async function worker(page) {
  while (idx < records.length) {
    const r = records[idx++];
    try {
      await page.goto(r.real_url, { waitUntil: "commit", timeout: 25000 });
      await page.waitForTimeout(1800);
      const txt = await page.evaluate(() => document.body.innerText.slice(0, 1000).replace(/\\s+/g, " "));
      const m = txt.match(/已售\\s*([\\d.万亿]+)/);
      let sold = null;
      if (m) {
        const raw = m[1];
        if (raw.includes("万")) sold = Math.round(parseFloat(raw) * 10000);
        else if (raw.includes("亿")) sold = Math.round(parseFloat(raw) * 100000000);
        else sold = parseInt(raw, 10) || null;
      }
      const cleanTitle = txt.slice(0, 60).replace(/[\\uD800-\\uDBFF](?![\\uDC00-\\uDFFF])|(?:[^\\uD800-\\uDBFF]|^)[\\uDC00-\\uDFFF]/g, "");
      results.push({ no: r.no, sold, title: cleanTitle });
    } catch (e) {
      results.push({ no: r.no, sold: null, err: e.message.slice(0, 80) });
    }
  }
}
await Promise.all(pages.map(p => worker(p)));
await fs.writeFile("__OUT__", JSON.stringify(results));
for (const p of pages) await p.close();
await task.finish({ keep: [] });
""".replace("__IN__", str(TMP_IN)).replace("__OUT__", str(TMP_OUT))


def scrape_batch(records):
    if not records:
        return []
    TMP_IN.write_text(json.dumps(records, ensure_ascii=False), encoding="utf-8")
    if TMP_OUT.exists():
        TMP_OUT.unlink()
    js = build_js()
    try:
        subprocess.run(["ego-browser", "nodejs"], input=js, text=True,
                       capture_output=True, timeout=1800)
    except subprocess.TimeoutExpired:
        print("  scrape timeout", flush=True)
    if TMP_OUT.exists():
        out = json.loads(TMP_OUT.read_text(encoding="utf-8"))
        TMP_OUT.unlink()
        return out
    return []


def main():
    products = json.loads(DATA.read_text(encoding="utf-8"))
    sold = {}
    if SOLD.exists():
        try:
            sold = json.loads(SOLD.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError) as e:
            print(f"⚠️ sold.json 损坏，从 git 恢复: {e}", flush=True)
            subprocess.run(["git", "checkout", "--", "data/sold.json"], cwd=ROOT)
            try:
                sold = json.loads(SOLD.read_text(encoding="utf-8"))
            except Exception:
                sold = {}
        print(f"resume: {len(sold)} records already scraped", flush=True)

    todo = [p for p in products if str(p["no"]) not in sold]
    print(f"todo: {len(todo)} records", flush=True)

    for batch_start in range(0, len(todo), BATCH):
        batch = todo[batch_start:batch_start + BATCH]
        print(f"\n=== batch {batch_start // BATCH + 1}: {batch_start}-{batch_start + len(batch)} ===", flush=True)

        t0 = time.time()
        with concurrent.futures.ThreadPoolExecutor(max_workers=RESOLVE_WORKERS) as ex:
            real_urls = list(ex.map(lambda p: resolve_short(p["url"]), batch))
        ok_resolve = sum(1 for u in real_urls if u)
        print(f"resolved {ok_resolve}/{len(batch)} in {time.time()-t0:.1f}s", flush=True)

        # 限流检测：解析成功率低于 30% 时，长等待让风控解除（最多重试 5 次）
        retry = 0
        while ok_resolve < len(batch) * 0.3 and retry < 5:
            wait = 60 * (retry + 1)
            print(f"⚠️ 疑似限流（成功率 {ok_resolve}/{len(batch)}），等待 {wait}s 后重试 (第 {retry+1}/5 次)", flush=True)
            time.sleep(wait)
            with concurrent.futures.ThreadPoolExecutor(max_workers=RESOLVE_WORKERS) as ex:
                real_urls = list(ex.map(lambda p: resolve_short(p["url"]), batch))
            ok_resolve = sum(1 for u in real_urls if u)
            print(f"  重试后 resolved {ok_resolve}/{len(batch)}", flush=True)
            retry += 1

        records = [
            {"no": p["no"], "real_url": u}
            for p, u in zip(batch, real_urls) if u
        ]

        results = scrape_batch(records)
        for item in results:
            # 清理可能的孤立代理字符，避免 UTF-8 编码失败
            title = item.get("title", "")
            if isinstance(title, str):
                title = title.encode("utf-8", "ignore").decode("utf-8")
            sold[str(item["no"])] = {
                "sold": item.get("sold"),
                "title": title,
            }

        # ensure_ascii=False 保留中文，但写入失败时降级为 ascii 转义
        try:
            SOLD.write_text(json.dumps(sold, ensure_ascii=False, indent=2), encoding="utf-8")
        except UnicodeEncodeError:
            SOLD.write_text(json.dumps(sold, ensure_ascii=True, indent=2), encoding="utf-8")
        got = sum(1 for r in results if r.get("sold"))
        print(f"batch done: {got}/{len(records)} sold captured, total {len(sold)}/{len(products)}", flush=True)
        time.sleep(8)  # 批次间冷却，降低触发风控概率

    print("\nALL DONE", flush=True)
    # 写入完成标记文件，供 auto_pr.sh 检测
    marker = Path("/tmp/scrape-done.marker")
    marker.write_text(str(len(sold)), encoding="utf-8")


if __name__ == "__main__":
    main()
