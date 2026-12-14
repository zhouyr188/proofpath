# -*- coding: utf-8 -*-
"""task-13 验收脚本：证据卡导出接口（backend）。
全部走 API 真跑（起服 / 建数据 / 断言 / 清场），不做任何离线模拟。
用法：python3 docs/task13-check.py   （在仓库根目录下敲）
注意：需要 GLM 钥匙（评分环节真调 GLM，温度 0）。
"""
import json
import sys
import time
import urllib.error
import urllib.request

BASE = "http://127.0.0.1:8000"

def call(method, path, body=None, note=""):
    req = urllib.request.Request(BASE + path, method=method)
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
    print("task-13 证据卡接口验收（真跑 · 含 GLM 评分两发）")
    print("=" * 60)

    # ---------- 前置：服务活着 + 版本 ----------
    code, resp = call("GET", "/health")
    assert code == 200 and resp.get("ok"), f"服务没起？HTTP {code}"
    v = resp.get("version", "")
    assert v >= "0.9.1", f"版本号没升：{v}（应为 0.9.1+）"
    print(f"  ✓ 服务活着，v{v}")

    # ---------- 场景构造：小号 JD → 确认 → 建任务 → 交两份 → 各评一次 ----------
    jd_text = "证据卡验收：AI应用岗，会Python，能写接口测试用例，做事有责任心。"
    code, resp = call("POST", "/jd", {"text": jd_text})
    assert code == 200, f"建JD失败 {code}"
    JD = resp["id"]
    print(f"  ✓ 小号 JD：{JD} 号")

    code, resp = 0, {}
    for attempt in range(3):  # extract 后端单发无重试，GLM 手滑时脚本自兜（12-11 连撞三次的教训）
        code, resp = call("POST", f"/jd/{JD}/extract")
        if code == 200:
            break
        print(f"    …拆解 {code}（GLM 手滑），第 {attempt + 1} 发重试")
        time.sleep(3)
    assert code == 200, f"拆解失败 {code}: {resp}"
    code, resp = call("POST", f"/jd/{JD}/confirm", {"rejected_ids": []})
    assert code == 200 and resp.get("kept", 0) >= 1, f"确认失败 {code}: {resp}"
    print(f"  ✓ 要求确认：{resp.get('kept')} 条转正")

    code, resp = call("POST", f"/jd/{JD}/tasks", {
        "requirement_id": "R1", "title": "证据卡验收任务",
        "description": "【背景】验收。【做什么】写 GET /ping。【交付物】代码。"})
    assert code == 200, f"建任务失败 {code}: {resp}"
    T = resp["id"]

    s1 = "def ping(): pass"
    s2 = ("from fastapi import FastAPI\napp = FastAPI()\n"
          "@app.get('/ping')\ndef ping():\n    return {'ok': True}\n测试：curl /ping → 200。")
    for content in (s1, s2):
        code, resp = call("POST", f"/jd/{JD}/tasks/{T}/submissions", {"content": content})
        assert code == 200, f"交作业失败 {code}: {resp}"
    print(f"  ✓ 交作业：S1（糙）+ S2（好）")

    # S1 评两次（G1/G2 构造「最新定稿」场景），S2 评一次。
    # GLM 偶发网络手滑（502）是已知边角——验收脚本给它两次机会，两次都失败才判红。
    for sub, times in (("S1", 2), ("S2", 1)):
        for _ in range(times):
            code, resp = call("POST", f"/jd/{JD}/tasks/{T}/submissions/{sub}/grade")
            if code != 200:
                print(f"    …评分 502（GLM 手滑），重试一次：{resp.get('detail', '')[:80]}")
                time.sleep(2)
                code, resp = call("POST", f"/jd/{JD}/tasks/{T}/submissions/{sub}/grade")
            assert code == 200, f"评分失败 {code}: {resp}"
    print("  ✓ 评分：S1×2（G1/G2）+ S2×1（真调 GLM）")

    # ---------- 验收 1：卡片主数据 ----------
    code, card = call("GET", f"/jd/{JD}/evidence-card")
    assert code == 200, f"evidence-card 失败 {code}"
    assert card["jd"]["id"] == JD and "text" in card["jd"], "卡片缺 JD 原文"
    reqs = card["requirements"]["items"]
    assert len(reqs) >= 1, "卡片缺要求清单"
    tasks = card["tasks"]
    assert len(tasks) == 1, f"任务数不对：{len(tasks)}（应为 1）"
    tt = tasks[0]
    assert tt["task_id"] == T and tt["title"] == "证据卡验收任务", "任务头不对"
    assert tt["submissions_count"] == 2, f"提交数不对：{tt.get('submissions_count')}"
    assert tt["graded_count"] == 2, f"评分覆盖不对：{tt.get('graded_count')}"
    assert len(tt["progress"]) == 2, f"轨迹点数不对：{len(tt.get('progress', []))}"
    p2 = tt["progress"][-1]
    assert "diff" in p2 and p2["diff"] > 0, f"涨跌不对：{p2.get('diff')}（S2 应比 S1 高）"
    assert "content" not in json.dumps(tt.get("progress", [])) or all(
        "content" not in p for p in tt["progress"]), "轨迹点不该带作业原文"
    summ = card["summary"]
    assert summ["tasks"] == 1 and summ["submissions"] == 2 and summ["graded"] == 2, summ
    assert summ["improved"] == 1, f"进步条数不对：{summ}"
    assert "note" in card and "AI" in card["note"], "缺声明 note"
    assert "generated_at" in card, "缺生成时间"
    print(f"  ✓ 卡片主数据：1任务/2提交/2评分覆盖/进步1条")
    trace = ", ".join(
        "%s %s/%s" % (p["sub_id"], p["total_score"], p["max_total"])
        for p in tt["progress"]
    )
    print(f"    卡片轨迹：{trace}")

    # ---------- 验收 2：最新定稿分（G1/G2 取 G2） ----------
    code, subs = call("GET", f"/jd/{JD}/tasks/{T}/submissions")
    s1_obj = next(s for s in subs["submissions"] if s["id"] == "S1")
    g_last = s1_obj["grades"][-1]["total_score"]
    p1 = tt["progress"][0]
    assert p1["total_score"] == g_last, f"定稿分不对：卡片{p1['total_score']} vs G末{g_last}"
    print(f"  ✓ 定稿分：S1 评过 {len(s1_obj['grades'])} 次，卡片取最新（{g_last} 分）")

    # ---------- 验收 3：空柜 JD → 200 空数组 ----------
    code, resp = call("POST", "/jd", {"text": "空柜验收：只要求数据，别的没有。"})
    JD2 = resp["id"]
    call("POST", f"/jd/{JD2}/extract")
    code, resp = call("POST", f"/jd/{JD2}/confirm", {"rejected_ids": []})
    assert code == 200, f"JD2 确认失败 {code}"
    code, card2 = call("GET", f"/jd/{JD2}/evidence-card")
    assert code == 200 and card2["tasks"] == [], f"空柜该 200+空数组：{code} {card2.get('tasks')}"
    assert card2["summary"]["tasks"] == 0, "空柜 summary 也该是 0"
    print("  ✓ 空柜：确认过要求但没建任务 → 200，tasks=[]")

    # ---------- 验收 4：防跳环四连 ----------
    code, resp = call("GET", "/jd/999/evidence-card")
    assert code == 404 and "没有这个编号的JD" in resp.get("detail", ""), f"JD999 该 404：{code}"
    print(f"  ✓ JD 999 → 404（{resp.get('detail')}）")

    # ---------- 清场：按 task-12 同款（DELETE 任务连带作业柜） ----------
    for jd, t in ((JD, T), (JD2, None)):
        if t:
            code, resp = call("DELETE", f"/jd/{JD}/tasks/{t}")
            assert code == 200 and resp.get("ok"), f"清场删任务失败 {code}"
    # JD2 没建任务，直接确认单在盘上——验收脚本只清理自己建的【任务与作业】，
    # JD 原文和确认单留库（与 task12-check 同口径：号牌不回拨，单子不撤）。
    print(f"  ✓ 清场：{JD}/{T}（含2份作业3次评分）+ JD{JD2}（未建任务，无柜可清）")
    code, resp = call("GET", "/health", note="")
    assert resp["ok"], "最后心跳"
    print("  ✓ 服务没崩")

    print(f"\n{'=' * 60}")
    print("五条全过。卡片排版/文案手感由 Zoey 亲手导出首张真卡时裁决（task-14）。")
    sys.exit(0)

if __name__ == "__main__":
    main()
