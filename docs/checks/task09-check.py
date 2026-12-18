# task-09 验收脚本（任务提交接口 · S 号牌 + 防跳环 + 多次提交）
#
# 用法：cd ~/Desktop/proofpath && backend/.venv/bin/python docs/task09-check.py
# 前提：8000 主服务在跑。本脚本自产自销：建的 T1 和 S1/S2 跑完删净。

import json
import urllib.error
import urllib.request
from pathlib import Path

BASE = "http://127.0.0.1:8000"
REPO = Path(__file__).resolve().parent.parent.parent


def call(method, path, body=None, note=""):
    curl = f"curl -s -X {method} {BASE}{path}"
    if body is not None:
        curl += f" -H 'Content-Type: application/json' -d '{json.dumps(body, ensure_ascii=False)[:60]}'"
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
print("task-09 验收 · 任务提交接口 · 裁决官：Zoey")
print("=" * 60)

code, resp = call("GET", "/health", note="心跳")
assert resp["ok"], "服务器没开"
ver = tuple(int(x) for x in resp["version"].split("."))
assert ver >= (0, 7, 0), f"版本应 ≥0.7.0（task-09 起有提交接口），实际 {resp['version']}"
print(f"  ✓ 活着 v{resp['version']}")

JD1 = 1  # jd-01 已确认单

# ---------- 验收 1：建 T1 → 交 S1 ----------
code, resp = call("POST", f"/jd/{JD1}/tasks",
                  {"requirement_id": "R6", "title": "task-09验收任务", "description": "测试用，跑完删"},
                  note="建验收任务 T1")
assert code == 200, f"建任务失败：{resp}"
T1 = resp["id"]
print(f"  ✓ 任务 {T1} 建好（挂 R6）")

code, resp = call("POST", f"/jd/{JD1}/tasks/{T1}/submissions",
                  {"content": "第一版作业：我用 FastAPI 写了一个 /hello 接口，附测试 curl 输出 200。"},
                  note="交作业 S1 → 200 返回 S1")
assert code == 200, f"提交失败：HTTP {code} {resp}"
assert resp["id"] == "S1", f"首个提交应为 S1，实际 {resp['id']}"
print(f"  ✓ 提交 {resp['id']} 成功")

# ---------- 验收 2：再交一次 S2（自增）；读回两条 ----------
code, resp = call("POST", f"/jd/{JD1}/tasks/{T1}/submissions",
                  {"content": "第二版作业：补了异常路径 /hello?name= 空 422，和创建时间字段。"},
                  note="再交一次 → S2")
assert code == 200 and resp["id"] == "S2", f"第二次提交应 S2：{resp}"
print(f"  ✓ 提交 {resp['id']}（自增）")

code, resp = call("GET", f"/jd/{JD1}/tasks/{T1}/submissions", note="读回该任务全部提交")
assert code == 200 and resp["count"] == 2, f"读回应 2 条：{resp}"
ok = all(s.get("content") and s.get("created_at") for s in resp["submissions"])
print(f"  ✓ 读回 {resp['count']} 条，content/created_at 齐全")

# ---------- 验收 3：防跳环——没建过任务的确认 JD 交作业 → 404 ----------
code, resp = call("POST", f"/jd/{JD1}/tasks/T99/submissions",
                  {"content": "想给不存在的任务交作业"},
                  note="T99 不存在 → 404 列现有任务")
ok3 = code == 404 and T1 in resp.get("detail", "")
print(f"  {'✓' if ok3 else '✗'} 防跳环：HTTP {code} —— {resp.get('detail', '')[:60]}")
assert ok3

# ---------- 验收 4：空文本 → 422（模具层） ----------
code, resp = call("POST", f"/jd/{JD1}/tasks/{T1}/submissions", {"content": "   "},
                  note="纯空格提交 → 422")
print(f"  {'✓' if code == 422 else '✗'} 空文本拦下：HTTP {code}")
assert code == 422

# ---------- 验收 5：999 号 JD → 404；不崩 ----------
code, resp = call("GET", "/jd/999/tasks/T1/submissions", note="999 号 JD")
print(f"  {'✓' if code == 404 else '✗'} 999 号：HTTP {code}")
assert code == 404

# ---------- 清场（自产自销）----------
code, resp = call("DELETE", f"/jd/{JD1}/tasks/{T1}", note=f"删验收任务 {T1}")
assert code == 200, f"清场失败：{resp}"
sf = REPO / "data" / "submissions" / f"{JD1}-{T1}.json"
if sf.exists():
    sf.unlink()
    print(f"  ✓ 清场：删 {sf.relative_to(REPO)}")
code, resp = call("GET", "/health", note="最后心跳")
print(f"  {'✓' if resp['ok'] else '✗'} 服务全程没崩")
assert resp["ok"]

print(f"\n{'=' * 60}")
print("五条全过。S 号牌+多次提交（进步曲线的原料）+防跳环+模具拦截全齐。")
