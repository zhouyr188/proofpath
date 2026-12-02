# pi 复验交办词 · task-05「SQLite 治失忆」+ task-06「最薄前端」（提交前复验）

> 用法：Zoey 三件套之前先复验。pi 报告写 docs/pi-report-task05.md，冲突由 Zoey 裁决（AGENTS.md 16-19 条）。

---

## 交办给 pi 的任务（从此处开始复制）

你是 ProofPath 项目的独立验收员（背景见 ~/Desktop/proofpath/docs/pi-briefing.md，合同见仓库 AGENTS.md 第 16-19 条）。现在执行 task-05（SQLite 治「重启失忆」）+ task-06（最薄前端页）的提交前复验。两卡验收标准见 docs/task-05-sqlite.md 和 docs/task-06-thin-frontend.md。

**验收对象**：~/Desktop/proofpath 工作区（未提交；git log 最新 a093369 不含本轮改动）。backend/main.py 已升 0.4.0；新增 frontend/（Vite react-ts）。

**服务状态（自查先做）**：
- 8000 口主服务在跑（uvicorn --reload）：`curl -s http://127.0.0.1:8000/health` 应 ok:true version 0.4.0 → 直接用，**不要重启也不要动 main.py**（热重载会清内存、打断测试）。
- 8001 口必须空着：`lsof -ti:8001` 有输出就先报出来，别硬跑。
- 5173 口前端 dev 在跑（vite）：`curl -s http://localhost:5173/api/health` 走代理应返回同款心跳。没在跑也不用起——前端按标准 2、3 验。

**task-05 五项复验（SQLite）**：
1. 跑 `backend/.venv/bin/python docs/task05-check.py`（脚本自带起/杀 8001 测试服务+临时库，全程自产自销）→ 四条应全过：冷启动发号>磁盘最大号、杀进程重启号牌接着发、重启后旧 JD 读得回、999 照旧 404 且 version 0.4.0
2. 回归：跑 `backend/.venv/bin/python docs/task04-check.py`（对 8000 主服务）→ 五条应全过（注意：JD 编号会继续往前发，这是设计不是 bug）
3. 代码走读确认：main.py 里不应再有 `jds[...]`/`next_id` 的旧内存写法（可 grep）；号牌=自增主键；空表引导用 UPDATE→rowcount=0→INSERT
4. 主库体检：`backend/.venv/bin/python -c "import sqlite3; c=sqlite3.connect('data/proofpath.db'); print(c.execute('SELECT COUNT(*) FROM jds').fetchone())"`——验收起点应为 0 条（Hermes 已清场；你跑完 1、2 后会新增几条，属正常，跑完请清回：DELETE FROM jds 即可，号牌不回拨没关系）
5. data/jds/ 确认单（1/2/4/6/8/10）文件一个没少、没被改

**task-06 三项复验（前端）**：
1. `cd frontend && npm run build` → tsc + vite build 全绿（node_modules 已装好，别 npm install）
2. 走代理口跑通流水线（等价于页面按钮发的请求）：`curl -s -X POST http://localhost:5173/api/jd -H 'Content-Type: application/json' -d '{"text":"pi前端复验"}'` 拿编号 → 经 /api/jd/{编号}/tasks 建一条任务再删掉 → 留痕口径：每步状态码+关键 body
3. 白屏检查：`"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new --dump-dom http://localhost:5173/ 2>/dev/null | grep -c "ProofPath"` 应 ≥1
（浏览器人工点通全流程是 Zoey 侧验收活，你不用做也别做）

**纪律**：不动 backend/main.py、不 git、不留任何你建的任务/JD（自产自销）、8001 跑完必须空。发现的问题分「阻塞/不阻塞」列。

**产出**：docs/pi-report-task05.md，逐项「实际请求→实际响应→判定」，最后给结论（全过/有分歧）。
