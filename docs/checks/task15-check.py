# -*- coding: utf-8 -*-
"""task-15 验收脚本：生产模式（后端静态挂载 + 同源接口 + 真资源探针）。
用法：cd ~/Desktop/proofpath && python3 docs/checks/task15-check.py
前提：dev 服 21197 在跑（回归用）；生产服由本脚本自起自清（8001 口，避开 dev）。
注意：5173 只监听 IPv6；8000/8001 直连 127.0.0.1。
"""
import json
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request

REPO = str(Path(__file__).resolve().parent.parent.parent)
BASE = "http://127.0.0.1:8001"  # 生产冒烟口（避开 dev 8000）


def get(path, timeout=30):
    req = urllib.request.Request(BASE + path)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", errors="replace")


def main():
    print("=" * 60)
    print("task-15 生产模式验收（build → 起服 → 六探针 → 清场）")
    print("=" * 60)

    # ---------- 1：build ----------
    r = subprocess.run(["npm", "run", "build"], cwd=REPO + "/frontend",
                       capture_output=True, text=True, timeout=180)
    print(f"  {'✓' if r.returncode == 0 else '✗'} npm run build exit {r.returncode}")
    assert r.returncode == 0, r.stderr[-500:]

    # ---------- 2：起生产服（8001，自起自清）----------
    proc = subprocess.Popen(
        [REPO + "/backend/.venv/bin/uvicorn", "main:app", "--port", "8001"],
        cwd=REPO + "/backend", stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    try:
        for _ in range(20):  # 最多等 10 秒
            time.sleep(0.5)
            try:
                code, body = get("/health")
                if code == 200:
                    break
            except Exception:
                pass
        else:
            print("  ✗ 生产服 10 秒没起来，uvicorn 输出：")
            print(proc.stdout.read()[:800] if proc.stdout else "(无)")
            sys.exit(1)
        h = json.loads(body)
        assert h.get("ok") and h["version"] >= "0.9.2", f"版本应 ≥0.9.2：{h}"
        print(f"  ✓ 生产服起来：/health v{h['version']}（8001）")

        # ---------- 3：页面真在 ----------
        # 探「壳」的真特征：React 单页应用的服务端 HTML 是壳（内容 JS 跑起来才有），
        # curl 看不到「ProofPath」字样是正常的——验壳在+资源引用在，真渲染归 task14 已验的 headless
        code, html = get("/")
        assert code == 200 and 'id="root"' in html and "/assets/" in html, \
            f"首页 {code}，壳特征缺失（root div / assets 引用）"
        print(f"  ✓ GET / → 200，页面壳真在（root + assets 引用，HTML {len(html)} 字节）")

        # ---------- 4：资源真 200（防「HTML 在、JS 死」假绿）----------
        assets = re.findall(r'(?:src|href)="(/assets/[^"]+)"', html)
        assert assets, "HTML 里没找到 /assets/ 引用——像没 build 过"
        for a in assets[:6]:
            code_a, _ = get(a)
            assert code_a == 200, f"资源 {a} → {code_a}"
        print(f"  ✓ 页面资源 {min(len(assets),6)} 个全 200（JS/CSS 真在）")

        # ---------- 5：同源接口冒烟 ----------
        code, body = get("/jd/30")
        assert code == 200 and json.loads(body)["id"] == 30, f"/jd/30 → {code}"
        code, body = get("/jd/30/evidence-card")
        card = json.loads(body)
        assert code == 200 and card["summary"]["tasks"] >= 0 and card["requirements"]["kept"] == 5, f"证据卡 {code}"
        print(f"  ✓ 同源接口：/jd/30 读回 + 证据卡汇总齐（要求 {card['requirements']['kept']} 条）")

        # ---------- 6：dev 服没被碰 ----------
        try:
            with urllib.request.urlopen("http://127.0.0.1:8000/health", timeout=5) as r8000:
                assert json.loads(r8000.read())["ok"]
            print("  ✓ dev 服 8000 原样活着（生产是另一扇门）")
        except Exception as e:
            print(f"  ✗ dev 服 8000 异常：{e}")
            sys.exit(1)
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
        print("  ✓ 清场：生产服已杀，无孤儿进程")

    print(f"\n{'=' * 60}")
    print("六条全过。部署就绪——部署日的按钮是 Zoey 的。")
    sys.exit(0)


if __name__ == "__main__":
    main()
