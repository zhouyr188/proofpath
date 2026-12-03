# pi 复核报告 · task-08「confirm 驳回提示：条数+原因」 @ 2026-12-03

> 验收对象：~/Desktop/proofpath 工作区版本（task-08 代码已写、尚未提交；git log 最新 fdad567 含四卡、不含 task-08——本轮为提交前复验）
> 验收人：pi（独立验收员，AGENTS.md 16-19 条）
> 服务：http://127.0.0.1:8000 · 心跳 `{"ok":true,"app":"ProofPath","version":"0.6.0"}` · 全程未动 main.py、未重启
> 前端 dev：5173 在跑（node 监听 `[::1]:5173`；`curl localhost:5173` 探活 200。注意它只监听 IPv6，用 127.0.0.1 探活会得 000——服务本身是活的，非异常）
> 纪律执行：零代码改动、零 git 操作；测试确认单全部删净（自产自销）。期间一度尝试浏览器动态验证被 Chrome 权限弹窗挡住，按 Zoey 纠偏改回纯终端验证（方法见标准 3）。

---

## 复验环境与前置自查

| 项 | 实际情况 | 判定 |
|---|---|---|
| 服务心跳 | `GET /health` → 200 `{"ok":true,"app":"ProofPath","version":"0.6.0"}` | 服务在跑，直接用，未重启 |
| 版本口径 | 0.6.0（0.5.0 → 0.6.0 升版符合任务卡） | ✔ |
| 磁盘确认单 | data/jds/ 下 1/2/4/6/8/10-requirements.json 六张齐全 | 与纪律要求一致 |
| git 起点 | 最新 fdad567「四卡齐进」，不含 task-08；工作区 M main.py、M App.tsx（task-08 开发本身的状态） | 与交办词一致 |
| 复验期间文件 | backend/main.py mtime 12-03 12:29:39、App.tsx mtime 12-03 12:31:50，复验首查与终检一致 | pi 未写入任何仓库文件 ✔ |

---

## 一、四项复验标准逐条

### 标准 1：task08-check.py 三条 —— **通过**

跑法：`cd ~/Desktop/proofpath && backend/.venv/bin/python docs/task08-check.py`（真调 GLM 两次，脚本自清确认单）。

- **① 驳回一条亮内容** —— 实际请求：开测试小号 22 → `POST /jd/22/extract`（真调 GLM，返回草稿）→ `POST /jd/22/confirm` body `{"rejected_ids": ["R1"]}`
  实际响应：**200**，`rejected_items` 条数=1=rejected 计数 ✔，且亮出内容：`R1 - 参与商业化AI产品全栈研发落地`（id 对得上、description 非空）✔
- **② 全保留空列表** —— 实际请求：开第二小号 23 → extract → `POST /jd/23/confirm` body `{"rejected_ids": []}`
  实际响应：**200**，`rejected_items=[]`、`rejected=0`、`kept=1` —— 空列表是合法态（D-014）✔
- **③ 读回一致** —— 实际请求：`GET /jd/22/requirements`
  实际响应：**200**，11 条，`R1` 不在清单（被驳回的不在正式单里）✔
- 脚本尾部自动清场：`✓ 清场：删测试确认单 22-requirements.json`、`✓ 清场：删测试确认单 23-requirements.json`
- 判定：**通过**。三条全绿，脚本自身无断言失败，跑完服务心跳正常。

### 标准 2：边角——驳回**全部**条目（交办词加试） —— **通过**

pi 自写一次性脚本（urllib 调 8000，跑完即删，未进仓库）：

- 实际请求 ①：`POST /jd`（贴 jd-01 原文）→ **200** `{"id": 24}`
- 实际请求 ②：`POST /jd/24/extract`（真调 GLM）→ 草稿共 **12 条**：R1~R12
- 实际请求 ③：`POST /jd/24/confirm` body `{"rejected_ids": ["R1",…,"R12"]}`（全部 12 个 id）
- 实际响应 ③：**200** `{"jd_id": 24, "confirmed_at": "2026-12-03T12:41:40", "kept": 0, "rejected": 12, "rejected_items": [12 条，每条 {id, description}，description 全非空], "items": []}`
  - 逐点核对：200 ✔ / rejected_items 条数 12 = 草稿总数 12 = rejected 计数 12 ✔ / kept=0、items=[]（空清单合法，D-014）✔ / rejected_items 的 id 集合与草稿全部 id 一一对应 ✔
