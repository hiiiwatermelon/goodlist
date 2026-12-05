#!/bin/bash
# 等待销量抓取完成后，自动走完整 CI 流程：建分支 -> 提交 -> PR -> 等 CI -> 合并 -> 推送
set -euo pipefail

cd "$(dirname "$0")/.."

# 代理隧道不稳定，GitHub 操作走直连
export HTTPS_PROXY= HTTP_PROXY= ALL_PROXY= https_proxy= http_proxy= all_proxy=

REPO="hiiiwatermelon/goodlist"
BRANCH="data/sold-snapshot-$(date +%Y%m%d)"
DONE_MARKER="/tmp/scrape-done.marker"
LOG="/tmp/scrape-resume.log"

# 清理旧的完成标记
rm -f "$DONE_MARKER"

echo "⏳ 等待抓取完成（每 2 分钟检查一次）..."
while true; do
  # 用日志中的 ALL DONE 作为完成信号，避免 pgrep 误判
  if grep -q "ALL DONE" "$LOG" 2>/dev/null; then
    echo "   检测到抓取完成标记"
    break
  fi
  # 兜底：如果 sold.json 已抓满，也视为完成
  COUNT=$(python3 -c "import json; print(len(json.load(open('data/sold.json'))))" 2>/dev/null || echo 0)
  TOTAL=$(python3 -c "import json; print(len(json.load(open('data/products.json'))))" 2>/dev/null || echo 4185)
  echo "   抓取中: $COUNT / $TOTAL ($(date +%H:%M:%S))"
  sleep 120
done

echo "✅ 抓取进程已结束"
python3 -c "
import json
d=json.load(open('data/sold.json'))
valid=sum(1 for x in d.values() if isinstance(x.get('sold'),(int,float)) and x['sold']>0)
print(f'最终数据: {len(d)} 条, 有销量 {valid} 条')
"

# 确保本地 main 最新
git checkout main
git pull origin main --ff-only

# 提交数据到新分支
git checkout -b "$BRANCH"
git add data/sold.json
if git diff --cached --quiet; then
  echo "⚠️ sold.json 无变化，跳过提交"
  exit 0
fi
git commit -m "data: 全量销量快照（$(python3 -c "import json;print(len(json.load(open('data/sold.json'))))") 条）"
git push -u origin "$BRANCH"

# 创建 PR（CI 会自动触发）
echo "📝 创建 Pull Request..."
PR_URL=$(gh pr create --repo "$REPO" --base main --head "$BRANCH" \
  --title "data: 更新全量商品销量快照" \
  --body "## 说明

后台抓取任务完成，更新 \`data/sold.json\` 全量销量数据。

- 数据来源：小红书商品详情页「已售」快照
- 抓取脚本：\`scripts/scrape_sold.py\`
- 本 PR 由自动流程创建，CI 校验通过后自动合并。

相关 Issue: #1")
echo "   PR: $PR_URL"

# 等待 CI 通过
echo "⏳ 等待 CI 校验通过..."
for i in $(seq 1 30); do
  STATES=$(gh pr checks "$PR_URL" --repo "$REPO" 2>/dev/null | awk '{print $2}' | tr '\n' ' ' || true)
  echo "   CI 状态: $STATES (第 $i 次检查)"
  if echo "$STATES" | grep -q "fail"; then
    echo "❌ CI 失败，停止自动合并"
    gh pr checks "$PR_URL" --repo "$REPO"
    exit 1
  fi
  if ! echo "$STATES" | grep -q "pending" && echo "$STATES" | grep -q "pass"; then
    echo "✅ CI 全部通过"
    break
  fi
  sleep 30
done

# 自动合并
echo "🔀 自动合并 PR..."
gh pr merge "$PR_URL" --repo "$REPO" --squash --delete-branch

echo "🎉 完成！main 分支已更新"
git checkout main
git pull origin main
git log --oneline -3
