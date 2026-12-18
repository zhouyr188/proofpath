# -*- coding: utf-8 -*-
"""deploy-check · ProofPath 线上部署验收（十环全链 + 冷启动唤醒 + 自动清场）。
用法：
  本地生产模式：python3 docs/checks/deploy-check.py            （默认 http://127.0.0.1:8001）
  线上：        python3 docs/checks/deploy-check.py https://xxx.up.railway.app
特点：
  - 冷启动唤醒：Railway 免费档闲时睡，首请求最多等 ~1 分钟——health 带重试并提示「叫醒中」
  - GLM 手滑三发重试（拆解/评分），老经验
  - 验完删任务清场（选A 连带作业柜）；JD 行留库且标注[线上验收]，属可忽略的验收痕迹
前提：平台 Variables 已配 ZHIPU_API_KEY，Volume 已挂 /app/data。
"""
import json
import sys
import time
import urllib.error
import urllib.request

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8001"


def call(method, path, body=None, timeout=90):
    req = urllib.request.Request(BASE + path, method=method)
    data = None
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, data=data, timeout=timeout) as r:
            return r.status, json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read().decode("utf-8"))
        except Exception:
            return e.code, {}
    except urllib.error.URLError as e:
        return 0, {"detail": f"连不上：{e.reason}"}


def get_text(path, timeout=60):
    with urllib.request.urlopen(BASE + path, timeout=timeout) as r:
        return r.status, r.read().decode("utf-8", errors="replace")


def glm_retry(method, path, tries=3, what=""):
    """GLM 两个调用口（拆解/评分）都可能瞬时手滑 502——三发退避，全败才红。"""
    for i in range(tries):
        code, resp = call(method, path)
        if code == 200:
            return code, resp
        print(f"    …{what} {code}（GLM/网络手滑），第 {i + 1} 发重试")
        time.sleep(3)
    return code, resp


def main():
    print("=" * 60)
    print(f"ProofPath 线上部署验收 · 目标 {BASE}")
    print("=" * 60)

    # ---------- 环 1：health（含冷启动唤醒）----------
    code, h = 0, {}
    for i in range(8):
        code, h = call("GET", "/health", timeout=20)
        if code == 200 and h.get("ok"):
            break
        print(f"    …叫醒中（免费档睡着先唤醒），第 {i + 1} 次尝试，等 7 秒")
        time.sleep(7)
    assert code == 200 and h.get("ok"), f"health 打不通：{code} {h}"
    assert h["version"] >= "0.9.2", f"线上版本旧了：{h['version']}"
    print(f"  ① health ✓ v{h['version']}")

    # ---------- 环 2：首页壳 ----------
    code, html = get_text("/")
    assert code == 200 and 'id="root"' in html and "/assets/" in html, f"首页 {code} 壳特征缺失"
    print(f"  ② 首页 ✓（root + assets 引用）")

    # ---------- 环 3：静态资源 ----------
    import re
    assets = re.findall(r'(?:src|href)="(/assets/[^"]+)"', html)
    assert assets, "HTML 里没 assets"
    for a in assets[:4]:
        code_a, _ = get_text(a)
        assert code_a == 200, f"资源 {a} → {code_a}"
    print(f"  ③ 资源 {min(len(assets), 4)} 个 ✓ 全 200")

    # ---------- 环 4：贴 JD ----------
    code, resp = call("POST", "/jd", {"text": "[线上验收]线上验收测试：AI应用岗，会Python，能写测试用例，有责任心。"})
    assert code == 200, f"贴 JD 失败 {code}: {resp}"
    JD = resp["id"]
    print(f"  ④ 贴 JD ✓（{JD} 号）")

    # ---------- 环 5：拆解（GLM）----------
    code, resp = glm_retry("POST", f"/jd/{JD}/extract", what="拆解")
    assert code == 200 and resp.get("count", 0) >= 1, f"拆解失败 {code}: {resp}"
    print(f"  ⑤ 拆解 ✓（{resp.get('count')} 条草稿）")

    # ---------- 环 6：确认 ----------
    code, resp = call("POST", f"/jd/{JD}/confirm", {"rejected_ids": []})
    assert code == 200 and resp.get("kept", 0) >= 1, f"确认失败 {code}: {resp}"
    print(f"  ⑥ 确认 ✓（{resp.get('kept')} 条转正）")

    # ---------- 环 7：建任务 ----------
    code, resp = call("POST", f"/jd/{JD}/tasks", {
        "requirement_id": "R1", "title": "线上验收任务",
        "description": "【背景】线上验收。【做什么】写 GET /ping。【交付物】代码。"})
    assert code == 200, f"建任务失败 {code}: {resp}"
    T = resp["id"]
    print(f"  ⑦ 建任务 ✓（{T}）")

    # ---------- 环 8：交两份作业 + 评分（GLM）----------
    for content in ("def ping(): pass",
                    "from fastapi import FastAPI\napp = FastAPI()\n@app.get('/ping')\ndef ping():\n    return {'ok': True}"):
        code, resp = call("POST", f"/jd/{JD}/tasks/{T}/submissions", {"content": content})
        assert code == 200, f"交作业失败 {code}: {resp}"
    for sub in ("S1", "S2"):
        code, resp = glm_retry("POST", f"/jd/{JD}/tasks/{T}/submissions/{sub}/grade", what=f"评分{sub}")
        assert code == 200, f"评分{sub}失败 {code}: {resp}"
    print("  ⑧ 交作业×2 + 评分×2 ✓（真调 GLM）")

    # ---------- 环 9：进步轨迹 ----------
    code, resp = call("GET", f"/jd/{JD}/tasks/{T}/progress")
    assert code == 200 and resp.get("count") == 2, f"轨迹失败 {code}: {resp}"
    diff = resp["points"][-1].get("diff")
    print(f"  ⑨ 轨迹 ✓（S1→S2，末点 diff={diff}——涨跌真伪由你肉眼终审）")

    # ---------- 环 10：证据卡 ----------
    code, card = call("GET", f"/jd/{JD}/evidence-card")
    assert code == 200, f"证据卡失败 {code}: {card}"
    s = card["summary"]
    assert s["tasks"] == 1 and s["submissions"] == 2 and s["graded"] == 2, f"汇总不对：{s}"
    assert "note" in card
    print(f"  ⑩ 证据卡 ✓（1任务/2提交/2评分/进步{s['improved']}条）")

    # ---------- 清场：删任务（选A 连带作业柜）；JD 行留库作验收痕迹 ----------
    code, resp = call("DELETE", f"/jd/{JD}/tasks/{T}")
    assert code == 200 and resp.get("submissions_purged") == 2, f"清场失败 {code}: {resp}"
    print(f"  ✓ 清场：任务柜已清（purged=2），{JD} 号 JD 行留库标注[线上验收]")

    code, h = call("GET", "/health")
    assert code == 200 and h.get("ok"), "最后心跳挂了"
    print("  ✓ 服务没崩")
    print(f"\n{'=' * 60}")
    print("十环全绿。ProofPath 线上版可用——链接可以进简历了。")
    sys.exit(0)


if __name__ == "__main__":
    main()
