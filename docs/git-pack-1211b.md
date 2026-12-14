# 12-11 git 内容包（1211b · task-14 证据卡前端 + task13-check 重试加固）

> task-14 五条全过（渲染 2/2 + 代理口全链路 + build 绿）；回归 04/12/13 全绿。
> **至此流水线七环全部网页可操作，项目只剩部署上线。**
> 三条追认不变（曲线口径×2 + 证据卡不带作业原文——回「追认」或提异议）。

## 三件套（在 ~/Desktop/proofpath 下敲）

```bash
git add .
git commit -m "W6补二: task-14证据卡前端(⑥区生成按钮+卡片渲染+纯文本复制导出, 流水线七环全网页化, 项目只剩部署), TS整对象转型经unknown中转; task13-check补extract三发重试(GLM瞬时手滑12-11连撞三次)"
git push
```

## 进 git 的内容

**改（5）**：
- frontend/src/App.tsx——⑥ 证据卡区 +67 行（EvidenceCard 类型/loadEvidenceCard/纯文本生成/渲染）
- docs/task13-check.py——extract 三发重试
- LEARNING_LOG.md / PROJECT_STATUS.md——12-11 晚二场记账
- docs/task-14-evidence-card-frontend.md 算新增（见下）

**新增（2）**：
- docs/task-14-evidence-card-frontend.md——任务卡
- docs/task14-check.py——验收脚本（五条全过）
- docs/git-pack-1211b.md——本包

**不进 git**：data/、.env、node_modules/

## 你的两个活（合计 8 分钟）

**① 首份真卡（里程碑，你的手）**：打开 http://localhost:5173 → JD 编号那里填 **30** → 点「生成证据卡」
——看到 30 号 JD 的卡片（5 条要求全在，任务区暂时是空的）。哪天你在页面上给 30 号建任务、交作业、评分，这张卡就自动长肉。**「生成」这一下是你的——按 12-08 规矩，关键里程碑你亲手。**

**② 三件套**：上面三条命令。

**残留提醒**：JD1 六份是 12-08 老残留；今晚 RED 三轮另留了 40/41/42 三柜（各 1 任务 2 提交）——验收绿灯轮清场只清自己 43 号，失败轮没走到清场步。已走 API 清掉（选A 连带作业柜），七张真单原封。JD1 的六份还躺着，你说「清」我清，说「留」就留。
