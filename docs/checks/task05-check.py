# task-05 验收脚本（W4 · SQLite 治失忆 · 独立 8001 端口测，不动 8000 主服务）
#
# 用法：cd ~/Desktop/proofpath && backend/.venv/bin/python docs/task05-check.py
# 前提：不需要服务器开着——本脚本自己起一个、自己杀、自己重启，全程独立。
# 原理：真实模拟「服务重启」：起服务→发JD拿号→kill 进程→再起→再发→号必须是 X+1。
# 清场：用临时库 data/proofpath-test.db（PROOFPATH_DB 环境变量指过去），不碰主库。

import json
import os
import signal
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent
BACKEND = REPO / "backend"
TEST_DB = REPO / "data" / "proofpath-test.db"
BASE = "http://127.0.0.1:8001"

# 卫生规矩（errno 48 的教训）：起服务前 8001 口必须空着——有残留直接报清楚，不静默混跑
_zombie = subprocess.run(["lsof", "-ti:8001"], capture_output=True, text=True).stdout.strip()
if _zombie:
    print(f"✗ 8001 口有残留进程 pid {_zombie}（上次脚本崩了没清场）。先退房再验收：")
    print(f"  kill {_zombie}")
    sys.exit(1)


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


def start_server(tag):
    """起一个独立测试服务（8001 口、临时库），返回进程对象"""
    env = dict(os.environ, PROOFPATH_DB=str(TEST_DB))
    proc = subprocess.Popen(
        [str(BACKEND / ".venv" / "bin" / "uvicorn"), "main:app", "--port", "8001"],
        cwd=BACKEND, env=env,
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    # 等它醒过来（最多 20 秒）
    for _ in range(40):
        try:
            with urllib.request.urlopen(BASE + "/health", timeout=2) as r:
                if json.loads(r.read().decode())["ok"]:
                    print(f"  ✓ [{tag}] 测试服务已起（pid {proc.pid}）")
                    return proc
        except Exception:
            time.sleep(0.5)
    proc.kill()
    raise SystemExit(f"✗ [{tag}] 测试服务 20 秒没起来，看下面手工跑一遍找错")


def kill_server(proc, tag):
    proc.send_signal(signal.SIGTERM)
    try:
        proc.wait(timeout=10)
    except subprocess.TimeoutExpired:
        proc.kill()
    print(f"  ✓ [{tag}] 已杀掉（模拟重启）")


print("=" * 60)
print("task-05 验收 · SQLite 治失忆 · 裁决官：Zoey")
print("=" * 60)

# 全程 try/finally：脚本中途挂掉也保证把测试服务杀干净（不养僵尸——errno 48 教训）
_servers: list[subprocess.Popen] = []
try:
    # 0. 干净起点：临时库删掉重来（脚本可反复跑）
    if TEST_DB.exists():
        TEST_DB.unlink()
        print("  ✓ 旧临时库已删，干净起点")

    # ---------- 验收 1：冷启动第一发号必须 > 磁盘最大确认单号（10），不撞盘 ----------
    p1 = start_server("第一代")
    _servers.append(p1)
    disk_max = max(int(f.name.split("-", 1)[0]) for f in (REPO / "data" / "jds").glob("*-requirements.json"))
    print(f"  （磁盘上最大确认单编号：{disk_max}）")
    code, resp = call("POST", "/jd", {"text": "task-05 验收用 JD：测号牌机冷启动"}, note="冷启动第一发")
    assert code == 200, f"发号失败：{resp}"
    first_id = resp["id"]
    ok = first_id > disk_max
    print(f"  {'✓' if ok else '✗'} 冷启动发号 {first_id} > 磁盘最大 {disk_max}（不撞盘）")
    assert ok

    # ---------- 验收 2：杀进程重启，号牌接着发（不失忆） ----------
    code, resp = call("POST", "/jd", {"text": "重启前的最后一个 JD"}, note="重启前再发一个")
    x = resp["id"]
    kill_server(p1, "第一代")
    _servers.remove(p1)

    p2 = start_server("第二代")
    _servers.append(p2)
    code, resp = call("POST", "/jd", {"text": "重启之后的第一个 JD"}, note="重启后再发")
    y = resp["id"]
    ok = y == x + 1
    print(f"  {'✓' if ok else '✗'} 重启不失忆：重启前 {x} → 重启后 {y}（应为 {x + 1}）")
    assert ok

    # ---------- 验收 3：重启后旧 JD 还能读回（原文也在库里了） ----------
    code, resp = call("GET", f"/jd/{first_id}", note="读回第一代发的 JD 原文")
    ok = code == 200 and resp["text"].startswith("task-05 验收用")
    print(f"  {'✓' if ok else '✗'} 重启后读回 JD#{first_id}：HTTP {code}，原文健在")
    assert ok

    # ---------- 验收 4：999 照旧 404、/health 版本 ≥0.4.0、不崩 ----------
    code, resp = call("GET", "/jd/999", note="999 号 JD")
    print(f"  {'✓' if code == 404 else '✗'} 999 号：HTTP {code}")
    assert code == 404
    code, resp = call("GET", "/health", note="最后心跳")
    ver = tuple(int(x) for x in resp["version"].split("."))
    ok = resp["ok"] and ver >= (0, 4, 0)  # task-05 起号牌机=SQLite；后续加功能版本只升不降
    print(f"  {'✓' if ok else '✗'} 服务没崩，version={resp['version']}")
    assert ok

    kill_server(p2, "第二代")
    _servers.remove(p2)

    print(f"\n{'=' * 60}")
    print("四条全过：冷启动不撞盘、重启不失忆、原文读得回、异常照旧。")
finally:
    # 兜底清场：不管上面怎么挂，测试服务必须死透（8000 主服务全程没碰）
    for proc in _servers:
        if proc.poll() is None:
            proc.kill()
    if TEST_DB.exists():
        TEST_DB.unlink()
