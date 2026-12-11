# 12-08 git 内容包（第二包 · task-11+12 两卡一起提交）

> pi 判 task-11 四关全绿；task-12 自验+全链路全绿。
> **待你追认两条曲线口径**（大白话）：①曲线画「作业版本」的进步（一份作业评多次只取最新的当定稿分）；②涨跌只跟上一版比（S2 vs S1），不跨版重复算。回「追认」或提异议。

## 三件套（在 ~/Desktop/proofpath 下敲）

```bash
git add .
git commit -m "W6开场: task-11前端提交+评分页(pi四关全绿,评水中笔误已修) + task-12进步曲线(progress接口/最新评分定稿/相邻涨跌/前端轨迹条), 手滑③复合JSON提取法根治(末项缺引号+花括号,原始content按字段抠), v0.9.0"
git push
```

## 进 git 的内容

**改（4）**：
- backend/main.py——progress 接口 + _repair_glm_json 提取法（v0.8.0→0.9.0）
- frontend/src/App.tsx——⑤区评分按钮/轨迹按钮/轨迹条 + 文案笔误
- docs/task10-check.py——版本断言 ≥0.8.0（老毛病第四次）
- LEARNING_LOG.md / PROJECT_STATUS.md——记账

**新增（5）**：
- docs/task-11-frontend-submit-grade.md + task12-check.py + task11-check.py——两卡任务卡+验收脚本
- docs/pi-acceptance-task11.md + pi-report-task11.md——pi 交办词+报告（四关全绿）

**不进 git**：data/（30 号真实 JD）、.env、node_modules/

## 你的验收活（5 分钟）

localhost:5173 → 30 号 JD 建任务 → 交作业 → 评分 → 再交一份更好的 → 评分 → 点「进步轨迹」→ 看到 `S1 x/x → S2 y/y (↑+n)`——**这就是你的进步第一次变成数据**。
