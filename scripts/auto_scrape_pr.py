#!/usr/bin/env python3
"""
低频后台续传 + 自动 CI 提交。

策略：
1. 极低速抓取（串行 + 随机延迟），降低触发小红书风控概率
2. 遇到 405 限流时指数退避休眠（最长 15 分钟），等 IP 解封
3. 每积累 NEW_DATA_THRESHOLD 条新增数据，自动走完整 CI 流程：
   建分支 -> 提交 -> PR -> 等 CI 通过 -> 合并 -> 回到 main
4. 支持断点续传，全部抓完后退出
"""
import json
import os
import random
import re
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "products.json"
SOLD = ROOT / "data" / "sold.json"
TMP_IN = ROOT / "data" / ".scrape_in.json"
TMP_OUT = ROOT / "data" / ".scrape_out.json"
REPO = "hiiiwatermelon/goodlist"

BATCH = 30                      # 每批条数（小批量降低风控）
REQUEST_DELAY = (1.5, 3.5)      # 短链解析间隔（秒，随机）
NEW_DATA_THRESHOLD = 100        # 积累多少新增数据后走一次 CI
MAX_BACKOFF = 900               # 限流最大退避（秒，15分钟）
CI_WAIT_MAX = 40                # CI 等待次数（每次 30 秒）

UA_MOBILE = "Mozilla/5.0 (iPhone; CPU iPhone OS 16_0 like Mac OS X) AppleWebKit/605.1.15 Mobile/15E148 Safari/604.1"

# GitHub 操作走直连，避免代理隧道故障
for k in ("HTTPS_PROXY", "HTTP_PROXY", "ALL_PROXY", "https_proxy", "http_proxy", "all_proxy"):
    os.environ[k] = ""


def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def resolve_short(url):
    try:
        r = subprocess.run(
            ["curl", "-sL", "--max-time", "15", "-w", "\n@@URL@@%{url_effective}",
             "-A", UA_MOBILE, url],
            capture_output=True, text=True, timeout=20,
        )
        m = re.search(r"@@URL@@(.+)", r.stdout)
        real = m.group(1).strip() if m else None
        if real and "goods-detail" in real:
            return real
    except Exception:
        pass
    return None


def build_js():
    return """
const fs = await import("node:fs/promises");
const records = JSON.parse(await fs.readFile("__IN__", "utf8"));
const task = await taskSpace("scrape sold batch");
const pages = [task.page("p1")];
for (let i = 1; i < 2; i++) pages.push(await task.newPage());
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
      results.push({ no: r.no, sold: null, title: "" });
    }
    await page.waitForTimeout(500);
  }
}
await Promise.all(pages.map(p => worker(p)));
await fs.writeFile("__OUT__", JSON.stringify(results));
for (const p of pages) await p.close();
await task.finish({ keep: [] });
""".replace("__IN__", str(TMP_IN)).replace("__OUT__", str(TMP_OUT))


def scrape_sold(records):
    """用浏览器渲染读取销量（2 并发）"""
    if not records:
        return []
    TMP_IN.write_text(json.dumps(records, ensure_ascii=False), encoding="utf-8")
    if TMP_OUT.exists():
        TMP_OUT.unlink()
    try:
        subprocess.run(["ego-browser", "nodejs"], input=build_js(), text=True,
                       capture_output=True, timeout=600)
    except subprocess.TimeoutExpired:
        log("   浏览器抓取超时")
    if TMP_OUT.exists():
        out = json.loads(TMP_OUT.read_text(encoding="utf-8"))
        TMP_OUT.unlink()
        return out
    return []


def run_git(args, check=True):
    r = subprocess.run(["git"] + args, cwd=ROOT, capture_output=True, text=True)
    if check and r.returncode != 0:
        log(f"   git {' '.join(args[:2])} 失败: {r.stderr[-300:]}")
    return r


def run_gh(args, check=True):
    r = subprocess.run(["gh"] + args, cwd=ROOT, capture_output=True, text=True)
    if check and r.returncode != 0:
        log(f"   gh {' '.join(args[:2])} 失败: {r.stderr[-300:]}")
    return r


