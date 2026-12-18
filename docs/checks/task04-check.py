# task-04 验收脚本（W3 · 新分工：AI 出码，Zoey 验收）
#
# 用法：backend/.venv/bin/python docs/task04-check.py
# 前提：服务器开着（uvicorn main:app --reload，8000 端口）
# 验收标准对照 docs/task-04-tasks-api.md 第四节的 1~5 条
#
# 特性：自产自销——跑完把本次建的测试任务删干净，data/tasks/ 恢复原样，
#       所以可以反复跑。号牌机只发不回收：如果上次中途断掉留了残留，
#       号码会顺延（比如从 T3 开始），每一步的判定不受影响。
# 服务器重启过（内存 JD 柜清空）也不影响：jd-01 的确认单在磁盘上，接口认盘不认内存。

import json
import time
import urllib.error
import urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent
BASE = "http://127.0.0.1:8000"
JD_DIR = REPO / "data" / "jds"      # 磁盘确认单目录（判断某编号有没有确认过）
TASKS_DIR = REPO / "data" / "tasks"


def call(method, path, body=None, note=""):
    # 每一步都先打出等价 curl，你能看懂原生命令长什么样
    curl = f"curl -s -X {method} {BASE}{path}"
    if body is not None:
        curl += f" -H 'Content-Type: application/json' -d '{json.dumps(body, ensure_ascii=False)}'"
    print(f"\n$ {curl}    # {note}")
    req = urllib.request.Request(BASE + path, method=method)
    data = None
    if body is not None:
        data = json.dumps(body).encode()
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, data=data, timeout=90) as r:
            return r.status, json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode())


print("=" * 60)
print("task-04 验收 · 任务清单接口 · 裁决官：Zoey")
print("=" * 60)

# 0. 心跳（如果刚改过代码，uvicorn 热重载要几秒，多探几次）
resp = None
for _ in range(10):
    try:
        code, resp = call("GET", "/health", note="心跳")
        if code == 200:
            break
    except Exception:
        pass
    time.sleep(2)
assert resp and resp.get("ok"), "服务器没开！先去 backend 目录跑 .venv/bin/uvicorn main:app --reload"
print(f"  ✓ 活着 v{resp['version']}")

JD1 = 1  # jd-01：11-25 已确认的正式单（data/jds/1-requirements.json）

# ---------- 验收标准 1：对已确认的 jd-01 建任务（挂 R1、R6）----------
code, resp = call("POST", f"/jd/{JD1}/tasks",
                  {"requirement_id": "R1", "title": "拆解一个商业化 AI 产品的功能模块",
                   "description": "对应 R1：挑一个你用过的 AI 产品，列出核心功能并标注数据流向"},
                  note="建任务 1：挂在 R1 下")
assert code == 200, f"✗ 建任务 1 失败（RED 阶段看到 404 Not Found 是正常的——先看它失败）：HTTP {code} {resp}"
t1 = resp["id"]
assert t1.startswith("T"), f"号牌应该是 T 字母序：{t1}"
print(f"  ✓ 建成：{t1}（挂 R1）")

code, resp = call("POST", f"/jd/{JD1}/tasks",
                  {"requirement_id": "R6", "title": "用 Python 写一个能跑的业务接口",
                   "description": "对应 R6：FastAPI 小接口 + 一条异常路径"},
                  note="建任务 2：挂在 R6 下")
assert code == 200, f"建任务 2 失败：HTTP {code} {resp}"
t2 = resp["id"]
assert int(t2[1:]) > int(t1[1:]), f"第二张号牌应该比第一张大（自增）：{t1} → {t2}"
print(f"  ✓ 建成：{t2}（挂 R6）；号牌自增 {t1} → {t2}")

# ---------- 验收标准 2：GET 读回，含 requirement_id、title、创建时间 ----------
code, resp = call("GET", f"/jd/{JD1}/tasks", note="读回全部任务")
assert code == 200, f"读回失败：HTTP {code} {resp}"
ids_back = [t["id"] for t in resp["tasks"]]
assert t1 in ids_back and t2 in ids_back, f"刚建的两条没都读回来：{ids_back}"
for t in resp["tasks"]:
    assert t.get("requirement_id") and t.get("title") and t.get("created_at"), f"字段不全：{t}"
