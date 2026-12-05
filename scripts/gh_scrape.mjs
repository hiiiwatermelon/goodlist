/**
 * GitHub Actions 专用的低频匿名销量抓取脚本。
 *
 * 安全声明：
 * - 使用 Playwright 全新 browser context（launchPersistentContext 不使用）
 * - 不读取、不写入、不依赖任何 cookie / localStorage / 用户 profile
 * - 仅访问公开商品详情页，不登录、不提交任何表单
 *
 * 流程：短链 -> curl 跟随重定向得到 goods-detail 真实 URL -> Playwright 匿名渲染读「已售」。
 * 低频：串行处理 + 每条之间固定间隔，避免触发风控。
 */
import fs from "node:fs/promises";
import { execFile } from "node:child_process";
import { promisify } from "node:util";
import { chromium } from "playwright";

const execFileAsync = promisify(execFile);

const PRODUCTS = "data/products.json";
const SOLD = "data/sold.json";
const UA_MOBILE = "Mozilla/5.0 (iPhone; CPU iPhone OS 16_0 like Mac OS X) AppleWebKit/605.1.15 Mobile/15E148 Safari/604.1";

// 环境变量（可由 Actions secrets 注入代理）
const PROXY_URL = process.env.XHS_PROXY || "";        // 如 http://user:pass@host:port，留空则直连
const BATCH_SIZE = parseInt(process.env.BATCH_SIZE || "60", 10);
const DELAY_MS = parseInt(process.env.DELAY_MS || "2500", 10);   // 每条之间延迟
const NAV_TIMEOUT = parseInt(process.env.NAV_TIMEOUT || "30000", 10);

function sleep(ms) {
  return new Promise((r) => setTimeout(r, ms));
}

function cleanText(s) {
  // 清理孤立代理字符，避免 JSON 写入失败
  return String(s)
    .replace(/[\uD800-\uDBFF](?![\uDC00-\uDFFF])/g, "")
    .replace(/(^|[^\uD800-\uDBFF])[\uDC00-\uDFFF]/g, "$1");
}

function parseSold(text) {
  const m = text.match(/已售\s*([\d.万亿]+)/);
  if (!m) return null;
  const raw = m[1];
  if (raw.includes("万")) return Math.round(parseFloat(raw) * 10000);
  if (raw.includes("亿")) return Math.round(parseFloat(raw) * 100000000);
  return parseInt(raw, 10) || null;
}

/** 用 curl 解析短链（匿名，无 cookie），返回 goods-detail 真实 URL */
async function resolveShort(url) {
  const args = [
    "-sL", "--max-time", "20",
    "-w", "\n@@URL@@%{url_effective}",
    "-A", UA_MOBILE,
  ];
  // 若配置了代理，让 curl 走代理
  if (PROXY_URL) args.unshift("-x", PROXY_URL);
  args.push(url);
  try {
    const { stdout } = await execFileAsync("curl", args, { timeout: 25000, maxBuffer: 2 * 1024 * 1024 });
    const m = stdout.match(/@@URL@@(.+)/);
    const real = m ? m[1].trim() : null;
    if (real && real.includes("goods-detail")) return real;
  } catch (e) {
    // ignore
  }
  return null;
}

