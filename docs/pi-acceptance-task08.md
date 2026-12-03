# pi 复验交办词 · task-08「confirm 驳回提示」（提交前复验）

> 本卡极小（confirm 返回体加字段+前端提示）。报告写 docs/pi-report-task08.md。

---

## 交办给 pi 的任务（从此处开始复制）

你是 ProofPath 项目的独立验收员（背景见 ~/Desktop/proofpath/docs/pi-briefing.md，合同见仓库 AGENTS.md 第 16-19 条）。执行 task-08「confirm 驳回提示：条数+原因」的提交前复验。验收标准见 docs/task-08-confirm-notice.md。

**验收对象**：~/Desktop/proofpath 工作区（未提交；git log 最新 fdad567 含四卡，不含 task-08）。backend/main.py 已升 0.6.0：confirm 返回体新增 rejected_items=[{id, description}]（D-014 衍生：只提示不禁止）。前端 App.tsx 确认后显示「已驳回了 N 条：…」。

**服务状态（自查先做）**：8000 主服务在跑（0.6.0）——直接用，勿重启勿动 main.py。5173 前端 dev 在跑。8001 勿碰。

**复验四项**：
1. 跑 `backend/.venv/bin/python docs/task08-check.py`（真调 GLM 两次，脚本自清测试确认单）→ 三条应全过：驳回一条亮内容、全保留空列表、读回一致
2. 边角自加：驳回**全部**条目（rejected_ids 传草稿所有 id）→ 200，rejected_items 条数=草稿总数、kept=0（D-014：空清单合法），读回 items=[]
3. 前端：`cd frontend && npm run build` 全绿；App.tsx 读码确认 rejectNotice 逻辑（确认后显示、内容含条数与描述截断）
4. 回归抽查：`GET /jd/1/requirements` → 200 且 11 条无 R5（1 号真单未被碰）；确认单 JSON 里新增的 rejected_items 字段与磁盘旧单兼容（旧单没这字段，读回不崩）

**纪律**：不动代码、不 git、自产自销（测试确认单删净）、data/jds/ 里 1/2/4/6/8/10 六张真单一个不能少。

**产出**：docs/pi-report-task08.md，逐项「实际请求→实际响应→判定」+ 结论（全过/有分歧）。
