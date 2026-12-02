# task-07 验收脚本（AI 起草任务卡 · 纯建议接口）
#
# 用法：cd ~/Desktop/proofpath && backend/.venv/bin/python docs/task07-check.py
# 前提：8000 主服务在跑（真调 GLM，一条起草约 5~20 秒）
# 本接口零副作用：不落盘、不发号——这脚本跑多少遍都不留垃圾。

import json
import urllib.error
import urllib.request

BASE = "http://127.0.0.1:8000"


def call(method, path, body=None, note=""):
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
print("task-07 验收 · AI 起草任务卡 · 裁决官：Zoey")
print("=" * 60)

code, resp = call("GET", "/health", note="心跳")
assert resp["ok"], "服务器没开"
print(f"  ✓ 活着 v{resp['version']}")

JD1 = 1  # jd-01：已确认单（R6 在、R5 被 Zoey 驳回过）

# ---------- 验收 1：起草 R6 的任务卡（真调 GLM）----------
code, resp = call("POST", f"/jd/{JD1}/task-draft", {"requirement_id": "R6"}, note="起草 R6（真调 GLM，等几秒）")
assert code == 200, f"起草失败：HTTP {code} {resp}"
title, desc = resp["title"], resp["description"]
ok1 = bool(title.strip()) and len(title) <= 60
ok2 = all(k in desc for k in ("【背景】", "【做什么】", "【交付物】"))
print(f"  {'✓' if ok1 else '✗'} 标题（{len(title)}字）：{title}")
print(f"  {'✓' if ok2 else '✗'} 描述三段齐：背景/做什么/交付物")
print(f"  ---- 建议全文（Zoey 看这条想不想用）----")
print(f"  {desc}")
print(f"  ------------------------------------------")
assert ok1 and ok2

# ---------- 验收 2：对被驳回的 R5 起草 → 400 列可用编号 ----------
code, resp = call("POST", f"/jd/{JD1}/task-draft", {"requirement_id": "R5"}, note="起草 R5（被驳回过）→ 400")
ok = code == 400 and "可用编号" in resp.get("detail", "")
print(f"  {'✓' if ok else '✗'} 防手滑：HTTP {code} —— {resp.get('detail', '')[:60]}")
assert ok

# ---------- 验收 3：未确认的 JD 起草 → 404 防跳环 ----------
code, resp = call("POST", "/jd", {"text": "task-07 防跳环小号：没确认过要求"}, note="开小号 JD")
raw_id = resp["id"]
code, resp = call("POST", f"/jd/{raw_id}/task-draft", {"requirement_id": "R1"}, note="没确认就起草 → 404")
ok = code == 404 and "确认" in resp.get("detail", "")
print(f"  {'✓' if ok else '✗'} 防跳环：HTTP {code} —— {resp.get('detail', '')}")
assert ok

# ---------- 验收 4：零副作用核对（起草不落盘、不发号）----------
code, resp = call("GET", f"/jd/{JD1}/tasks", note="起草完读任务柜")
ok = resp["count"] == 0
print(f"  {'✓' if ok else '✗'} 零副作用：起草不建任务，柜里还是 {resp['count']} 条")
assert ok

code, resp = call("GET", "/health", note="最后心跳")
print(f"  {'✓' if resp['ok'] else '✗'} 服务全程没崩")
assert resp["ok"]

print(f"\n{'=' * 60}")
print("四条全过。建议质量那条（验收标准4）由 Zoey 亲眼看上面全文裁决。")
