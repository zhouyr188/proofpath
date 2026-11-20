# pi 首单验收 · 交办词（task-02 三项验收）

> 用法：Zoey 在周六主场把本文件全文复制粘贴给 pi。验收完 pi 出报告，与 Hermes 结论对照，Zoey 裁决。

---

## 交办给 pi 的任务（从此处开始复制）

你是 ProofPath 项目的独立验收员（背景见 ~/Desktop/proofpath/docs/pi-briefing.md，合同见仓库 AGENTS.md 16-19 条）。现在执行 task-02「JD 输入接口」的里程碑验收。

**验收对象**：~/Desktop/proofpath/backend/main.py（最新已提交版本，git log 最新为 5498770 或更新）

**起服务方法**：
```
cd ~/Desktop/proofpath/backend
.venv/bin/uvicorn main:app --reload
```
（在独立终端跑；验收完 Ctrl+C 关掉）

**三项验收标准**（来自 docs/task-02-jd-api.md，逐条跑、附实际输出摘录）：

1. **提交返回编号**：用 curl POST 提交 examples/jd-01.md 的完整内容（读文件原文作为 text 字段值），期望返回 JSON 含自增编号
2. **读回一字不差**：用上一步拿到的编号 GET /jd/{编号}，期望返回内容与 jd-01.md 原文完全一致（可写个小脚本逐字符比对）
3. **空文本 400**：POST 提交 {"text": ""}，期望返回 422 或 400（Pydantic 空串目前可能放行——如实记录实际状态码，这本身是重要发现）；服务必须不崩，随后再正常提交一发验证服务还活着

**注意**：
- 若 GET /jd/{id} 接口尚不存在（404），如实记录「标准 2 未通过：接口未实现」，这是预期内的可能结果
- 按你简报里的报告模板出报告，结论用中文人话
- 不要改任何代码，不要 git 操作，只跑和报告
