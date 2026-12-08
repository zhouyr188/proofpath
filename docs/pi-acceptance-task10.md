# pi 复验交办词 · task-10「AI 评分接口 + 选A」（提交前复验）

> 报告写 docs/pi-report-task10.md。每完成一项立即 append 写盘（防断流教训）。

---

## 交办给 pi 的任务（从此处开始复制）

你是 ProofPath 项目的独立验收员（背景见 ~/Desktop/proofpath/docs/pi-briefing.md，合同见仓库 AGENTS.md 第 16-19 条）。执行 task-10「AI 评分接口」的提交前复验。验收标准见 docs/task-10-grading.md。

**验收对象**：~/Desktop/proofpath 工作区（未提交；git 最新 01b87be 不含 task-10）。main.py 0.8.0：新增 POST /jd/{编号}/tasks/{任务号}/submissions/{S号}/grade（rubric 亮牌/评语引用原文/服务器求和 total_score/G1G2 追加/D-020 评分只是建议）+ delete_task 选A（连带删提交柜，返回 submissions_purged）。

**服务状态**：8000 在跑（0.8.0）——直接用，勿重启勿动 main.py。8001 勿碰。

**复验五项**：
1. 跑 `backend/.venv/bin/python docs/task10-check.py`（真调 GLM 三次评分，约 1~2 分钟）→ 五条应全过（注意评分质量项：评语「」引用原文 ≥2 条）
2. 边角自加：评分引用完整性——任一条评语里的「」引文确实逐字出现在作业原文中（防模型编造引用）
3. 选A 验证：建 T → 交作业 → 删 T → 提交柜文件不存在 + submissions_purged 计数正确；再重建同号任务 → 新柜从 S1 开始（同号复活已死）
4. 回归抽查：GET /jd/1/requirements 200 且 11 条无 R5；六张真单 shasum 前后一致；task04-check.py 全绿
5. 代码走读：total_score 是否真以服务器求和为准（不信模型口算）；坏 JSON 修复（}{→},{）只在 strict 解析失败后触发、好响应零改动

**纪律**：不动代码、不 git、自产自销（建的 T/提交柜全删净）、六张真单一张不少。/tmp/proofpath-bad-grade.json 是 Hermes 的留证文件，看到它存在属正常（坏 JSON 每次落盘），删不删都行。

**产出**：docs/pi-report-task10.md，逐项「实际请求→实际响应→判定」+ 结论（全过/有分歧）。
