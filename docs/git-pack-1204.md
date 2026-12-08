# 12-04 git 内容包（Zoey 亲手三件套用 · 照抄即可）

> 今天两张卡：task-09 提交接口（已由 pi 复验全过）+ task-10 评分接口（W5 压轴，流水线六环全通）。
> **待你追认一个裁决**：删任务时把它的作业一起删掉（选A，pi 捞出的「同号复活」边角的修法）——大白话：删任务=删「建错了」的东西，错建期间交的作业是垃圾数据，跟着一起扔。回复「追认」或「别删」即可。

## 三件套（在 ~/Desktop/proofpath 下敲）

```bash
git add .
git commit -m "W5压轴: task-10 AI评分(rubric亮牌/评语引用原文/总分服务器求和不信模型口算/评分是建议不是判决D-020), 选A删任务连带删作业柜根治同号复活; 三真虫(GLM坏JSON自动修/评语不抄原文/口算9报11); v0.8.0 流水线六环全通"
git push
```

## 进 git 的内容

**改（4）**：
- backend/main.py——评分接口 + delete_task 连带清作业柜 + GLM 坏 JSON 修复重试（v0.7.0→0.8.0）
- docs/task09-check.py——版本断言 ≥0.7.0（不再写死）
- LEARNING_LOG.md / PROJECT_STATUS.md——12-04 两场记账

**新增（3）**：
- docs/task-10-grading.md + docs/task10-check.py——任务卡+验收脚本
- DECISIONS.md 新增 D-020（在文件里，属「改」但单独点名）

**不进 git**：data/submissions/、.env、node_modules/

## 流水线现状（今天全通了）

```
JD → 要求 → 任务 → 提交 → 评分 ✅ 全通（0.8.0）
剩：前端补两环节页面 + V1/V2 进步曲线 + 证据卡 + 部署 ≈4-6 场
```

## 你的裁决活（三件套之外）

1. 追认选A（见上）
2. 评分质量亲眼裁决：跑 `backend/.venv/bin/python docs/task10-check.py` 看那份 9/11 的 rubric——标准公不公平、引用贴不贴切，你说了算（机器验不了这个）

