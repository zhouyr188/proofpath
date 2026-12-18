# task-11 验收脚本（前端提交+评分页 · 代理口全链路 + 页面渲染检查）
#
# 用法：cd ~/Desktop/proofpath && backend/.venv/bin/python docs/task11-check.py
# 前提：8000 后端 + 5173 前端 dev 都在跑。真调 GLM 一次评分。全程自产自销。
# 注意：5173 只监听 IPv6，必须用 localhost 不能用 127.0.0.1（pi 在 task-07 报告的边角）。

import json
import subprocess
import urllib.error
import urllib.request
from pathlib import Path

BASE = "http://localhost:5173/api"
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
print("task-11 验收 · 前端提交+评分页 · 裁决官：Zoey")
print("=" * 60)

# ---------- 验收 1：代理口全链路（走前端 5173 口=页面等价路径） ----------
code, resp = call("POST", "/jd/1/tasks",
                  {"requirement_id": "R6", "title": "task-11验收任务", "description": "【背景】验前端链路。【做什么】交作业评分读回。【交付物】全绿。"},
                  note="建验收任务")
assert code == 200, f"建任务失败：{resp}"
T = resp["id"]
print(f"  ✓ 任务 {T} 建好")

code, resp = call("POST", f"/jd/1/tasks/{T}/submissions",
                  {"content": "def hello(): return \"hi\"  # 含英文引号的真实代码作业"},
                  note="交作业 S1（含引号——task-10b 修的必炸点再过一遍）")
assert code == 200 and resp["id"] == "S1", f"交作业失败：{resp}"
print(f"  ✓ 作业 S1 交了（含英文引号）")

code, resp = call("POST", f"/jd/1/tasks/{T}/submissions/S1/grade", None,
                  note="AI 评分（真调 GLM，等几秒）")
assert code == 200, f"评分失败：HTTP {code} {resp}"
assert 3 <= len(resp["rubric"]) <= 5, f"rubric 条数 {len(resp['rubric'])} 不在 3~5"
print(f"  ✓ 评分过：{resp['id']} 得分 {resp['total_score']}/{resp['max_total']}，rubric {len(resp['rubric'])} 条")

code, resp = call("POST", f"/jd/1/tasks/{T}/submissions/S1/grade", None, note="再评一次 → G2 追加")
assert code == 200 and resp["id"] == "G2", f"再评应 G2：{resp}"
print(f"  ✓ G2 追加成功")

code, resp = call("GET", f"/jd/1/tasks/{T}/submissions", note="读回：grades 应有 G1+G2")
ok = resp["count"] == 1 and len(resp["submissions"][0]["grades"]) == 2
print(f"  {'✓' if ok else '✗'} 读回 1 份作业、2 条评分（页面要展示的就是这份数据）")
assert ok

# ---------- 验收 2：清场（选A 对账） ----------
purged_expect = 1
code, resp = call("DELETE", f"/jd/1/tasks/{T}", note="删任务清场（选A 连带清作业）")
ok = code == 200 and resp.get("submissions_purged") == purged_expect
print(f"  {'✓' if ok else '✗'} 清场：删 {T}，作业柜清 {resp.get('submissions_purged')} 份")
assert ok
assert not (REPO / "data" / "submissions" / f"1-{T}.json").exists()

# ---------- 验收 3：页面渲染检查（涉页面显示必须真渲染——task-08 教训） ----------
# 口径说明：⑤ 区块主体在 activeTask !== null 条件内（没选任务不显示交作业框——设计正确），
# headless 未点选时只验无条件渲染的部分；条件内文案由 build 类型检查 + Zoey 亲手点验收（任务卡标准 3）。
dom = subprocess.run(
    ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
     "--headless=new", "--dump-dom", "http://localhost:5173/"],
    capture_output=True, text=True, timeout=60).stdout
checks = ["⑤ 交作业 + AI 评分", "先在上面④建一个任务，这里才能交作业"]
hits = [c for c in checks if c in dom]
print(f"  {'✓' if len(hits) == len(checks) else '✗'} 渲染检查 {len(hits)}/{len(checks)}：{hits}")
assert len(hits) == len(checks)

# ---------- 验收 4：build（再跑一遍确认） ----------
r = subprocess.run(["npm", "run", "build"], cwd=REPO / "frontend", capture_output=True, text=True, timeout=180)
print(f"  {'✓' if r.returncode == 0 else '✗'} npm run build exit {r.returncode}")
assert r.returncode == 0

print(f"\n{'=' * 60}")
print("全过。浏览器亲手点一遍（交作业→评分→看 rubric）留给 Zoey——那是她的验收活。")