async function main() {
  const products = JSON.parse(await fs.readFile(PRODUCTS, "utf8"));
  let sold = {};
  try {
    sold = JSON.parse(await fs.readFile(SOLD, "utf8"));
  } catch (e) {
    sold = {};
  }

  // 第一批只抓「职场」标签，其他标签暂缓
  const TARGET_TAG = process.env.TARGET_TAG || "职场";
  const candidates = products.filter((p) => p.tag === TARGET_TAG);
  const todo = candidates.filter((p) => !(String(p.no) in sold));
  console.log(`[INFO] 商品总数 ${products.length}, 目标标签「${TARGET_TAG}」${candidates.length} 条, 已有销量 ${Object.keys(sold).length}, 待抓 ${todo.length}`);
  console.log(`[INFO] 代理: ${PROXY_URL ? "已配置" : "直连(境外 IP)"}, 批次 ${BATCH_SIZE}, 间隔 ${DELAY_MS}ms`);

  if (todo.length === 0) {
    console.log("[INFO] 无待抓数据，退出");
    return;
  }

  const batch = todo.slice(0, BATCH_SIZE);
  console.log(`[INFO] 本批处理 ${batch.length} 条: #${batch[0].no} - #${batch[batch.length - 1].no}`);

  // 启动浏览器：全新 context，不加载任何 profile / 登录态
  const launchOpts = { headless: true };
  if (PROXY_URL) {
    // Playwright 代理格式需要单独解析 host/port/user/pass
    try {
      const u = new URL(PROXY_URL);
      launchOpts.proxy = {
        server: `${u.protocol}//${u.hostname}:${u.port}`,
        ...(u.username ? { username: decodeURIComponent(u.username) } : {}),
        ...(u.password ? { password: decodeURIComponent(u.password) } : {}),
      };
    } catch (e) {
      console.warn("[WARN] 代理 URL 解析失败，改用直连:", e.message);
    }
  }
  const browser = await chromium.launch(launchOpts);
  const context = await browser.newContext({
    userAgent: UA_MOBILE,
    viewport: { width: 390, height: 844 },
    locale: "zh-CN",
    // 关键：不携带任何 storageState，全新匿名上下文
  });

  const page = await context.newPage();
  let okCount = 0;
  let failCount = 0;
  let consecutiveFail = 0;

  for (const item of batch) {
    try {
      // 1) 解析短链
      const realUrl = await resolveShort(item.url);
      if (!realUrl) {
        console.log(`[WARN] #${item.no} 短链解析失败`);
        sold[String(item.no)] = { sold: null, title: "" };
        failCount++;
        consecutiveFail++;
        await sleep(DELAY_MS);
        continue;
      }

      // 2) 匿名渲染商品页
      await page.goto(realUrl, { waitUntil: "domcontentloaded", timeout: NAV_TIMEOUT });
      await page.waitForTimeout(1500);
      const bodyText = await page.evaluate(() => document.body.innerText.slice(0, 1200));
      const soldNum = parseSold(bodyText);
      const title = cleanText(bodyText.replace(/\s+/g, " ").slice(0, 60));

      sold[String(item.no)] = { sold: soldNum, title };
      console.log(`[OK] #${item.no} 已售=${soldNum ?? "无"} ${title.slice(0, 30)}`);
      okCount++;
      consecutiveFail = 0;

      // 3) 每 20 条保存一次（断点保护）
      if ((okCount + failCount) % 20 === 0) {
        await fs.writeFile(SOLD, JSON.stringify(sold, null, 2), "utf8");
        console.log(`[SAVE] 已保存 ${Object.keys(sold).length} 条`);
      }
    } catch (e) {
      console.log(`[ERR] #${item.no} ${e.message.slice(0, 80)}`);
      sold[String(item.no)] = { sold: null, title: "" };
      failCount++;
      consecutiveFail++;
    }

    // 连续失败过多，可能触发风控，提前中止本批
    if (consecutiveFail >= 10) {
      console.log("[WARN] 连续 10 条失败，疑似风控，提前中止本批");
      break;
    }

    await sleep(DELAY_MS + Math.floor(Math.random() * 1000));
  }

  await browser.close();
  await fs.writeFile(SOLD, JSON.stringify(sold, null, 2), "utf8");

  const valid = Object.values(sold).filter((x) => typeof x.sold === "number" && x.sold > 0).length;
  console.log(`[DONE] 本批成功 ${okCount} 失败 ${failCount}; 累计 ${Object.keys(sold).length} 条 (有效 ${valid})`);
}

main().catch((e) => {
  console.error("[FATAL]", e);
  process.exit(1);
});
