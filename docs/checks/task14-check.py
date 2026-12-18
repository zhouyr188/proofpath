# -*- coding: utf-8 -*-
"""task-14 验收脚本：证据卡前端按钮（代理口全链路 + headless 渲染 + build）。
用法：cd ~/Desktop/proofpath && python3 docs/task14-check.py
前提：8000 后端 + 5173 前端 dev 都在跑；评分环节真调 GLM。
5173 只监听 IPv6——经代理必须用 localhost，不能用 127.0.0.1（pi task-07 报告的边角）。
"""
import json
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

BACK = "http://127.0.0.1:8000"      # 后端直连口（造数据）
FRONT = "http://localhost:5173/api"  # 前端代理口（验证 vite 代理放行新路由）

REPO = str(Path(__file__).resolve().parent.parent.parent)


def call(base, method, path, body=None):
    req = urllib.request.Request(base + path, method=method)
    data = None
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, data=data, timeout=90) as r:
            return r.status, json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read().decode("utf-8"))
        except Exception:
            return e.code, {}


def main():
    print("=" * 60)
    print("task-14 证据卡前端按钮验收（真跑 · 代理口全链路 + 渲染）")
    print("=" * 60)

    # ---------- 0：两口气都活着 ----------
    code, resp = call(BACK, "GET", "/health")
    assert code == 200 and resp.get("ok"), f"后端没起？{code}"
    assert resp["version"] >= "0.9.1", f"版本应 ≥0.9.1：{resp}"
    print(f"  ✓ 后端活着 v{resp['version']}")
    try:
        with urllib.request.urlopen(FRONT + "/health", timeout=10) as r:
            assert r.status == 200
    except Exception as e:
        print(f"  ✗ 前端 5173 没起（先 cd frontend && npm run dev）：{e}")
        sys.exit(1)
    print("  ✓ 前端 5173 活着（代理口通）")

    # ---------- 1：小号数据全链路（后端直连口造，前端代理口读卡） ----------
    code, resp = call(BACK, "POST", "/jd", {"text": "证据卡前端验收：AI应用岗，会Python，能写测试用例。"})
    assert code == 200, f"建JD失败 {code}"
    JD = resp["id"]
    print(f"  ✓ 小号 JD：{JD} 号")

    code, resp = 0, {}
    for attempt in range(3):  # extract 是后端单发无重试的薄弱点，GLM 手滑时脚本自己兜
        code, resp = call(BACK, "POST", f"/jd/{JD}/extract")
        if code == 200:
            break
        print(f"    …拆解 {code}（GLM 手滑），第 {attempt + 1} 发重试")
        time.sleep(3)
    assert code == 200, f"拆解失败 {code}: {resp}"
    code, resp = call(BACK, "POST", f"/jd/{JD}/confirm", {"rejected_ids": []})
    assert code == 200 and resp.get("kept", 0) >= 1, f"确认失败 {code}: {resp}"
    print(f"  ✓ 要求确认：{resp.get('kept')} 条转正")

    code, resp = call(BACK, "POST", f"/jd/{JD}/tasks", {
        "requirement_id": "R1", "title": "证据卡前端验收任务",
        "description": "【背景】验收。【做什么】写 GET /ping。【交付物】代码。"})
    assert code == 200, f"建任务失败 {code}: {resp}"
    T = resp["id"]

    for content in ("def ping(): pass",
                    "from fastapi import FastAPI\napp = FastAPI()\n@app.get('/ping')\ndef ping():\n    return {'ok': True}"):
        code, resp = call(BACK, "POST", f"/jd/{JD}/tasks/{T}/submissions", {"content": content})
        assert code == 200, f"交作业失败 {code}: {resp}"

    for sub in ("S1", "S2"):
        code, resp = call(BACK, "POST", f"/jd/{JD}/tasks/{T}/submissions/{sub}/grade")
        if code != 200:  # GLM 手滑给一次重试
            print(f"    …评分 502 重试一次：{str(resp.get('detail'))[:60]}")
            time.sleep(2)
            code, resp = call(BACK, "POST", f"/jd/{JD}/tasks/{T}/submissions/{sub}/grade")
        assert code == 200, f"评分失败 {code}: {resp}"
    print("  ✓ 数据齐：1 任务 + 2 提交 + 2 评分（真调 GLM）")

    # ---------- 2：经 5173 代理口读证据卡（验证 vite 代理放行新路由） ----------
    code, card = call(FRONT, "GET", f"/jd/{JD}/evidence-card")
    assert code == 200, f"代理口读卡失败 {code}: {card}"
    tt = card["tasks"][0]
    assert tt["submissions_count"] == 2 and tt["graded_count"] == 2, tt
    assert len(tt["progress"]) == 2 and tt["progress"][-1].get("diff", 0) > 0, tt["progress"]
    assert card["summary"]["improved"] == 1, card["summary"]
    assert "note" in card and "generated_at" in card
    print(f"  ✓ 代理口全链路：1任务/2提交/2评分/进步1条")
    trace = ", ".join(f"{p['sub_id']} {p['total_score']}/{p['max_total']}" for p in tt["progress"])
    print(f"    轨迹：{trace}")

    # ---------- 3：headless 渲染（无条件部分；条件内卡片留 Zoey 亲手点） ----------
    dom = subprocess.run(
        ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
         "--headless=new", "--dump-dom", "http://localhost:5173/"],
        capture_output=True, text=True, timeout=60).stdout
    checks = ["⑥ 证据卡", "生成证据卡"]
    hits = [c for c in checks if c in dom]
    print(f"  {'✓' if len(hits) == len(checks) else '✗'} 渲染检查 {len(hits)}/{len(checks)}：{hits}")
    assert len(hits) == len(checks), "⑥ 区文案没渲染出来——涉页面显示必须真渲染（task-08 教训）"

    # ---------- 4：build ----------
    r = subprocess.run(["npm", "run", "build"], cwd=REPO + "/frontend",
                        capture_output=True, text=True, timeout=180)
    print(f"  {'✓' if r.returncode == 0 else '✗'} npm run build exit {r.returncode}")
    assert r.returncode == 0

    # ---------- 5：清场（选A 对账）+ 真单核对 ----------
    code, resp = call(BACK, "DELETE", f"/jd/{JD}/tasks/{T}")
    assert code == 200 and resp.get("submissions_purged") == 2, resp
    assert not __import__("pathlib").Path(
        f"{REPO}/data/submissions/{JD}-{T}.json").exists()
    print(f"  ✓ 清场：{JD}/{T} 连柜清（purged=2）")
    code, resp = call(BACK, "GET", "/health")
    assert resp["ok"]
    print("  ✓ 服务没崩")

    print(f"\n{'=' * 60}")
    print("五条全过。首份真卡（30 号 JD）由 Zoey 在页面上亲手点「生成证据卡」——里程碑。")
    sys.exit(0)


if __name__ == "__main__":
    main()
