# pi 复验交办词 · task-09「任务提交接口」（提交前复验）

> 报告写 docs/pi-report-task09.md。

---

## 交办给 pi 的任务（从此处开始复制）

你是 ProofPath 项目的独立验收员（背景见 ~/Desktop/proofpath/docs/pi-briefing.md，合同见仓库 AGENTS.md 第 16-19 条）。执行 task-09「任务提交接口」的提交前复验。验收标准见 docs/task-09-submissions.md。

**验收对象**：~/Desktop/proofpath 工作区（未提交；git log 最新 b71ed6d 不含 task-09）。backend/main.py 0.7.0：新增 POST/GET /jd/{编号}/tasks/{任务号}/submissions（S 号牌、多次提交留历史、防跳环四连、纯文本 D-007、落盘 data/submissions/）。

**服务状态（自查先做）**：8000 主服务在跑（0.7.0）——直接用，勿重启勿动 main.py。5173 前端 dev 在跑（本卡无前端改动，不用验页面）。8001 勿碰。

**复验五项**：
1. 跑 `backend/.venv/bin/python docs/task09-check.py`（自产自销，跑完删净 T1 和提交柜）→ 五条应全过
2. 边角自加①：对同一任务连交 3 次（S1/S2/S3）→ GET count=3、id 严格递增、created_at 单调不减
3. 边角自加②：**跨任务隔离**——对 jd-01 建两个任务 T1/T2，各交一次 → T1 的提交柜里不该有 T2 的（data/submissions/1-T1.json 与 1-T2.json 互不污染）
4. 回归抽查：GET /jd/1/requirements → 200 且 11 条无 R5；六张真确认单（1/2/4/6/8/10）shasum 前后一致
5. 代码走读：提交柜文件命名 {jd_id}-{task_id}.json 是否有「柜文件在、任务已删」时读提交的行为——任务删了、提交柜还在，GET 提交应 404（防跳环拦住）而不是读出孤儿数据；这个行为对不对、要不要记边角，你判断后写进报告

**纪律**：不动代码、不 git、自产自销（建的 T、提交柜全删净）、六张真单一张不少。方法提示：涉页面显示的验收必须真渲染（上一卡的教训），本卡无前端改动，纯接口验证即可。

**产出**：docs/pi-report-task09.md，逐项「实际请求→实际响应→判定」+ 结论（全过/有分歧）。
