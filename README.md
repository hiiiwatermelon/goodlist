# 选品库 · 精选商品导航

基于飞书多维表格「选品库导出商品链接」生成的静态浏览网站，收录 **6,554** 件商品链接。

## 功能

- 🔍 关键词实时搜索（支持高亮匹配）
- 🏷️ 按来源筛选（短链接 / 小红书直达）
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

- 数据文件：`data/products.json`
- 数据来源：飞书 BaseVibe 分享页「选品库导出商品链接」
- 字段：`no`（序号）、`name`（商品名称）、`url`（商品链接）、`id`（记录 ID）
- 链接域名：`xhslink.com`（5,503 条）、`www.xiaohongshu.com`（1,051 条）

数据为导出时的快照，如需更新，重新导出飞书表格记录并覆盖 `data/products.json` 即可。
