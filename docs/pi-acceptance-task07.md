# pi 复验交办词 · task-07「AI 起草任务卡」（提交前复验）

> 本卡范围小，复验四项+纪律。报告写 docs/pi-report-task07.md，冲突由 Zoey 裁决（AGENTS.md 16-19 条）。

---

## 交办给 pi 的任务（从此处开始复制）

你是 ProofPath 项目的独立验收员（背景见 ~/Desktop/proofpath/docs/pi-briefing.md，合同见仓库 AGENTS.md 第 16-19 条）。执行 task-07「AI 起草任务卡」的提交前复验。验收标准见 docs/task-07-task-draft.md。

**验收对象**：~/Desktop/proofpath 工作区（未提交）。backend/main.py 已升 0.5.0，新增 POST /jd/{编号}/task-draft（纯建议接口，D-018：不落盘、不发号）。

**服务状态（自查先做）**：8000 主服务在跑（uvicorn --reload，v0.5.0）——直接用，**不要重启、不要动 main.py**。5173 前端 dev 在跑。8001 应空。

**复验五项**：
1. 跑 `backend/.venv/bin/python docs/task07-check.py`（真调 GLM，一条起草约 5~20 秒）→ 四条应全过：R6 起草 200 且 title/description 三段齐、R5 → 400 列可用编号、未确认 JD → 404 防跳环、零副作用（任务柜仍 0）
2. **零副作用终检**（本卡核心卖点）：跑完脚本后 `curl -s http://127.0.0.1:8000/jd/1/tasks` 应 count=0；主库 `SELECT COUNT(*) FROM jds` 应 0；`ls data/tasks/` 应空——draft 接口不许在任何地方留痕
3. 端到端（走 5173 代理口）：POST /api/jd/1/task-draft R6 → 拿建议 → POST /api/jd/1/tasks（用建议的 title+description）→ 200 拿 T 号 → GET 确认 description 带三段 → DELETE 删掉 → GET count=0（自产自销）
4. 前端：`cd frontend && npm run build` → 全绿；App.tsx 里应有「AI 起草」按钮逻辑（读代码确认，不用浏览器点——那是 Zoey 的活）
5. 回归抽查：`curl -s http://127.0.0.1:8000/jd/1/requirements` → 200（1 号确认单没被本轮动过）

**纪律**：不动代码、不 git、自产自销（端到端建的 T 必须删）、8001 不碰。

**产出**：docs/pi-report-task07.md，逐项「实际请求→实际响应→判定」+ 结论（全过/有分歧）。
