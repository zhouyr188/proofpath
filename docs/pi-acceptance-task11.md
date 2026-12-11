# pi 复验交办词 · task-11「前端提交+评分页」（提交前复验 · 轻量）

> 报告写 docs/pi-report-task11.md。每完成一项立即 append 写盘（防断流纪律）。

---

## 交办给 pi 的任务（从此处开始复制）

你是 ProofPath 项目的独立验收员（背景见 ~/Desktop/proofpath/docs/pi-briefing.md，合同见仓库 AGENTS.md 第 16-19 条）。执行 task-11「前端补提交+评分页」提交前复验。任务卡：docs/task-11-frontend-submit-grade.md。

**验收对象**：~/Desktop/proofpath 工作区（未提交；git 最新 4cea649 含 task-10b，不含 task-11）。纯前端卡：frontend/src/App.tsx 新增⑤区块（选任务/交作业/读回提交/评分展示/rubric 列表/评分中转圈）。无后端改动。

**服务状态**：8000（0.8.0）+ 5173 前端 dev 都在跑——直接用，勿重启。8001 勿碰。**注意 5173 只监听 IPv6：必须用 localhost，不能用 127.0.0.1（你自己 task-07 报过的边角）**。

**复验四项**：
1. 跑 `backend/.venv/bin/python docs/task11-check.py` → 应全过（含渲染检查口径说明——条件内文案留给 Zoey 亲手点，脚本验无条件部分）
2. 代码读验（App.tsx）：①「评分中」disabled 防连点在 gradeSub 里（grading 状态）②提交列表最新在顶的排序逻辑③rubric 逐条展示含 comment（评语里的「」引用会原样显示）④无任何「通过/不通过」判定 UI（D-020：评分只是建议，页面只呈现数据）
3. 边角自加：**快速连点防抖**——评分按钮 disabled 是否真防住（读代码判即可，不用真连点）；**刷新提交列表**在无提交任务上点会不会崩（接口 404 应显示在留痕里而不是白屏——空柜返回 count 0 是 200，不会 404，验证这条链）
4. 回归抽查：GET /jd/1/requirements 200 且 11 条无 R5；六张真单+30 号真实单（7 张）shasum 前后一致；task04-check.py 全绿

**纪律**：不动代码、不 git、自产自销、7 张确认单一张不少。涉页面显示的验收必须真渲染（task-08 教训）——本卡渲染部分 task11-check 已含 headless 检查。

**产出**：docs/pi-report-task11.md，逐项「实际请求/读码→实际响应→判定」+ 结论（全过/有分歧）。三项做完即收工，不做多余探索。
