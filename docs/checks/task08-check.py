# task-08 验收脚本（confirm 驳回提示 · 条数+原因）
#
# 用法：cd ~/Desktop/proofpath && backend/.venv/bin/python docs/task08-check.py
# 前提：8000 主服务在跑（真调一次 GLM 做草稿，约 10~30 秒）
# 清场：跑完把测试确认单删掉（extract/confirm 产物落 data/jds/，测试用小号不碰 1 号真单）

import json
import urllib.error
from pathlib import Path
import urllib.request

BASE = "http://127.0.0.1:8000"
REPO_JD = str(Path(__file__).resolve().parent.parent.parent / "examples" / "jd-01.md")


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
print("task-08 验收 · confirm 驳回提示 · 裁决官：Zoey")
print("=" * 60)

code, resp = call("GET", "/health", note="心跳")
assert resp["ok"], "服务器没开"
print(f"  ✓ 活着 v{resp['version']}")

# 用 jd-01 原文开一个测试小号（不碰 1 号真单）
jd_text = open(REPO_JD, encoding="utf-8").read().split("## 原文", 1)[1].strip()
code, resp = call("POST", "/jd", {"text": jd_text}, note="开测试小号（跑完删确认单）")
test_id = resp["id"]
print(f"  ✓ 测试小号 {test_id}")

# ---------- 验收 1：驳回一条 → rejected_items 带条数+内容 ----------
code, resp = call("POST", f"/jd/{test_id}/extract", note="拆解（真调 GLM，等几秒）")
assert code == 200, f"拆解失败：{resp}"
reject_id = resp["items"][0]["id"]  # 驳回第一条草稿（哪个都行，看返回亮不亮）
code, resp = call("POST", f"/jd/{test_id}/confirm", {"rejected_ids": [reject_id]}, note=f"驳回 {reject_id} → 应亮出驳回了什么")
assert code == 200, f"确认失败：{resp}"
ri = resp.get("rejected_items")
ok1 = isinstance(ri, list) and len(ri) == resp["rejected"] == 1
ok2 = ok1 and ri[0].get("id") == reject_id and bool(ri[0].get("description", "").strip())
print(f"  {'✓' if ok1 else '✗'} rejected_items 条数=1（与 rejected 计数一致）")
print(f"  {'✓' if ok2 else '✗'} 亮出内容：{ri[0]['id']} - {ri[0]['description'][:40]}" if ok1 else "  ✗ 没亮内容")
assert ok1 and ok2

# ---------- 验收 2：一条不驳回 → 空列表（合法态） ----------
code, resp = call("POST", "/jd", {"text": "task-08 第二小号：测全保留"}, note="开第二个小号")
tid2 = resp["id"]
code, resp = call("POST", f"/jd/{tid2}/extract", note="拆解（等几秒）")
assert code == 200
code, resp = call("POST", f"/jd/{tid2}/confirm", {"rejected_ids": []}, note="一条不驳回 → rejected_items 应为空列表")
ok = code == 200 and resp.get("rejected_items") == [] and resp["rejected"] == 0
print(f"  {'✓' if ok else '✗'} 全保留合法：rejected_items={resp.get('rejected_items')}，kept={resp.get('kept')}")
assert ok

# ---------- 验收 3：读回一致（驳回的不在清单） ----------
code, resp = call("GET", f"/jd/{test_id}/requirements", note="读回测试小号清单")
ok = code == 200 and reject_id not in [it["id"] for it in resp["items"]]
print(f"  {'✓' if ok else '✗'} 读回一致：{reject_id} 不在清单（{len(resp['items'])} 条）")
assert ok

# ---------- 收尾心跳 + 清场提示 ----------
code, resp = call("GET", "/health", note="最后心跳")
print(f"  {'✓' if resp['ok'] else '✗'} 服务没崩（注意：两个测试确认单 {test_id}/{tid2} 需要手工删，脚本尾行自动删）")

import os
for i in (test_id, tid2):
    f = str(Path(__file__).resolve().parent.parent.parent / "data" / "jds" / f"{i}-requirements.json")
    if os.path.exists(f):
        os.remove(f)
        print(f"  ✓ 清场：删测试确认单 {i}-requirements.json")

print(f"\n{'=' * 60}")
print("三条全过。验收标准 4（前端提示）由浏览器/构建验证，标准 5 走 task04 回归。")
