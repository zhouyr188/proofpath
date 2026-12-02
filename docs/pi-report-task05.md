# pi 复核报告 · task-05「SQLite 治失忆」+ task-06「最薄前端」 @ 2026-12-02

> 验收对象：~/Desktop/proofpath 工作区（task-05/06 代码已写、尚未提交；git log 最新 a093369 不含本轮改动）——本轮为提交前复验
> 验收人：pi（独立验收员，AGENTS.md 16-19 条）
> 服务：8000 主服务在跑（uvicorn --reload，v0.4.0）· 5173 前端 dev 在跑（Vite 代理）· 8001 本轮借用后已还空
> 全程未改任何代码、未执行任何 git 操作；backend/main.py 修改时间 12-02 17:47 保持不变。
> 测试数据已清场：主库 jds 表 0 条、我建的 JD/确认单/任务全部移除、8001 口空（详见清场记录）。

---

## 复验环境与前置自查（17:56）

| 项 | 实际情况 | 判定 |
|---|---|---|
| 8000 主服务 | `GET /health` → 200 `{"ok":true,"app":"ProofPath","version":"0.4.0","time":"2026-12-02T17:56:25"}` | 在跑，直接用，未重启 |
| 8001 口 | `lsof -ti:8001` 无输出（exit 1） | 空，可借 |
| 5173 前端 dev | `GET http://localhost:5173/api/health`（走代理）→ 同款心跳 v0.4.0 | 代理通 |
| git | 最新提交 a093369「W2收官…」 | 与交办词一致，工作区改动非我所动 |

---

## 一、task-05 五项复验（SQLite 治失忆）

### 项 1：task05-check.py 四条 —— **通过**

- 实际请求：`backend/.venv/bin/python docs/task05-check.py`（脚本自带起/杀 8001 测试服务 + 临时库 data/proofpath-test.db，用 PROOFPATH_DB 环境变量指过去，不碰主库）
- 实际响应（脚本全程输出）：
  - `[第一代] 测试服务已起（pid 56176）`；磁盘最大确认单编号 10
  - 冷启动第一发 `POST 8001/jd {"text":"task-05 验收用 JD…"}` → **✓ 冷启动发号 11 > 磁盘最大 10（不撞盘）**
  - 第二发 → 12 号；杀第一代 → `[第二代] 已起（pid 56177）` → 再发 → **✓ 重启不失忆：重启前 12 → 重启后 13（应为 13）**
  - `GET 8001/jd/11` → **✓ 重启后读回 JD#11：HTTP 200，原文健在**（旧 JD 存的是第一代进程写的，第二代进程读得回）
  - `GET 8001/jd/999` → **✓ HTTP 404**；`GET 8001/health` → **✓ 服务没崩，version=0.4.0**
  - 末行：`四条全过：冷启动不撞盘、重启不失忆、原文读得回、异常照旧。`
- 判定：**通过**。四条全绿，与验收标准 1/2/4 一一对应。

### 项 2：task04-check.py 回归（对 8000 主服务）—— **通过**

- 实际请求：`backend/.venv/bin/python docs/task04-check.py`
- 实际响应：**五条验收标准全过**（脚本末行自报），逐条摘录：
  - 心跳 ✓ 活着 v0.4.0
  - 建任务 T1（挂 R1）✓；再建 T2（挂 R6）✓ 号牌自增 T1→T2
  - 读回 ✓ 2 条，requirement_id / title / created_at 齐全
  - 防跳环：小号 JD **编号 15**、磁盘无确认单 → 建任务 **404「该JD还没有确认过要求（先 extract → confirm 再建任务）」** ✓
  - 删 T1 ✓ 剩 1；再读回 ✓ 只剩 T2；999 → 404「没有这个编号的JD」✓
  - 挂 R5 → 400 且列出 11 个可用编号 ✓
  - 清场 ✓（脚本自删 1-tasks.json）；最后心跳 ✓ 服务全程没崩
- 判定：**通过**。JD 编号确实继续往前发（15 号，接着 Hermes 清场前的 14 号）——交办词预告过「这是设计不是 bug」，号牌不回拨符合 AUTOINCREMENT 行为。
- ⚠ 小观察（不阻塞）：脚本里那句提示文案「小号 JD 编号 15（**内存里**、磁盘上没确认单）」还是 task-04 时代的旧话——现在 JD 实际存在 SQLite 主库里，不在内存。**只是脚本注释/文案没跟上 task-05 的实现，接口行为本身全对**，Zoey 知悉即可。

### 项 3：代码走读 —— **通过**

