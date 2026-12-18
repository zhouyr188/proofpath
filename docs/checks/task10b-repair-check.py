# task-10b 修复验证（离线·不调 GLM）——验证 _repair_glm_json 三件事：
# ① 12-04 pi 抓获的真实坏件（评语逐字抄作业原文，把英文双引号裸带进 JSON 串）能修好，
#    且引文一字不丢（D-002：逐字引用优先于 JSON 洁癖）
# ② 好响应零改动（对合法 JSON 不动一个字节；反复套用不变形）
# ③ 手滑①（数组项之间漏逗号）修复回归不破
# 用法：cd ~/Desktop/proofpath && backend/.venv/bin/python docs/task10b-repair-check.py

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent / "backend"))
import main  # 导入成功本身=语法/加载没问题（与 uvicorn --reload 同一条加载路径）

# 12-04 真实坏件原文（/tmp/proofpath-bad-grade.json 留证，硬编码进脚本防 /tmp 被清）：
# C4 评语把作业里的 {"msg":"hello world"} 连英文引号逐字抄进 JSON 字符串值 → 串内裸引号。
BAD = (
    '{"rubric":[{"id":"C1","criterion":"背景理解","max_score":2,"score":2,"comment":"「练 FastAPI 路由」任务背景理解正确，代码中使用了 FastAPI 框架。"},'
    '{"id":"C2","criterion":"功能实现","max_score":3,"score":3,"comment":"「写 GET /hello 返回 JSON」功能实现正确，接口能够返回正确的 JSON 格式数据。"},'
    '{"id":"C3","criterion":"参数处理","max_score":2,"score":2,"comment":"「处理空参」功能实现正确，接口能够处理空参数并返回默认值。"},'
    '{"id":"C4","criterion":"测试用例","max_score":2,"score":2,"comment":"「curl /hello → {"msg":"hello world"} 200 OK；curl /hello?name=Zoey → {"msg":"hello Zoey"}。」测试用例正确，能够验证接口的功能。"},'
    '{"id":"C5","criterion":"文档编写","max_score":2,"score":0,"comment":"「没写 README。」未提供 README 文件，缺少必要的文档说明。"}],'
    '"total_score":11,"summary":"作业完成了大部分要求，但缺少必要的文档说明。"}'
)

results = []


def check(name, cond, detail=""):
    results.append(cond)
    mark = "✓" if cond else "✗"
    tail = f"（{detail}）" if detail else ""
    print(f"  {mark} {name}{tail}")


print("=" * 60)
print("task-10b 修复验证 · 裁决官：Zoey")
print("=" * 60)

# ---------- ① 真实坏件：先复现虫子，再验修复 ----------
err = None
try:
    json.loads(BAD)
except json.JSONDecodeError as e:
    err = e
check("坏件 strict 解析必炸（复现虫子）", err is not None,
      f"{type(err).__name__}: {err}" if err else "")

repaired = main._repair_glm_json(BAD)
assert isinstance(repaired, dict), f"修复器应返回 dict（12-08 提取法起的新合同），实际 {type(repaired)}"
obj = repaired  # 12-08 合同变更：_repair_glm_json 直接返回解析好的 dict
rub = obj["rubric"]
check("修复后解析通过", isinstance(rub, list) and len(rub) == 5)
check("每条字段齐（id/标准/满分/得分/评语）",
      all(all(k in c for k in ("id", "criterion", "max_score", "score", "comment")) for c in rub))
c4 = next(c for c in rub if c["id"] == "C4")["comment"]
check("引文一字不丢（D-002 逐字引用）",
      '{"msg":"hello world"}' in c4 and '{"msg":"hello Zoey"}' in c4)
real_sum = sum(c["score"] for c in rub)
check("服务器求和对账：各条加起来 9，模型口算报 11",
      real_sum == 9 and obj["total_score"] == 11, f"实加={real_sum}，模型报={obj['total_score']}")

# ---------- ② 好响应零改动 ----------
good = '{"rubric":[{"id":"C1","criterion":"标准","max_score":2,"score":2,"comment":"「好」"}],"total_score":2,"summary":"好响应"}'
# 12-08 新合同：返回 dict 且内容与原文等价（不再比对字符串形态）
check("好响应内容零改动（合法 JSON 解析等价）", main._repair_glm_json(good) == json.loads(good))
check("修复可反复套用不变形（幂等：序列化回串再修，等价）", main._repair_glm_json(json.dumps(repaired, ensure_ascii=False)) == repaired)

# ---------- ③ 手滑①（漏逗号）回归 ----------
missing_comma = '{"rubric":[{"id":"C1","score":1}{"id":"C2","score":2}],"total_score":3,"summary":"漏逗号"}'
mc_res = main._repair_glm_json(missing_comma)
assert isinstance(mc_res, dict), "手滑①样本也该返回 dict"
mc = mc_res
check("手滑①漏逗号修复回归（}{ → },{）", mc["rubric"][1]["score"] == 2)

# ---------- ④ 手滑④（数组壳丢失）回归 —— 12-17 留证实锤 ----------
shell_lost = '{"requirements": [{"id": "R1", "description": "熟悉Python编程语言", "evidence": "会Python"}], {"id": "R2", "description": "具备编写测试用例的能力", "evidence": "能编写测试用例"}]}'
sl = main._repair_glm_json(shell_lost)
check("手滑④数组壳丢失缝合（]},{ → ,{）",
      isinstance(sl, dict) and len(sl.get("requirements", [])) == 2
      and sl["requirements"][1]["id"] == "R2")

print()
print("=" * 60)
if all(results):
    print("八条全过。修复只动「串内裸引号」，引用原文一字不丢；好响应零改动。")
    print("下一步真调 GLM：backend/.venv/bin/python docs/checks/task10-check.py（约 1~2 分钟）")
else:
    print(f"有 {results.count(False)} 条没过——别提交，先修。")
    sys.exit(1)