print(f"  ✓ 读回 {resp['count']} 条，两条都在；requirement_id / title / created_at 齐全")

# ---------- 验收标准 3：没确认过要求的 JD 建任务 → 404 防跳环 ----------
code, resp = call("POST", "/jd", {"text": "防跳环小号JD：只用来测「没确认要求就不许建任务」"}, note="开小号JD")
# 服务器重启后内存号牌机归零，头几个号可能撞上磁盘里的旧确认单——跳过有确认单的编号
# （task-05 后 JD 进了 SQLite 主库，重启不再失忆；这行跳号逻辑继续防「撞磁盘旧确认单」）
while (JD_DIR / f"{resp['id']}-requirements.json").exists():
    code, resp = call("POST", "/jd", {"text": "占位小号：上一个编号磁盘上有旧确认单，换下一个"}, note="再开一个")
raw_id = resp["id"]
print(f"  ✓ 小号 JD 编号 {raw_id}（主库里、磁盘上没确认单）")

code, resp = call("POST", f"/jd/{raw_id}/tasks",
                  {"requirement_id": "R1", "title": "跳环测试任务"},
                  note="没确认就建任务 → 应被拦")
ok404 = code == 404 and "确认" in resp.get("detail", "")
print(f"  {'✓' if ok404 else '✗'} 防跳环：HTTP {code} —— {resp.get('detail', '')}")
assert ok404

# ---------- 验收标准 4：删 T1 → 只剩 T2；GET /jd/999/tasks → 404 ----------
code, resp = call("DELETE", f"/jd/{JD1}/tasks/{t1}", note=f"删掉错建的 {t1}")
assert code == 200 and resp.get("ok"), f"删除失败：HTTP {code} {resp}"
print(f"  ✓ 删掉 {t1}，还剩 {resp['remaining']} 条")

code, resp = call("GET", f"/jd/{JD1}/tasks", note="删后再读回")
ids_after = [t["id"] for t in resp["tasks"]]
ok_gone = t1 not in ids_after and t2 in ids_after
print(f"  {'✓' if ok_gone else '✗'} 读回 {ids_after}（{t1} 没了，{t2} 还在）")
assert ok_gone

code, resp = call("GET", "/jd/999/tasks", note="不存在的 JD 读任务")
print(f"  {'✓' if code == 404 else '✗'} 999 号：HTTP {code} —— {resp.get('detail', '')}")
assert code == 404

# ---------- 验收标准 5：挂不存在的要求编号 → 400 列出可用编号 ----------
# R5 是 Zoey 11-25 验收时亲手驳回的那条——驳回过的要求同样不许挂任务
code, resp = call("POST", f"/jd/{JD1}/tasks",
                  {"requirement_id": "R5", "title": "试试挂在被驳回的要求上"},
                  note="挂 R5（被驳回过）→ 400 列可用编号")
ok400 = code == 400 and "可用编号" in resp.get("detail", "")
print(f"  {'✓' if ok400 else '✗'} 防手滑：HTTP {code} —— {resp.get('detail', '')[:80]}")
assert ok400

# ---------- 清场（自产自销）+ 最后心跳 ----------
code, resp = call("DELETE", f"/jd/{JD1}/tasks/{t2}", note=f"清场：删 {t2}")
assert code == 200, f"清场失败：HTTP {code} {resp}"
f = TASKS_DIR / f"{JD1}-tasks.json"
if f.exists() and not json.loads(f.read_text(encoding="utf-8"))["tasks"]:
    f.unlink()  # 柜子空了整个撤走——下次跑又从 T1 开始发号
    print(f"  ✓ 清场完成：{f.relative_to(REPO)} 已移除（测试数据自产自销）")
else:
    print(f"  ✓ 清场完成：只删了本次建的测试任务")

code, resp = call("GET", "/health", note="最后再探一口气")
print(f"  {'✓' if resp['ok'] else '✗'} 服务全程没崩：{resp['ok']}")
assert resp["ok"]

print(f"\n{'=' * 60}")
print("五条验收标准全过。下一步：Zoey 拍板两个裁决点 → git 三件套收官。")
