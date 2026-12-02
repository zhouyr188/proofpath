# pi 复验交办词 · task-04「任务清单增删读」（Zoey 验收通过后用）

> 用法：Zoey 主场验收通过、三件套提交之后，把本文件「从此处开始复制」以下全文粘贴给 pi。
> pi 出报告后与 Zoey 的验收记录对照，冲突由 Zoey 裁决（AGENTS.md 16-19 条）。

---

## 交办给 pi 的任务（从此处开始复制）

你是 ProofPath 项目的独立验收员（背景见 ~/Desktop/proofpath/docs/pi-briefing.md，合同见仓库 AGENTS.md 第 16-19 条）。现在执行 task-04「任务清单增删读」的里程碑复验。

**验收对象**：~/Desktop/proofpath/backend/main.py **工作区版本**（task-04 代码 12-02 已写、尚未提交——git log 最新一条是 a093369「W2 收官」，不含 task-04；本轮为提交前复验，Zoey 三件套后入库）

**服务状态自查（先做）**：
```
curl -s http://127.0.0.1:8000/health
```
- 返回 ok:true 且 version 是 0.3.x → 服务已在跑，直接用，**不要重复启动**（8000 端口被占再启动会 errno 48）
- 连不上 → 自己起一个：
```
cd ~/Desktop/proofpath/backend
.venv/bin/uvicorn main:app --reload
```
（独立终端跑；验收完 Ctrl+C）

**背景**：task-04 在 task-03（要求清单确认落盘 data/jds/{编号}-requirements.json）之后，给每条确认要求挂「可练任务」，三个接口：
- POST /jd/{编号}/tasks —— body 传 {"requirement_id": "R1", "title": "...", "description": "..."}，任务挂在某条已确认要求下，自增发号 T1、T2…，落盘 data/tasks/{编号}-tasks.json
- GET /jd/{编号}/tasks —— 读回该 JD 全部任务
- DELETE /jd/{编号}/tasks/{任务号} —— 硬删错建任务

**已确认的 JD**：磁盘上有确认单的编号都能用（data/jds/ 下 1/2/4/6/8/10-requirements.json，可任选其一）。注意内存号牌机已归零多次，**不要**拿内存里新开的编号当「已确认 JD」用，也不必新调 extract（费 GLM 额度）——认盘不认内存。

**六个测试注意点（先读，防白跑）**：
1. 测试任务请自产自销：跑完把你建的任务全删掉，让 data/tasks/ 保持原样，Zoey 后面还要用。
2. 服务器 11-20 起就是热重载模式，验收过程中**不要**去动 main.py（一动就重载、内存号牌机归零，前面的测试编号全作废重来）。
3. POST /jd 的内存号牌机从 1 号发，可能撞上磁盘旧确认单（1/2/4/6/8/10 号）——判「已确认」只看磁盘确认单在不在，不看内存。
4. 号牌不回收：删掉 T1 后再建新任务发 T3 而不是复用 T1（这是设计，不是 bug——删了的号不复用，防混淆）。
5. 已确认 JD 的被驳回要求编号（如 1 号单没有 R5——那是 Zoey 验收时亲手驳回的）挂任务应 400。
6. version 已升 0.3.0（心跳里的 version 字段），别再按 0.2.x 判。

**六项复验标准**（逐条跑、附实际输出摘录）：

1. **建任务**：对任一磁盘确认单在的编号（建议 1 号，jd-01），POST /jd/1/tasks 挂 R1 → 200 返回 {"id": "T1", ...}；再挂一个别的编号（如 R6）→ 返回 T 开头且数字比上次大 1
2. **读回**：GET /jd/1/tasks → 200，count/tasks 对得上，每条含 requirement_id / title / created_at
3. **防跳环（读侧+写侧）**：POST /jd 开一个小号 JD（拿内存返回的新编号），直接 POST /jd/{新编号}/tasks → 404 且提示含「确认」；GET /jd/{新编号}/tasks → 404
4. **删+读回**：DELETE /jd/1/tasks/{刚建的T1} → 200 返回 ok:true 和剩余数；GET 只剩另一条；再删同一号 → 404 列出现有任务
5. **防手滑白名单**：POST /jd/1/tasks 挂一个不在确认单里的编号（如 R5 或 R99）→ 400 且报错列出该 JD 的可用要求编号
6. **异常**：GET /jd/999/tasks → 404；随后 GET /health 仍 ok:true 且 version 是 0.3.x（服务不崩）

**收尾（必做）**：把你建的测试任务全部 DELETE 掉；如果该编号任务柜清空且文件是你这次跑出来的，可顺手确认 data/tasks/ 里没有残留你建的条目。最后报告里注明「测试数据已清场」。

**产出**：一份复核报告，逐项列「实际请求 → 实际响应（状态码+关键 body 字段）→ 判定」。有分歧单独列出，结论冲突时由 Zoey 逐案裁决。
