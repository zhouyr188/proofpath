# task-12 验收脚本（进步曲线 · 最新评分定稿 + 相邻涨跌）
#
# 用法：cd ~/Desktop/proofpath && backend/.venv/bin/python docs/task12-check.py
# 前提：8000 主服务在跑（真调 GLM 两次评分）。自产自销：跑完删任务（选A 连带清柜）。

import json
import urllib.error
import urllib.request
from pathlib import Path

BASE = "http://127.0.0.1:8000"
REPO = Path(__file__).resolve().parent.parent.parent


def call(method, path, body=None, note=""):
    curl = f"curl -s -X {method} {BASE}{path}"
    if body is not None:
        curl += f" -H 'Content-Type: application/json' -d '{json.dumps(body, ensure_ascii=False)[:50]}'"
    print(f"\n$ {curl}    # {note}")
    req = urllib.request.Request(BASE + path, method=method)
    data = None
    if body is not None:
        data = json.dumps(body).encode()
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, data=data, timeout=120) as r:
            return r.status, json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode())


print("=" * 60)
print("task-12 验收 · 进步曲线 · 裁决官：Zoey")
print("=" * 60)

code, resp = call("GET", "/health", note="心跳")
assert resp["ok"] and resp["version"] >= "0.9.0", f"版本应 ≥0.9.0：{resp}"
print(f"  ✓ 活着 v{resp['version']}")

# ---------- 验收 1：两份作业（糙→好）→ 轨迹两点带涨跌 ----------
code, resp = call("POST", "/jd/1/tasks",
                  {"requirement_id": "R6", "title": "task-12验收：hello 接口",
                   "description": "【背景】练接口。【做什么】写 GET /hello 返回 JSON；处理空参。【交付物】代码、测试输出。"},
                  note="建验收任务")
T = resp["id"]
print(f"  ✓ 任务 {T} 建好")

call("POST", f"/jd/1/tasks/{T}/submissions", {"content": "def hello(): pass"}, note="交糙作业 S1")
code, g1 = call("POST", f"/jd/1/tasks/{T}/submissions/S1/grade", None, note="评 S1")
assert code == 200, f"S1 评分失败：{g1}"

call("POST", f"/jd/1/tasks/{T}/submissions",
     {"content": "from fastapi import FastAPI\napp = FastAPI()\n@app.get('/hello')\ndef hello(name: str = 'world'):\n    return {'msg': f'hello {name}'}\n测试：curl /hello → 200。"},
     note="交好作业 S2")
code, g2 = call("POST", f"/jd/1/tasks/{T}/submissions/S2/grade", None, note="评 S2")
assert code == 200, f"S2 评分失败：{g2}"

code, resp = call("GET", f"/jd/1/tasks/{T}/progress", note="进步轨迹：两点+涨跌")
pts = resp["points"]
ok = resp["count"] == 2 and pts[0]["sub_id"] == "S1" and pts[1]["sub_id"] == "S2"
print(f"  {'✓' if ok else '✗'} 轨迹两点、S1→S2 按时间排")
assert ok
ok = "diff_label" in pts[1] and pts[0].get("diff_label") is None
print(f"  {'✓' if ok else '✗'} 涨跌只在相邻间：S2 {pts[1].get('diff_label')}，S1 无标记")
assert ok
print(f"  ---- 轨迹：S1 {pts[0]['total_score']}/{pts[0]['max_total']} → S2 {pts[1]['total_score']}/{pts[1]['max_total']} {pts[1].get('diff_label','')}")

# ---------- 验收 2：同一作业评两次（G1/G2）→ 轨迹取 G2 定稿 ----------
code, resp = call("POST", f"/jd/1/tasks/{T}/submissions/S1/grade", None, note="S1 再评一次 → G2")
assert code == 200 and resp["id"] == "G2", f"再评应 G2：{resp}"
code, resp = call("GET", f"/jd/1/tasks/{T}/progress", note="轨迹应取 S1 的 G2 定稿分")
s1_pt = next(p for p in resp["points"] if p["sub_id"] == "S1")
code, resp2 = call("GET", f"/jd/1/tasks/{T}/submissions", note="读回：G1 仍留底")
s1_grades = next(s["grades"] for s in resp2["submissions"] if s["id"] == "S1")
ok = s1_pt["graded_at"] == s1_grades[-1]["graded_at"] and len(s1_grades) == 2
print(f"  {'✓' if ok else '✗'} 定稿=最新 G2（{s1_pt['graded_at']}），G1 仍留底可读回（grades {len(s1_grades)} 条）")
assert ok

# ---------- 验收 3：单点轨迹（删 S2 前先看单提交任务） ----------
code, resp = call("POST", "/jd/1/tasks", {"requirement_id": "R6", "title": "单点任务", "description": "【背景】x。【做什么】y。【交付物】z。"}, note="建第二个任务 T2")
T2 = resp["id"]
call("POST", f"/jd/1/tasks/{T2}/submissions", {"content": "随手交一份"}, note="只交一份")
code, g = call("POST", f"/jd/1/tasks/{T2}/submissions/S1/grade", None, note="评它")
assert code == 200, f"T2 评分失败（脚本防呆：评分挂了就不该往下走）：{g}"  # 修内断言——评分失败当场报错
code, resp = call("GET", f"/jd/1/tasks/{T2}/progress", note="单点轨迹：无涨跌")
ok = resp["count"] == 1 and "diff_label" not in resp["points"][0]
print(f"  {'✓' if ok else '✗'} 单点：count=1、无涨跌字段")
assert ok

# ---------- 验收 4：防跳环 ----------
code, resp = call("GET", f"/jd/1/tasks/T99/progress", note="T99 → 404 列现有")
ok = code == 404 and "现有任务" in resp.get("detail", "")
print(f"  {'✓' if ok else '✗'} 防跳环：HTTP {code}")
assert ok

# ---------- 清场 ----------
for t in (T, T2):
    code, resp = call("DELETE", f"/jd/1/tasks/{t}", note=f"删 {t}")
    assert code == 200
print(f"  ✓ 清场：{T}（含 2 份作业+3 次评分）、{T2}（1 份）连柜全清")
code, resp = call("GET", "/health", note="最后心跳")
print(f"  {'✓' if resp['ok'] else '✗'} 服务没崩")
assert resp["ok"]

print(f"\n{'=' * 60}")
print("五条全过。轨迹质量（涨跌对不对得上作业真实差距）由 Zoey 看着上面那条 S1→S2 裁决。")
