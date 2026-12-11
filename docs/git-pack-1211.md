# 12-11 git 内容包（合包版 · task-11+12+13 一起上云）

> 说明：12-08 的 task-11+12（git-pack-1208b）一直没提交，今天 task-13 又完工了。
> 两批改动在 backend/main.py 里已经混在一起（拆开需要 git add -p 高级操作，不值当），
> 所以合成**一个 commit** 一次上云。想分两笔留史的念头，等部署后玩 git 时再练。
>
> **三条追认**（回「追认」或提异议）：
> ①曲线两条口径（12-08：每份提交取最新评分当定稿 / 涨跌只跟上一版比）
> ②**证据卡不带作业原文**（隐私口径。大白话：卡片是拿出去给人看的，只放标题/分数/评语摘要这些「结论」，你练习的代码原文留在 ProofPath 里不外带——学习过程数据不外流，只外带结论）
> ③评分引文口径（12-08 遗留：评语引用抄「作业原文」还是「任务卡∪作业」，建议已改成作业原文优先）

## 三件套（在 ~/Desktop/proofpath 下敲）

```bash
git add .
git commit -m "W6: task-11前端提交+评分页(pi四关绿) + task-12进步曲线(最新评分定稿+相邻涨跌+前端轨迹条, 手滑③提取法根治) + task-13证据卡接口(纯读零GLM零写入, _progress_points共用口径, 隐私口径不带作业原文), task12-check版本断言改>=老毛病第五次; v0.9.1"
git push
```

## 进 git 的内容（以 git status 为准）

**改（5）**：
- backend/main.py——progress 接口 + evidence-card 接口 + _progress_points 共用 + 提取法兜底（v0.8.0→0.9.1）
- frontend/src/App.tsx——⑤区评分/轨迹按钮与轨迹条（task-11+12 前端）
- docs/task10-check.py——版本断言 ≥0.8.0（12-08 顺手修）
- LEARNING_LOG.md——12-11 条目置顶 + 12-08 两场补记归位
- PROJECT_STATUS.md——12-08/12-11 三条目

**新增（9）**：
- docs/task-11-frontend-submit-grade.md / task-12-progress.md / task-13-evidence-card.md——三张任务卡
- docs/task11-check.py / task12-check.py / task13-check.py——三个验收脚本
- docs/pi-acceptance-task11.md / pi-report-task11.md——pi 交办词+报告（四关全绿）
- docs/git-pack-1208.md / 1208b.md / 1211.md——三个内容包（过程档案）

**不进 git**：data/（30 号真实 JD 及全部测试数据）、.env、node_modules/

## 你的验收活（3 分钟，可选）

```bash
curl -s "http://127.0.0.1:8000/jd/30/evidence-card" | python3 -m json.tool | head -60
```

看一眼 30 号 JD 的卡片：JD 原文、5 条要求都在；任务区现在还是 0——等你哪天在页面上给 30 号建任务、交作业、评分之后，这张卡就活了。**首张真卡的「导出」按钮留给你亲手点**（task-14 做完页面按钮）。
