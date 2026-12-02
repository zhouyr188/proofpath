# 12-02 git 内容包（Zoey 亲手三件套用 · 照抄即可）

> 场景：今天三张卡（task-04/05/06）的活全干完了，全部未提交。下面是提交方案。
> 建议**分两笔**：一笔收 W3（task-04），一笔收 W4 提前场（05+06+前端）——账目干净，回看历史不费劲。
> 命令都在 ~/Desktop/proofpath 目录下敲。

## 第一笔：W3 收官（task-04）

```bash
git add backend/main.py docs/task04-check.py docs/task-04-tasks-api.md docs/pi-acceptance-task04.md docs/pi-report-task04.md DECISIONS.md
git commit -m "W3: task-04任务增删读三接口+防跳环+防手滑, RED→GREEN五绿, pi复验六绿; D-015/016/017"
```

⚠️ 注意：第一笔 add 完**先别急着 commit**——backend/main.py 里现在同时含有 task-04 和 task-05 的改动（main.py 是同一个文件，git 没法把一个文件的不同部分分开提交，除非用 git add -p 切块）。

所以更简单的方案是**一笔打包**（推荐，考试月省脑力）：

## 一笔打包方案（推荐）

```bash
git add .
git commit -m "W3收官+W4提前场+提速第一卡: task-04任务增删读/task-05 SQLite治失忆/task-06最薄前端/task-07 AI起草任务卡(纯建议), 四卡齐进, 双绿验收, D-015~019"
git push
```

## 提交词备选（嫌长可用短的）

```bash
git commit -m "W3+W4+提速第一卡: task-04/05/06/07四卡齐进(任务增删读/SQLite治失忆/最薄前端/AI起草任务卡), 双绿验收, D-015~019"
```

## 提交前扫一眼 diff（合同第 12 条）

```bash
git diff --stat          # 改了哪些文件、各多少行
git diff backend/main.py # 想细看再扫（+203 行里 task-04 占 88 行、task-05 占余下）
```

## 本次进 git 的内容清单（17 项）

**改的（5）**：
- backend/main.py——task-04 任务三接口 + task-05 SQLite 换库 + task-07 AI 起草接口（0.2.0→0.5.0）
- DECISIONS.md——D-015/016/017（task-04 三笔）+ D-018（纯建议接口不做草稿柜）+ D-019（JD 不设删除接口、测试小号留库）
- docs/task-04-tasks-api.md——两裁决点定案
- LEARNING_LOG.md——12-02 三场条目（task-04 整稿 + W4 提前场 + task-07 晚场）
- PROJECT_STATUS.md——12-02 三条状态

**新增（12）**：
- docs/task04-check.py / task05-check.py / task07-check.py——三张卡的验收脚本（可反复跑）
- docs/task-05-sqlite.md / task-06-thin-frontend.md / task-07-task-draft.md——三卡任务卡
- docs/pi-acceptance-task04/05/07.md——pi 交办词三份
- docs/pi-report-task04.md / pi-report-task05.md / pi-report-task07.md——pi 复验报告三份（六绿/八绿/五绿，均无分歧）
- docs/git-pack-1202.md——本文件（git 内容包）
- frontend/——最薄前端 + AI 起草按钮（React+TS+Vite；node_modules 不进 git）

**不进 git（.gitignore 已拦）**：data/（数据库 proofpath.db、确认单、任务柜）、backend/.env（钥匙）、node_modules/、dist/

## 提交后

```bash
git push
git log --oneline -3   # 看一眼，新提交应在最上
```

## 下次她主场 10 分钟清单（考完六级后）

1. 浏览器开 http://localhost:5173 亲手点一遍全流程（真·验收：AI 拆解 10~30 秒要等）
2. 翻看 docs/pi-report-task05.md（pi 复验报告）
3. 三问自测（见学习日志 12-02 条目）
4. 有想法加进「想法清单」（提速方案要按它排优先级）