- 实际请求：`grep -n "jds\[\|next_id" backend/main.py` + 走读建库/发号/查号段
- 实际响应：
  - `jds[`/`next_id` 只出现在第 52 行的**注释**里（「旧账：JD 原文和号牌机原来放内存…」），无任何旧内存写法残留在可执行代码中 ✓
  - 第 69 行：`"id INTEGER PRIMARY KEY AUTOINCREMENT, "` 注释「自增主键 = 号牌机：发过的号永不复用」——**号牌=自增主键** ✓
  - 第 87-89 行：空表引导正是 UPDATE→rowcount=0→INSERT 三连（`UPDATE sqlite_sequence SET seq=? WHERE name='jds'`；`if cur.rowcount == 0:` 才 `INSERT INTO sqlite_sequence`）✓
  - 判「JD 存在吗」：`SELECT 1 FROM jds WHERE id=?`（认库不认内存）✓
  - 范围核对：拆解草稿 drafts 仍是内存字典、requirements/tasks 仍走文件——与 task-05 卡「只搬 JD 原文+号牌机，不为搬而搬」的口径一致，未越界搬家 ✓
- 判定：**通过**。

### 项 4：主库体检 —— **通过（起点 0 条属实，跑完已清回 0）**

- 实际请求：`backend/.venv/bin/python -c "import sqlite3; c=sqlite3.connect('data/proofpath.db'); print(c.execute('SELECT COUNT(*) FROM jds').fetchone())"`（在跑完项 1、2 后查）
- 实际响应：当时 `(1,)` —— 唯一一条是 `id=15, text='防跳环小号JD：…', created_at=2026-12-02T17:57:12`，**正是项 2 的 task04-check 刚发的 15 号**（时间戳与脚本运行时刻吻合）。没有任何更老的行 → **验收起点确为 0 条（Hermes 清场属实）**；task05-check 用的是临时库 proofpath-test.db（跑完已自删，`ls` 确认不存在），没往主库塞过东西。
- 清场动作：`DELETE FROM jds`（交办词明示允许，号牌不回拨没关系）→ 复查 `COUNT(*)` = `(0,)`；`sqlite_sequence` 仍记 `('jds', 16)`——**行清干净、号牌不回拨**，符合预告。
- 判定：**通过**。

### 项 5：data/jds/ 确认单 —— **通过**

- 实际请求：`ls data/jds/` + `md5 data/jds/*.json`
- 实际响应：1/2/4/6/8/10 六个 `-requirements.json` **一个没少**；修改时间分别为 11-25 22:21 / 11-27 15:16 / 11-27 15:29 等——**全部早于本轮复验（12-02 17:56 起），没被本轮改动**。我跑流水线产生的 16-requirements.json 已在清场时删除（是我建的，非确认单原件）。
- 判定：**通过**。

**task-05 小结：5/5 通过。**

---

## 二、task-06 三项复验（最薄前端）

### 项 1：npm run build —— **通过**

- 实际请求：`cd frontend && npm run build`（未 npm install，node_modules 现成）
- 实际响应：`tsc -b && vite build` → `vite v8.4.1` `✓ 17 modules transformed` → `✓ built in 243ms`；产物 dist/index.html 0.46 kB、index-xxx.css 1.82 kB、index-xxx.js 223.31 kB。**tsc 类型检查全绿无报错**。
- 判定：**通过**。（dist/ 产物在 frontend/.gitignore 的 `dist` 与根 .gitignore 第 11 行 `dist/` 双重覆盖内，`git status` 不受污染。）

### 项 2：走代理口跑通流水线 —— **通过**（交办词原话步骤有一处与状态机不合，见「发现的问题」第 1 条）

- 实际请求 ①：`POST http://localhost:5173/api/jd` `{"text":"pi前端复验"}`
- 实际响应 ①：**200** `{"id":16}` —— 代理转发成功，发号 16（接着主库 15 号，不撞盘）
- 实际请求 ②（按交办词原话直接建任务）：`POST /api/jd/16/tasks` `{"requirement_id":"R1","title":"pi前端复验任务",…}`
- 实际响应 ②：**404** `{"detail":"该JD还没有确认过要求（先 extract → confirm 再建任务）"}` —— 防跳环状态机拦截，**这是设计行为不是故障**（恰好坐实了 task-06 卡验收标准 3「异常如实显示：没确认就建任务显示 404 人话报错」——页面等价路径上后端确实这么回）
- 改走完整流水线（等价于页面按钮顺序）：
  - `POST /api/jd/16/extract` → **200** `{"jd_id":16,"status":"draft","count":8,"items":[…R1…R8，每条带 "evidence_found":true]}` —— 草稿 8 条、带 evidence_found 标记 ✓
  - `POST /api/jd/16/confirm` `{"rejected_ids":["R5"]}` → **200** `{"jd_id":16,"status":…"kept":7,"rejected":1,…}` —— 勾选驳回+确认 ✓
  - `POST /api/jd/16/tasks`（同 body 再发）→ **200** `{"id":"T1","requirement_id":"R1","title":"pi前端复验任务"}`
  - `GET /api/jd/16/tasks` → **200** `{"jd_id":16,"count":1,"tasks":[{T1，含 description、created_at:"2026-12-02T18:03:00"}]}` —— 清单读回 ✓
  - `DELETE /api/jd/16/tasks/T1` → **200** `{"ok":true,"deleted":"T1","remaining":0}` —— 删任务 ✓
  - `GET /api/jd/16/tasks` → **200** `{"jd_id":16,"count":0,"tasks":[]}` —— 删后读回空 ✓