- 实际请求 ④：`GET /jd/24/requirements` → **200** `items=[]`（kept=0、rejected=12）——读回一致 ✔
- 最后心跳：服务没崩 v0.6.0；测试单 24 号已删（`✓ 清场：删测试确认单 24-requirements.json`）
- 判定：**通过**。「全驳回」这个最狠的边角下，计数、内容、落盘、读回全部对得上，没有隐藏的除零/空清单崩。

### 标准 3：前端 build + App.tsx rejectNotice 逻辑 —— **build 通过；「确认后显示」不通过（阻塞）**

- **build**：`cd frontend && npm run build`（tsc -b && vite build）→ **全绿**：17 modules transformed，vite 8.4.1，246ms，0 报错。✔
- **读码**（App.tsx）：
  - 第 73 行：`rejectNotice` 状态存在 ✔
  - 第 104-119 行 `doConfirm`：确认成功后确实 set 了提示文案，格式 `已驳回了 N 条：R1（描述截断 20 字）…`，全保留时显示「驳回 0 条，全部 N 条转正」——**文案逻辑本身符合任务卡** ✔
  - 第 219-221 行：渲染位置——`{rejectNotice && <p>⚠ {rejectNotice}</p>}` **嵌在 `{draft.length > 0 && (…)}` 草稿区块内部**
- **问题所在**：`doConfirm` 成功路径第 116 行恰恰 `setDraft([])`（确认后清空草稿区，这本身是对的）。React 批量重渲染后 `draft.length === 0` → 整个草稿条件块（含提示那行）一起被卸载——**提示刚设置就被藏起来，用户永远看不到**。
- **验证方法**（Chrome 弹窗挡路 + Zoey 纠偏「纯终端」后）：用项目自带的 react/react-dom（node_modules 里现成的 19.3.1）写了个结构复刻脚本，把 App.tsx 195-223 行的渲染结构原样照抄，用 `renderToString` 渲染两种状态：
  - 场景 A（确认成功后：`draft=[]`、`rejectNotice` 已设置）→ 渲染输出 `<div></div>`，**「已驳回了」在渲染结果里找不到** ✗
  - 场景 B（确认后对同一 JD 再点「拆解」：`doExtract` 不清 rejectNotice，draft 重新有值）→ **上一轮的旧提示这时反而冒出来**（语境错位：草稿是新拆的，提示说的是上一轮驳回）✗
  - 两个场景都与「确认后显示」的验收意图相反：该显示的时候不显示，不该显示的时候露脸。
  - （临时脚本 /tmp/pi-task08-notice-demo.cjs；结构照抄无加工，react-dom 版本与项目一致，条件渲染语义是确定性的。）
- 判定：**不通过**。验收标准第 4 条「确认后页面显示驳回提示」实测达不到——build 全绿≠功能生效。
- **建议修法**（未动手，留给 Zoey/Hermes）：把第 219-221 行那三行 `{rejectNotice && …}` 搬出 `draft.length > 0` 条件块（比如放到草稿区块下方、「③ 正式要求清单」标题上方）；顺手在 `doExtract` 开头补一行 `setRejectNotice('')` 防旧提示残留。合计约 3 行改动，build 已验证过的文案逻辑不用动。

### 标准 4：回归抽查 —— **通过**