def commit_via_ci(count_total, count_valid):
    """走完整 CI 流程：分支 -> 提交 -> PR -> 等 CI -> 合并"""
    branch = f"data/sold-snapshot-{time.strftime('%Y%m%d-%H%M')}"
    log(f"🔀 启动 CI 流程 ({count_total} 条 / {count_valid} 条有效)")

    # 确保 main 最新（抓取脚本只写 sold.json，此操作不影响抓取）
    run_git(["checkout", "main"])
    run_git(["pull", "origin", "main", "--ff-only"])

    run_git(["checkout", "-b", branch])
    run_git(["add", "data/sold.json"])
    diff = run_git(["diff", "--cached", "--quiet"], check=False)
    if diff.returncode == 0:
        log("   sold.json 无变化，跳过")
        run_git(["checkout", "main"])
        return
    run_git(["commit", "-m", f"data: 销量快照 {count_total} 条（{count_valid} 条有效）"])
    r = run_git(["push", "-u", "origin", branch])
    if r.returncode != 0:
        log("   推送失败，回到 main")
        run_git(["checkout", "main"])
        return

    pr = run_gh(["pr", "create", "--repo", REPO, "--base", "main", "--head", branch,
                 "--title", f"data: 更新商品销量快照（{count_total} 条）",
                 "--body", f"## 说明\n\n低频后台抓取的阶段性销量快照，通过完整 CI 流程提交。\n\n- 数据量：{count_total} 条，{count_valid} 条有效销量\n- 来源：小红书商品详情页「已售」快照\n- 脚本：`scripts/auto_scrape_pr.py`\n- 本 PR 由自动流程创建，CI 校验通过后自动合并\n\n相关 Issue: #1"])
    if pr.returncode != 0:
        log("   PR 创建失败，回到 main")
        run_git(["checkout", "main"])
        return
    pr_url = pr.stdout.strip()
    log(f"   PR: {pr_url}")

    # 等 CI
    for i in range(CI_WAIT_MAX):
        checks = run_gh(["pr", "checks", pr_url, "--repo", REPO], check=False).stdout
        states = " ".join(re.findall(r"^\s*([✓✗⚠-]|pending|pass|fail)", checks, re.M))
        if "fail" in checks.lower() or "✗" in checks:
            log("   ❌ CI 失败，暂不合并")
            run_git(["checkout", "main"])
            return
        if "all checks were successful" in checks.lower() or ("✓" in checks and "pending" not in checks.lower()):
            log("   ✅ CI 通过")
            break
        time.sleep(30)
    else:
        log("   ⚠️ CI 等待超时，暂不合并")
        run_git(["checkout", "main"])
        return

    # 合并
    merge = run_gh(["pr", "merge", pr_url, "--repo", REPO, "--squash", "--delete-branch"])
    if merge.returncode == 0:
        log("   🎉 PR 已合并")
    run_git(["checkout", "main"])
    run_git(["pull", "origin", "main", "--ff-only"])


def main():
    products = json.loads(DATA.read_text(encoding="utf-8"))
    sold = json.loads(SOLD.read_text(encoding="utf-8")) if SOLD.exists() else {}
    log(f"启动低频续传：已有 {len(sold)} 条，目标 {len(products)} 条")

    new_since_ci = 0
    backoff = 60  # 初始退避 60 秒

    while True:
        todo = [p for p in products if str(p["no"]) not in sold]
        if not todo:
            log("🎉 全部抓取完成")
            count_valid = sum(1 for x in sold.values() if isinstance(x.get("sold"), int) and x["sold"] > 0)
            commit_via_ci(len(sold), count_valid)
            marker = Path("/tmp/scrape-done.marker")
            marker.write_text(str(len(sold)), encoding="utf-8")
            break

        batch = todo[:BATCH]
        log(f"=== 待抓 {len(todo)} 条，本批 {batch[0]['no']}-{batch[-1]['no']} ===")

        # 串行解析短链（低频）
        real_urls = []
        for p in batch:
            real = resolve_short(p["url"])
            real_urls.append(real)
            time.sleep(random.uniform(*REQUEST_DELAY))

        ok = sum(1 for u in real_urls if u)
        log(f"短链解析: {ok}/{len(batch)}")

        if ok == 0:
            log(f"⚠️ 疑似限流（全部失败），休眠 {backoff}s 后重试")
            time.sleep(backoff)
            backoff = min(backoff * 2, MAX_BACKOFF)
            continue

        # 解析成功，重置退避
        backoff = 60

        records = [{"no": p["no"], "real_url": u} for p, u in zip(batch, real_urls) if u]
        results = scrape_sold(records)
        before = len(sold)
        for item in results:
            title = item.get("title", "")
            if isinstance(title, str):
                title = title.encode("utf-8", "ignore").decode("utf-8")
            sold[str(item["no"])] = {"sold": item.get("sold"), "title": title}

        # 保存（带容错）
        try:
            SOLD.write_text(json.dumps(sold, ensure_ascii=False, indent=2), encoding="utf-8")
        except UnicodeEncodeError:
            SOLD.write_text(json.dumps(sold, ensure_ascii=True, indent=2), encoding="utf-8")

        added = len(sold) - before
        new_since_ci += added
        count_valid = sum(1 for x in sold.values() if isinstance(x.get("sold"), int) and x["sold"] > 0)
        log(f"本批新增 {added} 条，累计 {len(sold)} 条（有效 {count_valid}），距上次 CI +{new_since_ci}")

        if new_since_ci >= NEW_DATA_THRESHOLD:
            commit_via_ci(len(sold), count_valid)
            new_since_ci = 0

        time.sleep(random.uniform(3, 6))


if __name__ == "__main__":
    main()
