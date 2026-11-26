# ProofPath 后端入口 —— W2：JD 入库（task-02）+ JD 拆解三件套（task-03）
import json
import os
import re
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, field_validator

# 应用名和版本写在一个地方，以后升级只改这里
APP_NAME = "ProofPath"
APP_VERSION = "0.2.0"

# ---- GLM 配置（钥匙在 backend/.env，永不进 git）----
load_dotenv()  # 把 backend/.env 里的变量读进环境变量
GLM_KEY = os.getenv("ZHIPU_API_KEY", "")
GLM_MODEL = os.getenv("GLM_MODEL", "glm-4-flash")
GLM_URL = "https://open.bigmodel.cn/api/paas/v4/chat/completions"

# 拆解结果落盘目录（仓库根/data/jds/，不进 git——见 DECISIONS D-011）
DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "jds"

# 创建一个 FastAPI 应用实例，起名 app（后面所有接口都挂在它身上）
app = FastAPI(title=APP_NAME)


# 定义一个接口：路径 /health，GET 方式（浏览器输网址就是 GET）
@app.get("/health")
def health():
    # 返回的字典会被 FastAPI 自动变成 JSON
    return {
        "ok": True,
        "app": APP_NAME,
        "version": APP_VERSION,
        "time": datetime.now().isoformat(timespec="seconds"),
    }


jds: dict[int, str] = {}  # JD 原文柜：编号 -> 原文（内存，重启即清空，W4 换 SQLite）
next_id = 1  # 号牌机：自增发号

drafts: dict[int, list[dict]] = {}  # 拆解草稿柜：编号 -> 要求草稿清单（未确认，不落盘）


class JDIn(BaseModel):
    text: str

    @field_validator("text")
    @classmethod
    def text_not_empty(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("JD文本不能为空")
        return value


@app.post("/jd")
def create_jd(data: JDIn):
    global next_id
    jd_id = next_id
    next_id += 1

    jds[jd_id] = data.text

    return {"id": jd_id}


@app.get("/jd/{jd_id}")
def get_jd(jd_id: int):
    if jd_id not in jds:
        raise HTTPException(404, "没有这个编号的JD")
    return {"id": jd_id, "text": jds[jd_id]}


# ================== task-03：JD 拆解三件套（新分工模式首单） ==================
# 分工灵魂（DECISIONS D-012）：AI（GLM）起草、Zoey 逐条裁决后才转正。
# 三个接口 = 三步流水线：
#   ① POST /jd/{编号}/extract      —— AI 起草，返回草稿（草稿态，不入库）
#   ② POST /jd/{编号}/confirm      —— Zoey 裁决：驳回编的，其余转正落盘
#   ③ GET  /jd/{编号}/requirements —— 读回正式清单（只认确认后的）


def _squeeze(s: str) -> str:
    """去掉所有空白字符（空格/换行），只留文字本身——用于「逐字比对」时忽略排版差异"""
    return "".join(s.split())


def _post_glm(payload: dict) -> dict:
    """向 GLM 发一个聊天请求，返回解析好的 JSON（用 Python 自带 urllib，零新依赖）"""
    req = urllib.request.Request(
        GLM_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {GLM_KEY}"},
        method="POST",
    )
    # 非 2xx 状态码会在这里抛 HTTPError，超时抛 TimeoutError，连不上抛 URLError
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.loads(resp.read().decode("utf-8"))


def ask_glm_to_extract(jd_text: str) -> list[dict]:
    """把 JD 原文交给 GLM，拿回要求草稿清单。每条两栏：要求描述 + JD 原文依据。"""
    system_prompt = (
        "你是JD（招聘启事）分析师。把用户给的JD原文拆解成一条条岗位要求。"
        "只输出严格JSON，格式：{\"requirements\": [{\"id\": \"R1\", \"description\": \"要求描述\", \"evidence\": \"JD原文依据\"}]}。"
        "规则：1) id 从 R1 开始递增；"
        "2) description 用一句中文概括这条要求；"
        "3) evidence 必须从JD原文逐字剪贴摘录，不许改写、不许翻译、不许拼接；"
        "4) 不确定的要求宁可不列，不许编造原文里没有的内容。"
    )
    data = _post_glm(
        {
            "model": GLM_MODEL,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": jd_text},
            ],
            "temperature": 0.2,
            "response_format": {"type": "json_object"},
        }
    )
    content = data["choices"][0]["message"]["content"]
    # 老坑预防：AI 爱用 ```json ``` 包装盒，先扒掉盒子再解析
    content = re.sub(r"^```(?:json)?\s*|\s*```$", "", content.strip()).strip()
    parsed = json.loads(content)
    # 防御：返回形状不对（没有 requirements 清单、条目不是对象）也走 502 人话报错，不 500
    if not isinstance(parsed, dict) or not isinstance(parsed.get("requirements"), list):
        raise ValueError("GLM 返回里没有 requirements 清单")
    for item in parsed["requirements"]:
        if not isinstance(item, dict):
            raise ValueError(f"要求条目不是对象：{item!r}")
    return parsed["requirements"]