- 实际请求 ①：`GET /jd/1/requirements` → **200**，**11 条**、无 R5（id 列表 R1~R4、R6~R12）——1 号真单没被本轮测试碰过 ✔
- 实际请求 ②：`GET /jd/2、/jd/4、/jd/6、/jd/8、/jd/10/requirements` → **五个全 200** ✔
- 旧单兼容实测：磁盘上 1/2/4/6/8/10 六张旧单的 keys 都是 `['confirmed_at', 'items', 'jd_id', 'kept', 'rejected']`——**全都没有 rejected_items 字段，读回全不崩**（后端读回是整文件 json.loads，新字段只写不改读逻辑）✔；新写的单（22/23/24 测试单，已删）实测含 `rejected_items` ✔
- 判定：**通过**。旧数据零影响，新字段纯增量。

**四项小结：标准 1/2/4 通过，标准 3 半通过（build 绿、文案对，但「确认后显示」不成立）。**

---

## 二、发现的问题

### 阻塞（1 条）

1. **驳回提示显示不出来**（标准 3 详述）：App.tsx 第 219-221 行渲染位置错误 + doConfirm 成功即 setDraft([])，提示跟着草稿区一起被卸载。「防手滑当场可见」这个本卡的核心目的落空——驳回错了依然发现不了。**这是验收标准第 4 条的直接不满足，建议修完再提交**（修法约 3 行，见标准 3）。

### 不阻塞（2 条，建议知悉）

2. 「驳回 0 条，全部 N 条转正」的全保留文案（App.tsx 114 行）也嵌在同一渲染块里，同样显示不出来——修标准 3 时一起解决，不用单算。
3. task08-check.py 尾行写「验收标准 4 由浏览器/构建验证」——本轮证明 **build 绿 ≠ 显示生效**（TypeScript 只查类型，查不出条件渲染逻辑错位）。建议以后凡涉及「页面显示」的验收标准，写明「真页面点一遍」为验收方式，别只押 build。

---

## 三、与 Hermes 结论的分歧

**有分歧（1 条，待 Zoey 裁决）**：

| | 结论 | 依据 |
|---|---|---|
| Hermes（交办词转述） | 前端 App.tsx 确认后显示「已驳回了 N 条：…」 | task-08 开发自述 |
| pi 实测 | 确认成功后提示**不可见**（draft 清空导致渲染块整体卸载） | 结构复刻 + 项目自带 react-dom/server 渲染验证：场景 A 输出 `<div></div>`；详见标准 3 |

后端部分（confirm 返回体 rejected_items 的条数/内容/全驳回边角/回归兼容）与 Hermes 结论**一致无分歧**；分歧仅在前端「确认后显示」这一条。

---

## 四、清场记录（自产自销凭证）

| 时间 | 动作 | 结果 |
|---|---|---|
| 12:38 | task08-check.py 建测试单 22、23 | 22：驳 R1 确认；23：全保留确认 |
| 12:41 | pi 边角脚本建测试单 24 | 全驳回 12 条确认 |
| 各脚本尾部 | **清场** | 22/23 由 task08-check.py 自删、24 由 pi 脚本自删，三个 `✓ 清场` 输出在案 |
| 12:42 | 磁盘终检 | data/jds/ 仅剩 1/2/4/6/8/10 六张真单 ✔（一张不少、一张不多） |
| 13:11 | 终态复检 | 六张真单仍在；main.py mtime 12:29:39、App.tsx mtime 12:31:50 未变；health 200 v0.6.0 |

- pi 临时脚本：/tmp/pi-task08-edge.py 已删；/tmp/pi-task08-notice-demo.cjs 因清理命令被用户拦下**保留在 /tmp**（不在仓库、不进 git，Zoey 可自行查看或删除）。
- git 状态说明：复验进行中出现 `LEARNING_LOG.md` 的修改（12:42 时 git status 无此项、13:11 时有）——非 pi 所动（pi 全程对仓库文件零写入），应为 Zoey/Hermes 侧的并行记录。

---

## 五、结论一句话

**不能全过：后端三项（驳回亮内容/驳回全部/回归）全绿，但前端「确认后显示驳回提示」实测显示不出来（提示嵌在草稿区块里、确认成功区块就清空了）——建议先修 App.tsx 那约 3 行再提交。** 这与「前端提示已完成」的结论构成分歧，待 Zoey 裁决。
