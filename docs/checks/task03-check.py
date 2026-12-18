# task-03 验收脚本（Zoey 主场专用 · 新分工模式：AI 出稿，你验收+裁决）
#
# 用法（两轮跑法，不用改文件）：
#   第一轮：backend/.venv/bin/python docs/checks/task03-check.py      → 打出草稿，你读，挑出要驳回的编号
#   第二轮：backend/.venv/bin/python docs/checks/task03-check.py R2   → 裁决编号当参数带上，走完整确认+读回+异常验收
#
# 前提：服务器开着（uvicorn main:app --reload，8000 端口）
# 启动：cd ~/Desktop/proofpath && backend/.venv/bin/python docs/checks/task03-check.py

import json
import sys
import urllib.error
import urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent
BASE = "http://127.0.0.1:8000"

# ★ 你的裁决：跑的时候当参数带上（第一轮不带，先看草稿）
REJECT = sys.argv[1] if len(sys.argv) > 1 else ""


def call(method, path, body=None, note=""):
    # 每一步都先打出等价的 curl 命令，你能看懂原生命令长什么样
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
print("task-03 验收 · 裁决官：Zoey")
print("=" * 60)

# 0. 服务器活着吗
code, resp = call("GET", "/health", note="心跳")
assert code == 200, "服务器没开！先去 backend 目录跑 .venv/bin/uvicorn main:app --reload"
print(f"  ✓ 活着 v{resp['version']}")

# 1. 提交 jd-01 原文（等价验收标准 1 的前置）
jd_text = (REPO / "examples" / "jd-01.md").read_text(encoding="utf-8").split("## 原文", 1)[1].strip()
code, resp = call("POST", "/jd", {"text": jd_text}, note="JD 入库")
jd_id = resp["id"]
print(f"  ✓ 入库成功，编号 {jd_id}")

# 2. 触发 AI 拆解（真调 GLM，约 10~20 秒）
code, resp = call("POST", f"/jd/{jd_id}/extract", note="AI 起草拆解（草稿态）")
assert code == 200, f"拆解失败：{resp}"
print(f"  ✓ AI 起草完成，共 {resp['count']} 条草稿：\n")
print(f"  {'编号':<5}{'依据核对':<10}{'要求描述'}")
print(f"  {'-' * 70}")
for it in resp["items"]:
    mark = "✓原文找到" if it["evidence_found"] else "✗对不上!"
    print(f"  {it['id']:<6}{mark:<10}{it['description'][:38]}")
print(f"\n  ⚠ 注意：evidence_found 是机器逐字比对（忽略换行），✗ 的必是编造；")
print(f"    ✓ 的也不一定该留——描述概括得对不对，裁决权在你（D-012）。")

if not REJECT:
    print(f"\n{'=' * 60}")
    print(f"第一轮到此为止。看上面的草稿，挑出要驳回的编号，")
    print(f"然后带编号重跑一遍即可，例如：")
    print(f"  backend/.venv/bin/python docs/checks/task03-check.py R2")
    sys.exit(0)

# 3. 确认（验收标准 2：驳回你裁决为「编的/不要」的那条）
code, resp = call("POST", f"/jd/{jd_id}/confirm", {"rejected_ids": [REJECT]}, note="你裁决：驳回+其余转正")
assert code == 200, f"确认失败：{resp}"
print(f"  ✓ 确认完成：转正 {resp['kept']} 条，驳回 {resp['rejected']} 条")

# 4. 读回（验收标准 3：读回与确认时勾选一致）
code, resp = call("GET", f"/jd/{jd_id}/requirements", note="读回正式清单")
ids = [it["id"] for it in resp["items"]]
ok = REJECT not in ids and len(ids) == resp["kept"]
print(f"  {'✓' if ok else '✗'} 读回 {len(ids)} 条；{REJECT} 已被拦在外面：{REJECT not in ids}")

# 5. 未确认的 JD 读 requirements → 应说「未确认」而不是给草稿
code, resp = call("POST", "/jd", {"text": "这是个小号JD，只用来测未确认状态"})
code, resp = call("GET", f"/jd/{resp['id']}/requirements", note="未确认就读 → 应报「尚未确认」")
print(f"  {'✓' if code == 404 else '✗'} 未确认拦截：HTTP {code} —— {resp.get('detail', '')[:40]}")

# 6. 异常（验收标准 4：不存在的编号 404，服务不崩）
code, resp = call("POST", "/jd/999/extract", note="不存在的JD编号")
print(f"  {'✓' if code == 404 else '✗'} 拆999号：HTTP {code} —— {resp.get('detail', '')}")
code, resp = call("GET", "/health", note="最后再探一口气")
print(f"  {'✓' if resp['ok'] else '✗'} 服务全程没崩：{resp['ok']}")

print(f"\n{'=' * 60}")
print(f"验收跑完。全 ✓ 就可以三件套收官了（git 亲手敲）。")
