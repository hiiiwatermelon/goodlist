# 选品库 · 精选商品导航

基于飞书多维表格「选品库导出商品链接」生成的静态浏览网站，收录 **4,176** 件面向大学生与职场的精选商品链接（已从原始 6,554 件中剔除 K12/高中教培及教资招教类内容）。

## 功能

- 🔍 关键词实时搜索（支持高亮匹配）
- 🏷️ 内容分类：学习 / 职场 / 其他，支持按标签筛选
- 🏆 销量排行榜：按标签分组，展示各分类销量 Top 10
- 📊 按销量排序（升序/降序）
- 🔗 按来源筛选（短链接 / 小红书直达）
- 📄 分页浏览（每页 24 条）
- 🔗 一键打开原链接、一键复制商品链接
- 📱 响应式布局，适配手机与桌面

## 本地运行

由于数据通过 `fetch` 加载，需要通过 HTTP 服务访问（不能直接双击打开 `index.html`）：

```bash
python3 -m http.server 8765
# 浏览器打开 http://localhost:8765
```

## 部署

项目为纯静态站点，可直接开启 GitHub Pages：
仓库 Settings → Pages → Source 选择 `main` 分支 / root 目录。

## 数据说明

- 商品数据：`data/products.json`
  - 来源：飞书 BaseVibe 分享页「选品库导出商品链接」
  - 字段：`no`（序号）、`name`（商品名称）、`url`（商品链接）、`id`（记录 ID）、`tag`（分类标签）
  - 标签分布：学习 2,182 件 / 职场 1,036 件 / 其他 958 件
  - 已过滤：K12/高中教培、教资/招教类共 2,378 件（保留非教培商品如壁纸、手账等）
  - 链接域名：`xhslink.com`、`www.xiaohongshu.com`
- 销量数据：`data/sold.json`
  - 来源：小红书公开商品详情页首屏「已售」快照
  - 字段：`no` → `{ sold: 销量数值, title: 页面标题 }`

## 自动抓取（GitHub Actions）

`.github/workflows/scrape-sold.yml` 每 6 小时自动执行一次，也可在 Actions 页面手动触发：

- **完全匿名**：Playwright 全新 browser context，不加载任何 cookie / localStorage / 用户 profile，不登录小红书账号
- **低频防风控**：串行处理，每条间隔 3 秒，每批 60 条，连续失败 10 次自动中止
- **第一批只抓职场**：`TARGET_TAG=职场`，仅抓职场 1,036 条的销量；学习/其他标签暂缓（商品数据仍全部保留在网站）
- **自动 CI**：抓到数据后自动建分支 → 提 PR → CI 校验 → 合并到 main

### 使用国内 IP 代理（可选）

默认走 GitHub Actions 境外 IP。若需国内 IP 出口，在仓库 Settings → Secrets and variables → Actions 新增 secret：

```
XHS_PROXY = http://user:pass@your-proxy-host:port
```

留空则直连。代理仅用于访问公开商品页，不涉及任何账号登录。

### 本地手动抓取

```bash
npm install && npx playwright install chromium
node scripts/gh_scrape.mjs
# 或旧版 Python 脚本（本机 ego-browser）
python3 scripts/scrape_sold.py
```

数据为抓取时点的快照。如需更新飞书源数据，重新导出并覆盖 `data/products.json` 即可。
