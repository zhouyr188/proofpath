# 12-03 git 内容包（Zoey 亲手三件套用 · 照抄即可）

> 今天一张卡：task-08（confirm 驳回提示——W3 挂账的最后一条待办清掉了）。
> 后端+前端改动都不大，但 pi 抓了一只真虫（提示显示不出来）已修，建议尽快提交。

## 三件套（在 ~/Desktop/proofpath 下敲）

```bash
git add .
git commit -m "W3收尾: task-08 confirm驳回提示(rejected_items亮条数+内容), pi复验抓前端真虫(提示嵌草稿区被卸载)已修+双场景渲染验证; v0.6.0"
git push
```

## 提交前扫 diff（合同第 12 条）

```bash
git diff --stat
```

## 进 git 的内容（4 处改 + 3 新增）

**改（4）**：
- backend/main.py——confirm 返回体+落盘 JSON 新增 rejected_items（v0.5.0→0.6.0）
- frontend/src/App.tsx——确认后显示「已驳回了 N 条」；pi 抓虫后：提示搬到草稿区外+doExtract 清旧提示
- LEARNING_LOG.md——12-03 task-08 条目（含 pi 抓虫修复全程）
- PROJECT_STATUS.md——12-03 状态

**新增（3）**：
- docs/task-08-confirm-notice.md——任务卡
- docs/task08-check.py——验收脚本（可反复跑，自清测试确认单）
- docs/pi-acceptance-task08.md / docs/pi-report-task08.md——pi 交办词+复验报告（含阻塞虫的完整实证）

**不进 git**：data/、backend/.env、node_modules/、dist/（.gitignore 已拦）

## 你下次主场 10 分钟

1. 浏览器开 http://localhost:5173 —— 重点点一遍：贴 JD → 拆解 → 勾掉 1~2 条 → 确认 → **看「⚠ 已驳回了 N 条」是否显示**（这就是 pi 抓的虫，修没修好你亲眼验）
2. 顺手用「AI 起草」按钮起草一张任务卡（task-07 的页面功能，上次没点过）
3. 三件套收官

## 下一步（考完六级后）

W3 至此全部清账。提速档下一张卡：提交+评分环节（W5 开场）或她想法清单里的——她定优先级。