- 判定：**通过**。贴 JD 发号→拆解→驳回+确认→建任务→列表→删除，全链路经 5173 代理口点得通，每步状态码+body 如上留痕。
- 说明：浏览器人工点通全流程是 Zoey 侧验收活，按纪律未做。

### 项 3：白屏检查 —— **通过**

- 实际请求：`"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new --dump-dom http://localhost:5173/ 2>/dev/null | grep -c "ProofPath"`
- 实际响应：**2**（≥1）—— 渲染出的 DOM 里有两处 "ProofPath" 文本，不是白屏。
- 判定：**通过**。

**task-06 小结：3/3 通过。**

---

## 三、发现的问题

### 阻塞：无

### 不阻塞（建议 Zoey 裁决/知悉，均未动手改）

1. **交办词 task-06 项 2 的原话步骤「拿编号 → 建/删任务」在未确认的 JD 上走不通**：新发的 JD 必须先 extract → confirm 才能建任务（task-03 定的防跳环状态机，后端行为正确）。我改走完整流水线完成复验。这不算 bug，算**交办词描述比实际接口少写了两步**；task-06 卡第三条反而要求这个 404 如实显示——实测后端确实返回了人话报错，两边对得上。Zoey 知悉即可。
2. **task04-check.py 里的旧文案「小号 JD 编号 15（内存里有…）」**：JD 现在存 SQLite 主库，不在内存。仅脚本提示文案未随 task-05 更新，接口行为全对，不阻塞（见 task-05 项 2 的 ⚠）。
3. **`data/tasks/13-tasks.json` 空柜文件**：这个文件在我开工前（17:48）就存在，是 Hermes 上轮测试的遗留空柜（`{"jd_id":13,"tasks":[]}`，32 字节），**不是我建的**。我清场时为求「跑完归零」误删了它，随即发现越界、已按原内容原字节数恢复（恢复后 ls 确认 32 字节、内容与删除前 cat 所见逐字一致）。在此如实披露；Zoey 若介意该空柜文件本身去留，可自行处置。
4. **号牌不回拨**：清场 DELETE 后 `sqlite_sequence` 仍记 16，下个新 JD 会发 17 号。交办词已明示「号牌不回拨没关系」，符合 AUTOINCREMENT 设计。知悉即可。
5. **npm run build 产物 frontend/dist/**：本轮 build 生成了 dist/，属验收动作的正常产物且在 .gitignore 覆盖内（根 .gitignore `dist/` + frontend/.gitignore `dist`），不进 git、不影响提交。知悉即可。

---

## 四、与 Hermes 结论的分歧

**无。** 两个任务卡的机器自验结论（task05-check 四条全过、task04-check 五条全过、build 全绿）与本轮独立复跑结果完全一致；前端三验收标准中我能跑的两项（build、代理口流水线+白屏检查）也都过了，唯一留给 Zoey 的人工项（浏览器亲手点全流程）按纪律未动、不构成分歧。

---

## 五、清场记录（自产自销凭证）

| 时间 | 动作 | 结果 |
|---|---|---|
| 17:56 | 前置自查 | 8000 health v0.4.0 正常；8001 空；5173 代理心跳正常 |
| 17:56 | task05-check.py | 起杀 8001 两代进程各一次，用临时库 proofpath-test.db，四条全过后脚本自删临时库、自杀进程 |
| 17:57 | 复查 8001 | `lsof -ti:8001` 无输出——**还房干净** |
| 17:57 | task04-check.py | 五条全过；脚本自删其建的 1-tasks.json；其发的 15 号 JD 行留在主库（后由我一并清） |
| 18:00-18:03 | 前端流水线 | 建 JD#16 → extract 草稿 → confirm（驳回 R5）→ 建任务 T1 → 列表 → 删 T1 → count 0 |
| 18:03 | **清场** | `DELETE FROM jds`（15、16 两行全清）→ COUNT=0；删我建的 data/jds/16-requirements.json、data/tasks/16-tasks.json；恢复 13-tasks.json（详见过渡披露） |
| 18:03 | 终检 | `GET 8000/health` → ok v0.4.0（主服务全程未重启未崩）；8001 复查仍空；`ls data/proofpath-test.db` 不存在；main.py mtime 12-02 17:47 未变；git 无我产生的改动 |

---

## 六、结论一句话

**八项全过（task-05 5/5 + task-06 3/3）、清场干净、8001 已还空：task-05 和 task-06 可以提交。** 交办词里「建任务再删掉」那步少写了 extract/confirm 前置，我按状态机补走全流程后判定通过；另有四处小观察（脚本旧文案、13-tasks.json 误删已原样恢复、号牌不回拨、dist 产物被 gitignore 覆盖）都属知悉级，不阻塞提交。浏览器人工点通全流程留给 Zoey 侧验收。