@app.post("/jd/{jd_id}/extract")
def extract_jd(jd_id: int):
    """① AI 起草：触发拆解，返回要求草稿（草稿态；已确认过的 JD 也可以重新拆）"""
    if jd_id not in jds:
        raise HTTPException(404, "没有这个编号的JD")
    if not GLM_KEY:
        raise HTTPException(503, "GLM钥匙未配置：backend/.env 里缺 ZHIPU_API_KEY")
    try:
        draft = ask_glm_to_extract(jds[jd_id])
    except urllib.error.HTTPError as e:
        raise HTTPException(502, f"GLM接口报错 HTTP {e.code}")
    except TimeoutError as e:
        raise HTTPException(502, f"GLM超时（60秒没回话）：{e}")
    except urllib.error.URLError as e:
        raise HTTPException(502, f"GLM连不上：{e.reason}")
    except (KeyError, ValueError) as e:
        # KeyError = 返回缺字段；ValueError = JSON 解析失败
        raise HTTPException(502, f"GLM返回解析失败：{type(e).__name__}: {e}")
    # 机器只做「逐字粗筛」：依据能不能在原文里原样找到（忽略换行排版差异）。
    # ⚠️ evidence_found 只是提示，帮人快速定位可疑条目——裁决权始终在人（D-012）。
    # 防御：GLM 少给字段也不崩——缺的补空串，缺 id 的按位置补号
    jd_squeezed = _squeeze(jds[jd_id])
    for i, item in enumerate(draft, start=1):
        item.setdefault("id", f"R{i}")
        item.setdefault("description", "")
        item.setdefault("evidence", "")
        item["evidence_found"] = bool(item["evidence"]) and _squeeze(item["evidence"]) in jd_squeezed
    drafts[jd_id] = draft
    return {"jd_id": jd_id, "status": "draft", "count": len(draft), "items": draft}


class ConfirmIn(BaseModel):
    rejected_ids: list[str] = []  # 裁决为「编的/不要」的要求编号；没列的默认转正


@app.post("/jd/{jd_id}/confirm")
def confirm_jd(jd_id: int, data: ConfirmIn):
    """② Zoey 裁决：驳回编造条目，其余转正并落盘（确认后才有正式清单）"""
    if jd_id not in jds:
        raise HTTPException(404, "没有这个编号的JD")
    if jd_id not in drafts:
        raise HTTPException(404, "该JD还没有拆解草稿，先调 /jd/{编号}/extract")
    # 防手滑：驳回编号必须是草稿里真实存在的——否则你想驳回的「编造条目」
    # 会因为打错字悄悄转正，拦截形同虚设（校验放在销毁草稿之前，报错不废草稿）
    rejected = set(data.rejected_ids)
    unknown = rejected - {it["id"] for it in drafts[jd_id]}
    if unknown:
        valid = [it["id"] for it in drafts[jd_id]]
        raise HTTPException(400, f"驳回清单里有草稿不存在的编号：{sorted(unknown)}；这份草稿的可用编号：{valid}")
    draft = drafts.pop(jd_id)  # 草稿用掉即销毁，防止同一份草稿确认两次
    kept = [it for it in draft if it["id"] not in rejected]
    # 落盘：正式清单写入 data/jds/{编号}-requirements.json（D-011：data/ 不进 git）
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    record = {
        "jd_id": jd_id,
        "confirmed_at": datetime.now().isoformat(timespec="seconds"),
        "kept": len(kept),
        "rejected": len(draft) - len(kept),
        "items": kept,
    }
    (DATA_DIR / f"{jd_id}-requirements.json").write_text(
        json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return record


@app.get("/jd/{jd_id}/requirements")
def get_requirements(jd_id: int):
    """③ 读回正式清单：只认确认后落盘的；没确认过就如实说，草稿不外泄"""
    f = DATA_DIR / f"{jd_id}-requirements.json"
    if f.exists():
        # 正式清单已落盘——它比内存柜活得久（重启也不丢），W4 换 SQLite 的伏笔
        return json.loads(f.read_text(encoding="utf-8"))
    if jd_id not in jds:
        raise HTTPException(404, "没有这个编号的JD")
    raise HTTPException(404, "该JD的要求清单尚未确认（先 extract 再 confirm）")
