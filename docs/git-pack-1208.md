# 12-08 git 内容包（Zoey 亲手三件套用 · 照抄即可）

> 今天一张卡：task-11 前端提交+评分页——流水线最后两环节进网页，六环全部能在页面上跑了。
> 你今晨贴的 30 号真实 JD 已在库里（不进 git，在 data/），建任务交作业就能看评分全流程。

## 三件套（在 ~/Desktop/proofpath 下敲）

```bash
git add .
git commit -m "W6前置: task-11 前端提交+评分页(选任务/交作业/评分展示rubric逐条/G1G2追加/转圈防连点/无通过判定UI=D-020界面落地), 代理口全链路+渲染检查+回归全绿; 流水线六环全网页化"
git push
```

（pi 复验若抓到问题，我改好提交词再喊你敲；全过就直接敲。）

## 进 git 的内容

**改（3）**：
- frontend/src/App.tsx——⑤ 交作业+AI 评分区块（类型+state+函数+渲染）
- LEARNING_LOG.md / PROJECT_STATUS.md——12-08 记账

**新增（3）**：
- docs/task-11-frontend-submit-grade.md——任务卡
- docs/task11-check.py——验收脚本（代理口全链路+渲染检查，自产自销）
- docs/pi-acceptance-task11.md（+复验报告出来后一并）——pi 交办词

**不进 git**：data/（30 号真实 JD 在这，永不进 git 但永不删）、.env、node_modules/

## 你今天的亲手验收（5 分钟，你的产品你验）

浏览器开 http://localhost:5173 ：
1. 30 号 JD 建个任务（AI 起草或自己写都行）
2. ⑤ 区选任务 → 交一份作业（随便写点真东西）
3. 点「AI 评分」→ 看 rubric 逐条出来（这就是全流水线的终点画面）
4. 再评一次 → G2 追加在下面（同一作业反复评看稳定性）

跑完这一遍，ProofPath 对你来说就是「能用的产品」而不是「能跑的代码」了。
