# task-10 验收脚本（AI 评分 · rubric 亮牌 + 引用原文 + 反复评追加）
#
# 用法：cd ~/Desktop/proofpath && backend/.venv/bin/python docs/task10-check.py
# 前提：8000 主服务在跑。真调 GLM 两次评分（每次约 5~20 秒）。全程自产自销。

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
print("task-10 验收 · AI 评分 · 裁决官：Zoey")
print("=" * 60)

code, resp = call("GET", "/health", note="心跳")
assert resp["ok"], "服务器没开"
assert resp["version"] >= "0.8.0", f"版本应 ≥0.8.0（task-10 起有评分接口），实际 {resp['version']}"
print(f"  ✓ 活着 v{resp['version']}")

JD1 = 1

# ---------- 验收 1：真作业 → 评分 200，rubric/引用/总分 ----------
code, resp = call("POST", f"/jd/{JD1}/tasks",
                  {"requirement_id": "R6", "title": "task-10验收：写一个 /hello 接口",
                   "description": "【背景】练 FastAPI 路由。【做什么】写 GET /hello 返回 JSON；写测试；处理空参。【交付物】代码、测试输出、README。"},
                  note="建验收任务")
assert code == 200, f"建任务失败：{resp}"
T1 = resp["id"]
print(f"  ✓ 任务 {T1} 建好")

code, resp = call("POST", f"/jd/{JD1}/tasks/{T1}/submissions",
                  {"content": "from fastapi import FastAPI\napp = FastAPI()\n\n@app.get('/hello')\ndef hello(name: str = 'world'):\n    return {'msg': f'hello {name}'}\n\n测试：curl /hello → {\"msg\":\"hello world\"} 200 OK；curl /hello?name=Zoey → {\"msg\":\"hello Zoey\"}。没写 README。"},
                  note="交一份真作业")
assert code == 200, f"交作业失败：{resp}"
S1 = resp["id"]
print(f"  ✓ 作业 {S1} 交了")

code, resp = call("POST", f"/jd/{JD1}/tasks/{T1}/submissions/{S1}/grade", None,
                  note="评分（真调 GLM，等几秒）")
assert code == 200, f"评分失败：HTTP {code} {resp}"
rubric = resp["rubric"]
ok1 = isinstance(rubric, list) and 3 <= len(rubric) <= 5
ok2 = all("criterion" in c and "score" in c and "comment" in c and "max_score" in c for c in rubric)
scores_sum = sum(c["score"] for c in rubric)
ok3 = resp["total_score"] == scores_sum
quoted = sum(1 for c in rubric if "「" in c["comment"])
ok4 = quoted >= 2  # 至少两条评语引用了原文
print(f"  {'✓' if ok1 else '✗'} rubric {len(rubric)} 条（3~5）" if ok1 else "  ✗ rubric 条数不对")
print(f"  {'✓' if ok2 else '✗'} 每条字段齐（标准/满分/得分/评语）")
print(f"  {'✓' if ok3 else '✗'} 总分={resp['total_score']}={scores_sum}（各条之和）")
print(f"  {'✓' if ok4 else '✗'} {quoted}/{len(rubric)} 条评语引用了原文")
print(f"  ---- 总评：{resp['summary']}")
print(f"  ---- 得分：{resp['total_score']}/{resp['max_total']}")
assert ok1 and ok2 and ok3 and ok4

# ---------- 验收 2：同一作业再评 → G2 追加不覆盖 ----------
code, resp = call("POST", f"/jd/{JD1}/tasks/{T1}/submissions/{S1}/grade", None,
                  note="再评一次 → G2")
assert code == 200 and resp["id"] == "G2", f"第二次评分应 G2：{resp}"
code, resp = call("GET", f"/jd/{JD1}/tasks/{T1}/submissions", note="读回：两条评分都在")
subs = resp["submissions"]
ok = subs[0]["id"] == S1 and len(subs[0].get("grades", [])) == 2
print(f"  {'✓' if ok else '✗'} G1+G2 都在提交条目里（追加不覆盖）")
assert ok

# ---------- 验收 3：防跳环 ----------
code, resp = call("POST", f"/jd/{JD1}/tasks/{T1}/submissions/S99/grade", None,
                  note="S99 不存在 → 404 列现有提交")
ok = code == 404 and S1 in resp.get("detail", "")
print(f"  {'✓' if ok else '✗'} 防跳环：HTTP {code} —— {resp.get('detail', '')[:50]}")
assert ok

# ---------- 验收 4：故意交一句话烂作业 → 低分照常返回 ----------
code, resp = call("POST", f"/jd/{JD1}/tasks/{T1}/submissions",
                  {"content": "我做完了。"}, note="交烂作业")
assert code == 200
S2 = resp["id"]
code, resp = call("POST", f"/jd/{JD1}/tasks/{T1}/submissions/{S2}/grade", None,
                  note="烂作业评分 → 低分但不崩")
ok = code == 200 and resp["total_score"] is not None and resp["total_score"] < 5
print(f"  {'✓' if ok else '✗'} 烂作业如实低分：{resp['total_score']}/{resp['max_total']}，没崩没拒")
assert ok

# ---------- 验收 5：选A 生效——删任务连带删作业柜 ----------
sub_file = REPO / "data" / "submissions" / f"{JD1}-{T1}.json"
assert sub_file.exists(), "作业柜应该在（刚才交了两份）"
code, resp = call("DELETE", f"/jd/{JD1}/tasks/{T1}", note=f"删任务 {T1}（选A）")
ok = code == 200 and resp.get("submissions_purged") == 2 and not sub_file.exists()
print(f"  {'✓' if ok else '✗'} 选A 生效：删任务连带清了 {resp.get('submissions_purged')} 份作业，柜文件已删")
assert ok

code, resp = call("GET", "/health", note="最后心跳")
print(f"  {'✓' if resp['ok'] else '✗'} 服务全程没崩")
assert resp["ok"]

print(f"\n{'=' * 60}")
print("五条全过。评分质量（rubric 是否公道、引用是否贴切）由 Zoey 亲眼看输出裁决。")
