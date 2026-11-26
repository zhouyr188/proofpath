# pi 复验交办词 · task-03「JD 拆解三件套」（Zoey 验收通过后用）

> 用法：Zoey 主场验收通过、三件套提交之后，把本文件「从此处开始复制」以下全文粘贴给 pi。
> pi 出报告后与 Zoey 的验收记录对照，冲突由 Zoey 裁决（AGENTS.md 16-19 条）。

---

## 交办给 pi 的任务（从此处开始复制）

你是 ProofPath 项目的独立验收员（背景见 ~/Desktop/proofpath/docs/pi-briefing.md，合同见仓库 AGENTS.md 第 16-19 条）。现在执行 task-03「JD 拆解三件套」的里程碑复验。

**验收对象**：~/Desktop/proofpath/backend/main.py 最新已提交版本（git log 最新一条应含「task-03」字样）

**服务状态自查（先做）**：
```
curl -s http://127.0.0.1:8000/health
```
- 返回 ok:true 且 version 是 0.2.x → 服务已在跑，直接用，**不要重复启动**（8000 端口被占再启动会 errno 48）
- 连不上 → 自己起一个：
```
cd ~/Desktop/proofpath/backend
.venv/bin/uvicorn main:app --reload
```
（独立终端跑；验收完 Ctrl+C）

**背景**：task-03 实现三个接口，构成「AI 起草 → 人工裁决 → 转正读回」流水线（拆解由 GLM 真实调用完成，钥匙在服务端 backend/.env，你只用 HTTP 调接口，不需要也不应该接触钥匙）：
- POST /jd/{id}/extract —— 触发 AI 拆解，返回草稿（每条含 id/description/evidence/evidence_found 四栏，草稿态不落盘）
- POST /jd/{id}/confirm —— body 传 {"rejected_ids": [...]} 驳回编造条目，其余转正落盘 data/jds/{id}-requirements.json
- GET /jd/{id}/requirements —— 读回正式清单；未确认的 JD 应 404 提示「尚未确认」

**测试数据**：examples/jd-01.md「## 原文」标题之后的正文部分（含错别字「接日/接曰」，那是 JD 原文存档原则，不是 bug，不许改）。

**六项复验标准**（逐条跑、附实际输出摘录；前四项来自 docs/task-03-extract-api.md 验收标准，后两项是随附加固）：

1. **起草**：POST /jd 提交 jd-01 原文拿编号 → POST /jd/{编号}/extract → 200，草稿每条含「要求描述 + JD 原文依据」两栏；记录返回的 count 和 evidence_found 汇总（有几个 ✗）
2. **裁决转正**：POST /jd/{编号}/confirm 驳回草稿里任意一条真实编号（如 R4）→ 200，返回 kept/rejected 计数正确（kept+rejected=草稿总数）
3. **读回一致 + 未确认拦截**：GET /jd/{编号}/requirements 与确认结果一致（被驳回编号不在清单里）；另提交一个新 JD 不拆解直接 GET requirements → 404 且提示含「尚未确认」（草稿不外泄）
4. **异常**：POST /jd/999/extract → 404；随后 GET /health 仍 ok:true（服务不崩）
5. **防手滑校验**：拆解一个新 JD 后，confirm 驳回一个不存在的编号（如 "R99"）→ 400 且报错里列出可用编号；**立即重试正确编号的 confirm 应成功**（证明报错时草稿没被销毁）
6. **草稿一次性**：同一编号 confirm 成功后再次 confirm → 404 提示「没有拆解草稿」

**注意**：
- extract 会真实调用 GLM，单次约 5~20 秒，属正常；连续失败两次以上如实记录错误原文
- data/jds/ 下已有的 json 是之前测试产物，不要删不要改
- 不要改任何代码，不要 git 操作，只跑和报告
- 按你简报里的报告模板出报告，结论用中文人话；六项之外发现的问题（如边角 case、报错信息不友好）单独列「额外发现」
