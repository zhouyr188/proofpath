# ProofPath 后端入口 —— W2：JD 入库（task-02）+ JD 拆解三件套（task-03）
#                       W3：任务清单增删读（task-04）
#                       W4：JD 入库搬进 SQLite，治「重启失忆」（task-05）
import json
import os
import re
import sqlite3
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles  # task-15：生产模式把前端 build 产物挂成静态站
from pydantic import BaseModel, field_validator

# 应用名和版本写在一个地方，以后升级只改这里
APP_NAME = "ProofPath"
APP_VERSION = "0.9.2"

# ---- GLM 配置（钥匙在 backend/.env，永不进 git）----
load_dotenv()  # 把 backend/.env 里的变量读进环境变量
GLM_KEY = os.getenv("ZHIPU_API_KEY", "")
GLM_MODEL = os.getenv("GLM_MODEL", "glm-4-flash")
GLM_URL = "https://open.bigmodel.cn/api/paas/v4/chat/completions"

# 拆解结果落盘目录（仓库根/data/jds/，不进 git——见 DECISIONS D-011）
# task-15 部署场：环境变量可改数据根目录（Railway/Render 挂持久卷时指到卷上）；
# 本地不设=沿用仓库根 data/，行为零改动。
_DATA_ROOT = Path(os.getenv("PROOFPATH_DATA_DIR") or Path(__file__).resolve().parent.parent / "data")
DATA_DIR = _DATA_ROOT / "jds"
# 任务落盘目录（仓库根/data/tasks/，同样不进 git，与 D-011 同理）
TASKS_DIR = _DATA_ROOT / "tasks"
# SQLite 数据库文件（仓库根/data/proofpath.db，不进 git——.gitignore 已有 data/）
# 测试可指 PROOFPATH_DB 环境变量换库（docs/task05-check.py 用它跑独立库，不碰主库）
DB_PATH = Path(os.getenv("PROOFPATH_DB") or _DATA_ROOT / "proofpath.db")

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


# ================== task-05：JD 原文柜搬进 SQLite（治「重启失忆」） ==================
# 旧账：JD 原文和号牌机原来放内存（jds 字典 + next_id），服务一重启全归零，
# 新 JD 又从 1 号发，撞上磁盘旧确认单就覆盖它（咬过我们两次的老坑）。
# 现在搬进 data/proofpath.db 的 jds 表：自增主键就是号牌机，重启不清零。

def _db() -> sqlite3.Connection:
    """开一个数据库连接（用 with 拿，用完自动提交+关闭；连接不常驻，小项目够用）"""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # 查出来的行能按列名取值（row["text"]），比下标好读
    return conn


def _init_db() -> None:
    """服务启动时跑一次：建表 + 号牌机冷启动引导"""
    with _db() as conn:
        conn.execute(
            "CREATE TABLE IF NOT EXISTS jds ("
            "id INTEGER PRIMARY KEY AUTOINCREMENT, "  # 自增主键 = 号牌机：发过的号永不复用
            "text TEXT NOT NULL, "
            "created_at TEXT NOT NULL)"
        )
        # 冷启动引导：表还是空的（第一次建库/换库）时，看一眼磁盘确认单的最大编号，
        # 把号牌机的记忆拨到那之后——不然新库从 1 号发，又撞盘覆盖旧确认单。
        # 原理：AUTOINCREMENT 的表在 sqlite_sequence 里记着「历史最大号」，把 seq
        # 改成磁盘最大号，下一个新 JD 就从 磁盘最大号+1 开始发。
        row = conn.execute("SELECT COUNT(*) AS n FROM jds").fetchone()
        if row["n"] == 0:
            disk_max = 0
            if DATA_DIR.exists():
                for f in DATA_DIR.glob("*-requirements.json"):
                    disk_max = max(disk_max, int(f.name.split("-", 1)[0]))
            if disk_max > 0:
                # 坑（验收脚本 RED 阶段当场抓住）：空表时 sqlite_sequence 里还没有
                # jds 的档案行（第一发插入才建档），UPDATE 匹配 0 行=静默没干活。
                # 所以先改，改不到（rowcount=0）就补一行。
                cur = conn.execute("UPDATE sqlite_sequence SET seq=? WHERE name='jds'", (disk_max,))
                if cur.rowcount == 0:
                    conn.execute("INSERT INTO sqlite_sequence (name, seq) VALUES ('jds', ?)", (disk_max,))


_init_db()  # 启动就建库+引导，跑一次就完

drafts: dict[int, list[dict]] = {}  # 拆解草稿柜：编号 -> 要求草稿清单（临时态，不落盘；
                                    # 丢了就重新 extract，整体搬库是后场的事，本卡不动）


def _jd_exists(jd_id: int) -> bool:
    """这个编号的 JD 在库里吗？（认库不认内存——D-017 同款精神）"""
    with _db() as conn:
        return conn.execute("SELECT 1 FROM jds WHERE id=?", (jd_id,)).fetchone() is not None


def _get_jd_text(jd_id: int) -> str | None:
    """取 JD 原文；库里没有就返回 None（调用方拿它判存在性）"""
    with _db() as conn:
        row = conn.execute("SELECT text FROM jds WHERE id=?", (jd_id,)).fetchone()
        return row["text"] if row else None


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
    # 号牌 = 数据库自增主键，发过的号永远记着，重启不清零（task-05 的灵魂）
    with _db() as conn:
        cur = conn.execute(
            "INSERT INTO jds (text, created_at) VALUES (?, ?)",
            (data.text, datetime.now().isoformat(timespec="seconds")),
        )
        if cur.lastrowid is None:  # 防御：插入成功必有行号，理论到不了这
            raise HTTPException(500, "号牌机发号失败，请看后端日志")
        jd_id = cur.lastrowid
    return {"id": jd_id}


@app.get("/jd/{jd_id}")
def get_jd(jd_id: int):
    text = _get_jd_text(jd_id)
    if text is None:
        raise HTTPException(404, "没有这个编号的JD")
    return {"id": jd_id, "text": text}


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
    # task-15 部署场加固：extract 通路原来裸解析（评分有 _repair_glm_json 两层防线，
    # 它没有）——12-15 晚 GLM 持续吐坏 JSON 时实测三连 502。装同款防线：
    # ①strict 解析失败 → _repair_glm_json 宽容修复（补漏逗号/转义裸引号/提取法兜底）
    # ②修复也救不回 → 本轮作废再发一发（最多两发）。
    last_err: Exception | None = None
    for attempt in (1, 2):
        content = data["choices"][0]["message"]["content"]
        # 老坑预防：AI 爱用 ```json ``` 包装盒，先扒掉盒子再解析
        content = re.sub(r"^```(?:json)?\s*|\s*```$", "", content.strip()).strip()
        parsed = None
        try:
            parsed = json.loads(content)
        except json.JSONDecodeError as e:
            last_err = e
            try:
                dump = Path("/tmp/proofpath-bad-extract.json")
                dump.write_text(content, encoding="utf-8")  # 留证
            except OSError:
                pass
            try:
                repaired = _repair_glm_json(content)
                # 修复法是给评分体（rubric）设计的——extract 的体是 requirements，
                # 修复器没这个字段就作废重发，不硬凑
                if isinstance(repaired, dict) and isinstance(repaired.get("requirements"), list):
                    parsed = repaired
            except (json.JSONDecodeError, TypeError):
                parsed = None
        # 防御：返回形状不对（没有 requirements 清单、条目不是对象）也走 502 人话报错，不 500
        if isinstance(parsed, dict) and isinstance(parsed.get("requirements"), list):
            for item in parsed["requirements"]:
                if not isinstance(item, dict):
                    raise ValueError(f"要求条目不是对象：{item!r}")
            return parsed["requirements"]
        if last_err is None:
            last_err = ValueError("GLM 返回里没有 requirements 清单")
        if attempt == 1:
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
    raise last_err


@app.post("/jd/{jd_id}/extract")
def extract_jd(jd_id: int):
    """① AI 起草：触发拆解，返回要求草稿（草稿态；已确认过的 JD 也可以重新拆）"""
    jd_text = _get_jd_text(jd_id)
    if jd_text is None:
        raise HTTPException(404, "没有这个编号的JD")
    if not GLM_KEY:
        raise HTTPException(503, "GLM钥匙未配置：backend/.env 里缺 ZHIPU_API_KEY")
    try:
        draft = ask_glm_to_extract(jd_text)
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
    jd_squeezed = _squeeze(jd_text)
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
    if _get_jd_text(jd_id) is None:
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
    # task-08（D-014 衍生）：驳回提示——把驳回了什么亮出来，手滑当场可见。
    # 只提示、不禁止（D-014：空清单/全保留都是真实结论）；人填理由的输入框是后场想法。
    rejected_items = [
        {"id": it["id"], "description": it["description"]} for it in draft if it["id"] in rejected
    ]
    # 落盘：正式清单写入 data/jds/{编号}-requirements.json（D-011：data/ 不进 git）
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    record = {
        "jd_id": jd_id,
        "confirmed_at": datetime.now().isoformat(timespec="seconds"),
        "kept": len(kept),
        "rejected": len(draft) - len(kept),
        "rejected_items": rejected_items,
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
    if _get_jd_text(jd_id) is None:
        raise HTTPException(404, "没有这个编号的JD")
    raise HTTPException(404, "该JD的要求清单尚未确认（先 extract 再 confirm）")


# ================== task-04：任务清单增删读（W3 骨架） ==================
# 状态机第四态：JD → 草稿 → 确认 → 有任务（仍是单行道，不能跳环）
# 分工（D-012 同款精神）：AI 起草任务卡内容是 W3 后半场的活；
# 本卡只做骨架——任务必须挂在某条「已确认转正」的要求下，带创建时间。
# 两个待追认裁决点（AI 先按建议实现）：
#   ① 任务号牌 T1/T2… 字母序（不是纯数字沿用号牌机）——和 R1/R2 一眼区分
#   ② 没确认要求就建任务 → 404（「你要建任务的那个前提还不存在」，语义准）


def _load_tasks(jd_id: int) -> list[dict]:
    """从磁盘把某编号 JD 的任务柜读出来；柜子不存在就是还没建过任务（空清单）"""
    f = TASKS_DIR / f"{jd_id}-tasks.json"
    if f.exists():
        return json.loads(f.read_text(encoding="utf-8"))["tasks"]
    return []


def _save_tasks(jd_id: int, tasks: list[dict]) -> None:
    """任务柜写回磁盘（沿用 confirm 的落盘写法：data/ 下、UTF-8、缩进 2）"""
    TASKS_DIR.mkdir(parents=True, exist_ok=True)
    (TASKS_DIR / f"{jd_id}-tasks.json").write_text(
        json.dumps({"jd_id": jd_id, "tasks": tasks}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def _next_task_no(tasks: list[dict]) -> int:
    """发号：比柜里现存最大号再大 1（不回收号牌——删了的任务号不复用，防混淆）"""
    if not tasks:
        return 1
    return max(int(t["id"][1:]) for t in tasks) + 1


class TaskIn(BaseModel):
    requirement_id: str
    title: str
    description: str = ""  # 任务卡的背景/交付物说明，可空（骨架阶段先收着，W3 后半场 AI 起草时用）

    @field_validator("requirement_id", "title")
    @classmethod
    def not_empty(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("requirement_id 和 title 都不能为空（description 可空）")
        return value


@app.post("/jd/{jd_id}/tasks")
def create_task(jd_id: int, data: TaskIn):
    """挂靠要求建任务：JD 必须确认过要求（防跳环），要求编号必须在正式清单里（防手滑）"""
    # 第一步：JD 存在吗？库里没有（认库不认内存）且磁盘确认单里也没有，才说没有
    if _get_jd_text(jd_id) is None and not (DATA_DIR / f"{jd_id}-requirements.json").exists():
        raise HTTPException(404, "没有这个编号的JD")
    # 第二步：防跳环——要求清单确认过了吗？没确认过的 JD 不许建任务
    req_file = DATA_DIR / f"{jd_id}-requirements.json"
    if not req_file.exists():
        raise HTTPException(404, "该JD还没有确认过要求（先 extract → confirm 再建任务）")
    # 第三步：防手滑——要挂的要求编号必须是正式清单里真实存在的
    confirmed = json.loads(req_file.read_text(encoding="utf-8"))["items"]
    valid = [it["id"] for it in confirmed]
    if data.requirement_id not in valid:
        raise HTTPException(400, f"没有这个要求编号：{data.requirement_id}；该JD的可用编号：{valid}")
    tasks = _load_tasks(jd_id)
    no = _next_task_no(tasks)
    task = {
        "id": f"T{no}",
        "jd_id": jd_id,
        "requirement_id": data.requirement_id,
        "title": data.title,
        "description": data.description or "",
        "created_at": datetime.now().isoformat(timespec="seconds"),
    }
    tasks.append(task)
    _save_tasks(jd_id, tasks)
    return {"id": task["id"], "requirement_id": task["requirement_id"], "title": task["title"]}


@app.get("/jd/{jd_id}/tasks")
def get_tasks(jd_id: int):
    """读回该 JD 的全部任务；没确认过要求的 JD 读不到任务（防跳环的读侧）"""
    if _get_jd_text(jd_id) is None and not (DATA_DIR / f"{jd_id}-requirements.json").exists():
        raise HTTPException(404, "没有这个编号的JD")
    if not (DATA_DIR / f"{jd_id}-requirements.json").exists():
        raise HTTPException(404, "该JD还没有确认过要求，谈不上有任务")
    return {"jd_id": jd_id, "count": len(_load_tasks(jd_id)), "tasks": _load_tasks(jd_id)}


# ================== task-07：AI 起草任务卡（纯建议，D-018） ==================
# 分工精神（D-012 延伸到任务环节）：GLM 出建议，Zoey 看了满意才拿去 POST /tasks。
# 本接口零副作用：不落盘、不发号、不进草稿柜——返回就是建议本身。


class TaskDraftIn(BaseModel):
    requirement_id: str

    @field_validator("requirement_id")
    @classmethod
    def not_empty(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("requirement_id 不能为空")
        return value


def ask_glm_to_draft_task(requirement: dict, jd_text: str) -> dict:
    """把「这条要求 + JD 全文」交给 GLM，拿回任务卡建议 {title, description}。"""
    system_prompt = (
        "你是求职实训任务设计师。针对给定的岗位要求，设计一个大学生 3~7 天能完成的实训任务。"
        "只输出严格JSON，格式：{\\\"title\\\": \\\"一句话任务名\\\", \\\"description\\\": \\\"三段描述\\\"}。"
        "规则：1) title 不超过 30 字，动词开头、具体可执行；"
        "2) description 必须分三段，每段以【背景】、【做什么】、【交付物】开头；"
        "3)【背景】说清这条要求在真实求职里考什么；"
        "4)【做什么】给出 3~5 个具体步骤；"
        "5)【交付物】列出可检查的成果（文件、代码、文档），能被另一个 AI 按标准评分；"
        "6) 不许编造 JD 里没有的技术栈，任务难度对准该要求的原文。"
    )
    user_content = (
        f"岗位要求（id={requirement['id']}）：{requirement['description']}\n"
        f"JD 原文依据：{requirement['evidence']}\n\n"
        f"JD 全文：\n{jd_text}"
    )
    data = _post_glm(
        {
            "model": GLM_MODEL,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_content},
            ],
            "temperature": 0.4,  # 创作型任务，比拆解（0.2）松一点，但不能放飞
            "response_format": {"type": "json_object"},
        }
    )
    content = data["choices"][0]["message"]["content"]
    content = re.sub(r"^```(?:json)?\s*|\s*```$", "", content.strip()).strip()
    parsed = json.loads(content)
    if not isinstance(parsed, dict) or not str(parsed.get("title", "")).strip():
        raise ValueError("GLM 返回里没有可用的 title")
    return parsed


@app.post("/jd/{jd_id}/task-draft")
def draft_task(jd_id: int, data: TaskDraftIn):
    """给某条已确认要求起草任务卡——纯建议：不落盘、不发号，满意就拿去 POST /tasks"""
    # 校验三连（照抄建任务）：JD 在吗 → 确认过吗 → 编号在清单里吗
    jd_text = _get_jd_text(jd_id)
    if jd_text is None and not (DATA_DIR / f"{jd_id}-requirements.json").exists():
        raise HTTPException(404, "没有这个编号的JD")
    req_file = DATA_DIR / f"{jd_id}-requirements.json"
    if not req_file.exists():
        raise HTTPException(404, "该JD还没有确认过要求（先 extract → confirm 再起草）")
    confirmed = json.loads(req_file.read_text(encoding="utf-8"))["items"]
    valid = [it["id"] for it in confirmed]
    if data.requirement_id not in valid:
        raise HTTPException(400, f"没有这个要求编号：{data.requirement_id}；该JD的可用编号：{valid}")
    requirement = next(it for it in confirmed if it["id"] == data.requirement_id)
    # 需求里可能藏着「JD 在库外、只在磁盘确认单里」的老单（认盘不认内存）——原文拿不到就用确认单凑
    jd_full = jd_text if jd_text is not None else "\n".join(it["evidence"] for it in confirmed)
    try:
        draft = ask_glm_to_draft_task(requirement, jd_full)
    except urllib.error.HTTPError as e:
        raise HTTPException(502, f"GLM接口报错 HTTP {e.code}")
    except TimeoutError as e:
        raise HTTPException(502, f"GLM超时（60秒没回话）：{e}")
    except urllib.error.URLError as e:
        raise HTTPException(502, f"GLM连不上：{e.reason}")
    except (KeyError, ValueError) as e:
        raise HTTPException(502, f"GLM返回解析失败：{type(e).__name__}: {e}")
    return {
        "jd_id": jd_id,
        "requirement_id": data.requirement_id,
        "title": str(draft.get("title", "")).strip(),
        "description": str(draft.get("description", "")).strip(),
        "note": "纯建议（不落盘）：满意就 POST /jd/{编号}/tasks，不满意重新起草",
    }


# ================== task-09：任务提交接口（W5 开场） ==================
# 流水线第五环：JD → 要求 → 任务 → 提交 →（评分，W5 下半场）
# 分工不变（D-012）：提交是 Zoey 亲手交的真作业，机器只管收、记时间、防跳环。
# 设计（本卡两条，沿用 D-017/T 号牌思路）：①S 号牌（S1、S2…与 R/T 一脉相承）；
# ②提交无上限、不提供删除——错交靠重交一次覆盖语义，历史全留着，它是 W5 下半场
# V1/V2/V3「进步曲线」评分的原料（D-002：评估要引用用户原文，先有原文才有评估）。

SUBMISSIONS_DIR = _DATA_ROOT / "submissions"  # 落盘目录，不进 git（D-011）；部署场随数据根走（task-15）


def _load_subs(jd_id: int, task_id: str) -> list[dict]:
    """读某任务的提交柜；柜子不存在=还没交过（空列表）"""
    f = SUBMISSIONS_DIR / f"{jd_id}-{task_id}.json"
    if f.exists():
        return json.loads(f.read_text(encoding="utf-8"))["submissions"]
    return []


def _save_subs(jd_id: int, task_id: str, subs: list[dict]) -> None:
    """提交柜写回磁盘（与 requirements/tasks 同款落盘写法）"""
    SUBMISSIONS_DIR.mkdir(parents=True, exist_ok=True)
    (SUBMISSIONS_DIR / f"{jd_id}-{task_id}.json").write_text(
        json.dumps({"jd_id": jd_id, "task_id": task_id, "submissions": subs}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def _next_sub_no(subs: list[dict]) -> int:
    """发号：比柜里现存最大号再大 1（不回收，与 T 号牌同源 D-017）"""
    if not subs:
        return 1
    return max(int(s["id"][1:]) for s in subs) + 1


class SubmissionIn(BaseModel):
    content: str  # 纯文本作业（D-007：不做文件上传）

    @field_validator("content")
    @classmethod
    def not_empty(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("作业内容不能为空（纯空格也不算交作业）")
        return value


def _guard_task_exists(jd_id: int, task_id: str) -> list[dict]:
    """防跳环四连的前三步：JD 在吗 → 确认过吗 → 任务在柜里吗。
    三关全过返回该 JD 的任务柜，第四步（任务号匹配）由调用方处理报错文案。"""
    if _get_jd_text(jd_id) is None and not (DATA_DIR / f"{jd_id}-requirements.json").exists():
        raise HTTPException(404, "没有这个编号的JD")
    if not (DATA_DIR / f"{jd_id}-requirements.json").exists():
        raise HTTPException(404, "该JD还没有确认过要求，谈不上有任务")
    tasks = _load_tasks(jd_id)
    if not any(t["id"] == task_id for t in tasks):
        raise HTTPException(404, f"没有这个任务编号：{task_id}；现有任务：{[t['id'] for t in tasks] or '（还没建过任务）'}")
    return tasks


@app.post("/jd/{jd_id}/tasks/{task_id}/submissions")
def create_submission(jd_id: int, task_id: str, data: SubmissionIn):
    """交作业：挂在任务下，S1/S2 自增发号，历史全留（进步曲线的原料）"""
    _guard_task_exists(jd_id, task_id)
    subs = _load_subs(jd_id, task_id)
    no = _next_sub_no(subs)
    sub = {
        "id": f"S{no}",
        "jd_id": jd_id,
        "task_id": task_id,
        "content": data.content,
        "created_at": datetime.now().isoformat(timespec="seconds"),
    }
    subs.append(sub)
    _save_subs(jd_id, task_id, subs)
    return {"id": sub["id"], "task_id": task_id, "created_at": sub["created_at"]}


@app.get("/jd/{jd_id}/tasks/{task_id}/submissions")
def get_submissions(jd_id: int, task_id: str):
    """读回该任务的全部提交（按时间排，最早在前——V1 在底、最新在顶的原料顺序）"""
    _guard_task_exists(jd_id, task_id)
    subs = _load_subs(jd_id, task_id)
    return {"jd_id": jd_id, "task_id": task_id, "count": len(subs), "submissions": subs}


# ================== task-10：AI 评分（W5 压轴 · D-002 落地） ==================
# 评分三原则：①亮 rubric（标准先亮出来才打分，不打暗分）②评语必须引用作业原文
# （D-002：评估要引用用户原文——评语里看得见你写的句子，才不是瞎给分）
# ③评分只是建议：只追加（G1/G2…）不删改、不产生任何「通过/转正」效力，完没完成由人定。


def _repair_glm_json(content: str) -> dict | None:
    """修理 GLM 的间歇手滑，尽量就地救活一个 dict；救不活返回 None。
    实测三类坏（留证 /tmp/proofpath-bad-grade.json）：
    ① 数组项之间漏逗号（}{ 应为 },{）；
    ② 评语逐字抄作业原文时，原文里的英文双引号（如 {"msg":"hi"}）被原样带进
       JSON 字符串值、没转义 → 串内裸引号。判别：真正的字符串结束引号后面必然是
       结构符（: 后是键名 / , 后是 "下键": / }]/文末 后一路闭合到 , 或 : 或结尾），
       对不上号的引号＝串内裸引号 → 补 \\ 转义（D-002 优先于 JSON 洁癖：逐字引用一字不丢）。
    ③ 花括号手滑（12-08 实锤：\"rubric\":[...}] 后少了顶层 }，\"total_score\" 悬空）——
       修复①②都救不回时走「提取法」终极兜底：rubric 数组、total_score、summary
       各自抠出来单独解析再拼装——**字段级数据都在，只是外壳碎了**。
    """
    text = re.sub(r"\}\s*\{", "},{", content)  # 手滑①：补漏逗号
    # 手滑④（12-17 留证实锤）：数组壳被丢——"requirements": [{…}]
    # 闭合后，后续元素裸奔成 {…}] {…}]（模型把一个数组吐成了几个独立列表）。
    # 专项修复：删掉元素间多余的 ]（后跟 ,{ 的 ]），把几段列表缝合回一个数组。
    # 只删结构符，内容一字不动；正常 JSON 里 "]," 后面从不出现裸 {（那只在
    # 嵌套数组混合类型时出现，且那种文本能直解、根本到不了修复器——零误伤）。
    text = re.sub(r"\]\s*,?\s*\n?\s*(\{)", r",\n  \1", text)
    out = []
    in_str = False
    buf_start = 0
    i, n = 0, len(text)
    while i < n:
        ch = text[i]
        if not in_str:
            if ch == '"':
                in_str = True
                buf_start = len(out)
            out.append(ch)
            i += 1
            continue
        if ch == "\\":
            out.append(ch)
            if i + 1 < n:
                out.append(text[i + 1])
                i += 1
            i += 1
            continue
        if ch != '"':
            out.append(ch)
            i += 1
            continue
        j = i + 1
        while j < n and text[j] in " \t\r\n":
            j += 1
        nxt = text[j] if j < n else ""
        body = "".join(out[buf_start + 1:])
        if nxt == ":":
            real_end = re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,30}", body) is not None
        elif nxt == ",":
            k = j + 1
            while k < n and text[k] in " \t\r\n":
                k += 1
            m = re.match(r'"[A-Za-z_][A-Za-z0-9_]{0,30}"\s*:', text[k:k + 48]) if k < n else None
            real_end = m is not None
        elif nxt in "}]":
            k = j
            while k < n and text[k] in "}] \t\r\n":
                k += 1
            real_end = k >= n or text[k] in ",:"
        else:
            real_end = nxt == ""
        if real_end:
            in_str = False
            out.append(ch)
        else:
            out.append('\\"')
        i += 1
    repaired = "".join(out)
    try:
        parsed = json.loads(repaired)
        return parsed if isinstance(parsed, dict) else None
    except json.JSONDecodeError:
        pass
    # 手滑③提取法：外壳碎了按字段抠——rubric / total_score / summary 各自解析再拼。
    # 实测复合手滑（12-08）：末项评语缺收尾引号+花括号（…评0分。}] 应为 …评0分。"}]）——
    # 抠数组时把末项补闭合：}] 结尾且前一个字符不是 " 的，在 } 前面补 "。
    try:
        m = re.search(r'"rubric"\s*:\s*(\[[\s\S]*?\])\s*[},]', repaired)
        arr_text = m.group(1) if m else ""
        if arr_text.endswith("}]") and not arr_text[:-2].rstrip().endswith('"'):
            arr_text = arr_text[:-2] + '"}]'
        rubric = json.loads(arr_text) if arr_text else None
        t = re.search(r'"total_score"\s*:\s*(-?\d+)', repaired)
        s = re.search(r'"summary"\s*:\s*"([^"]*)"', repaired)
        if isinstance(rubric, list) and rubric and t:
            return {"rubric": rubric, "total_score": int(t.group(1)),
                    "summary": s.group(1) if s else ""}
    except (json.JSONDecodeError, AttributeError):
        pass
    # 提取法必须在【原始 content】上跑：状态机对「末项缺收尾引号」的样本会把
    # 后续合法键名引号误判成串内裸引号全转义掉（12-08 插桩实锤：repaired 尾部
    # \"total_score\" 被改成 \\\"total_score\\\"）——repaired 已被污染，原始文本才是干净原料。
    try:
        m = re.search(r'"rubric"\s*:\s*(\[[\s\S]*?\])\s*[},]', content)
        arr_text = m.group(1) if m else ""
        if arr_text.endswith("}]") and not arr_text[:-2].rstrip().endswith('"'):
            arr_text = arr_text[:-2] + '"}]'
        rubric = json.loads(arr_text) if arr_text else None
        t = re.search(r'"total_score"\s*:\s*(-?\d+)', content)
        s = re.search(r'"summary"\s*:\s*"([^"]*)"', content)
        if isinstance(rubric, list) and rubric and t:
            return {"rubric": rubric, "total_score": int(t.group(1)),
                    "summary": s.group(1) if s else ""}
    except (json.JSONDecodeError, AttributeError):
        pass
    return None


def ask_glm_to_grade(task: dict, sub: dict) -> dict:
    """把「任务卡 + 作业原文」交给 GLM，拿回严格 JSON 评分。温度 0：评分要稳，不是创作。"""
    system_prompt = (
        "你是求职实训任务的严格评分官。按任务卡标准给提交的作业打分。"
        "只输出严格JSON，格式：{\\\"rubric\\\":[{\\\"id\\\":\\\"C1\\\",\\\"criterion\\\":\\\"评分标准\\\","
        "\\\"max_score\\\":10,\\\"score\\\":数字,\\\"comment\\\":\\\"评语\\\"}],\\\"total_score\\\":数字,"
        "\\\"summary\\\":\\\"一句话总评\\\"}。"
        "规则：1) rubric 固定给 3~5 条，标准必须从任务卡的【背景】【做什么】【交付物】里提炼，不许发明任务卡没有的标准；"
        "作业再差也要给满 3 条、每条如实打分（该 0 分就 0 分——砍条数=把标准藏起来，比低分更糟）；"
        "2) 每条 comment 的开头必须先抄作业原文（用「」括起来，逐字引用5~30字），再解释为什么给这个分；"
        "评语里没有「」引用原文的条目会被视为无效评语——这是硬要求，不许概括，必须抄；"
        "3) score 不超过 max_score，total_score 必须等于各条 score 之和；"
        "4) 作业质量差就如实给低分，不客气、不夸大、不安慰；"
        "5) 作业里没有的内容不许当成有；"
        "6) 评语中绝不要出现英文双引号（会破坏JSON结构），引用一律用「」。"
    )
    user_content = (
        f"任务卡标题：{task.get('title', '')}\n"
        f"任务卡描述：{task.get('description', '')}\n\n"
        f"作业原文：\n{sub['content']}"
    )
    # GLM 会间歇性手滑（①数组项之间漏逗号 ②评语逐字抄原文带进裸英文引号）
    # ——strict 解析失败才动手术修再解析，好响应零改动（详见 _repair_glm_json）
    last_err = None
    for attempt in (1, 2):
        data = _post_glm(
            {
                "model": GLM_MODEL,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_content},
                ],
                "temperature": 0.0,  # 评分要稳定可复跑，不是创作
                "response_format": {"type": "json_object"},
            }
        )
        content = data["choices"][0]["message"]["content"]
        content = re.sub(r"^```(?:json)?\s*|\s*```$", "", content.strip()).strip()
        parsed = None
        try:
            parsed = json.loads(content)
        except json.JSONDecodeError as e:
            last_err = e
            # 留证 + 修理：①漏逗号/裸引号可修（见 _repair_glm_json）；②响应被网络掐断
            # （Unterminated string=数据真丢了）修不回来——都作废进下一发重试
            dump = Path("/tmp/proofpath-bad-grade.json")
            try:
                dump.write_text(content, encoding="utf-8")
            except OSError:
                pass
            try:
                parsed = _repair_glm_json(content)
            except json.JSONDecodeError:
                parsed = None  # 修不好→本轮作废，进下一发重试
        if isinstance(parsed, dict) and "rubric" in parsed:
            # rubric 条数 3~5 只是提示词要求，服务端不强制（pi 复验观察①：要不要硬拦
            # 是 Zoey 的待拍板口径——烂作业 1 条如实低分也是真实结论，硬拦=把 502 打在
            # 低质量作业上，与验收 4「低分但不崩」相反。口径未定，先不拦。）
            return parsed
        if parsed is None and attempt == 1:
            last_err = last_err or ValueError("GLM 返回解析失败")
    raise last_err or ValueError("GLM 返回解析失败（重试后仍无有效 rubric）")


@app.post("/jd/{jd_id}/tasks/{task_id}/submissions/{sub_id}/grade")
def grade_submission(jd_id: int, task_id: str, sub_id: str):
    """AI 按任务卡标准给某次提交打分：亮 rubric、引用原文、给分+总评。
    只追加（G1/G2…可反复评看趋势），不改旧评分；评分只是建议，不产生通过效力。"""
    _guard_task_exists(jd_id, task_id)
    subs = _load_subs(jd_id, task_id)
    sub = next((s for s in subs if s["id"] == sub_id), None)
    if sub is None:
        raise HTTPException(404, f"没有这个提交编号：{sub_id}；现有提交：{[s['id'] for s in subs] or '（还没交过作业）'}")
    task = next(t for t in _load_tasks(jd_id) if t["id"] == task_id)
    try:
        result = ask_glm_to_grade(task, sub)
    except urllib.error.HTTPError as e:
        raise HTTPException(502, f"GLM接口报错 HTTP {e.code}")
    except TimeoutError as e:
        raise HTTPException(502, f"GLM超时（60秒没回话）：{e}")
    except urllib.error.URLError as e:
        raise HTTPException(502, f"GLM连不上：{e.reason}")
    except (KeyError, ValueError) as e:
        raise HTTPException(502, f"GLM返回解析失败：{type(e).__name__}: {e}")
    rubric = result["rubric"]
    # 服务器对账（D-002 防幻觉）：total_score 以代码求和为准——模型报的总数会手滑
    # （实测 5 条加起来 9 它报 11），评分要可对账，账以机器算的为准。
    sum_scores = sum(int(c.get("score", 0)) for c in rubric)
    sum_max = sum(int(c.get("max_score", 0)) for c in rubric)
    grades = sub.setdefault("grades", [])
    grade = {
        "id": f"G{len(grades) + 1}",
        "graded_at": datetime.now().isoformat(timespec="seconds"),
        "rubric": rubric,
        "total_score": sum_scores,  # 代码求和，不信模型报的
        "max_total": sum_max,
        "summary": str(result.get("summary", "")).strip(),
    }
    grades.append(grade)
    _save_subs(jd_id, task_id, subs)
    return {
        "jd_id": jd_id, "task_id": task_id, "submission_id": sub_id,
        "id": grade["id"], "graded_at": grade["graded_at"],
        "rubric": rubric, "total_score": sum_scores,
        "max_total": sum_max,
        "summary": grade["summary"],
        "note": "评分是建议不是判决：完没完成由你定；同一作业可反复评（G1/G2）看稳定性；total_score 由服务器按各条 score 求和，不信模型口算",
    }


# ================== task-12：进步曲线（W6 开场 · D-002 落地） ==================
# 「进步」本身变成证据：把每份提交的最新评分串成轨迹亮出来。
# 口径（师傅代记待 Zoey 追认）：①每份提交取「最新一次评分」当定稿分（一份作业可能
# 评过 G1/G2——旧评分留底在 grades 里可读回，但曲线画的是「作业版本」的进步，
# 不是「评分次数」的波动）；②涨跌只在相邻两份提交之间算（每版比上一版好多少），
# 跨版对比会重复计算同一段进步。


@app.get("/jd/{jd_id}/tasks/{task_id}/progress")
def get_progress(jd_id: int, task_id: str):
    """该任务的评分轨迹：每份提交的最新定稿分，按时间排（最早在前=曲线阅读方向）。
    纯读接口：只拼装已落盘的数据，不产生任何写入。"""
    _guard_task_exists(jd_id, task_id)
    subs = _load_subs(jd_id, task_id)
    points = _progress_points(subs)
    return {"jd_id": jd_id, "task_id": task_id, "count": len(points), "points": points}


def _progress_points(subs: list[dict]) -> list[dict]:
    """提交柜 → 轨迹点（task-12 进步曲线与 task-13 证据卡共用的拼装逻辑，
    口径同源：最新评分定稿 + 相邻涨跌——改这里两处一起变，不抄两份防走样）。"""
    points = []
    for s in subs:  # _load_subs 本身按入柜顺序=时间序
        if not s.get("grades"):  # 交了还没评过——轨迹里跳过（没分的点画不上曲线）
            continue
        latest = s["grades"][-1]  # 最新一次评分=这一版的定稿分
        points.append({
            "sub_id": s["id"],
            "total_score": latest.get("total_score"),
            "max_total": latest.get("max_total"),
            "graded_at": latest.get("graded_at"),
            "summary": latest.get("summary", ""),
        })
    # 相邻涨跌（口径②）：S2 跟 S1 比、S3 跟 S2 比，各比前一份
    for i in range(1, len(points)):
        prev, cur = points[i - 1], points[i]
        if prev["total_score"] is not None and cur["total_score"] is not None:
            diff = cur["total_score"] - prev["total_score"]
            cur["diff"] = diff
            cur["diff_label"] = f"↑+{diff}" if diff > 0 else (f"↓{diff}" if diff < 0 else "=持平")
    return points


# ================== task-13：证据卡导出（W6 收官 · 「进步」变成拿得出手的证据） ==================
# 流水线攒的原料（JD→要求→任务→提交→评分）组装成一张证据卡，给 Zoey 面试/简历引用。
# 里程碑规矩（12-08）：首份真证据卡由 Zoey 亲手导出（前端按钮 task-14），本卡只做接口。
# 三条口径（师傅代记待追认，详见 docs/task-13-evidence-card.md）：
#   ① 卡片只读只拼装：纯 GET、零写入、零 GLM 调用——数据全部来自已落盘的真实记录。
#     证据卡的价值在「真实」，现场编的任何数字都是给简历掺水。
#   ② 定稿分口径沿用 task-12：每份提交取最新一次评分；没评过的如实标「未评」。
#   ③ 卡片不带作业原文：只带标题/分数/评语摘要——学习过程数据不外流，只外带结论（隐私口径）。

@app.get("/jd/{jd_id}/evidence-card")
def get_evidence_card(jd_id: int):
    """该 JD 的证据卡：JD 原文 + 确认过的要求 + 每个任务的评分轨迹 + 汇总数字。
    纯读接口：拼装已落盘的数据，一个字都不现场生成。"""
    jd_text = _get_jd_text(jd_id)
    if jd_text is None:
        raise HTTPException(404, "没有这个编号的JD")
    f = DATA_DIR / f"{jd_id}-requirements.json"
    if not f.exists():
        raise HTTPException(404, "该JD的要求清单尚未确认（先 extract 再 confirm）")
    requirements = json.loads(f.read_text(encoding="utf-8"))

    card_tasks = []
    sum_tasks = sum_subs = sum_graded = sum_improved = 0
    for t in _load_tasks(jd_id):
        subs = _load_subs(jd_id, t["id"])
        progress = _progress_points(subs)  # 同 task-12 口径（共用函数）
        graded = sum(1 for s in subs if s.get("grades"))
        sum_improved += sum(1 for p in progress if p.get("diff", 0) > 0)
        card_tasks.append({
            "task_id": t["id"],
            "requirement_id": t.get("requirement_id"),
            "title": t.get("title"),
            "created_at": t.get("created_at"),
            "submissions_count": len(subs),
            "graded_count": graded,
            "ungraded_count": len(subs) - graded,
            "progress": progress,
        })
        sum_tasks += 1
        sum_subs += len(subs)
        sum_graded += graded

    return {
        "jd": {"id": jd_id, "text": jd_text},
        "requirements": {
            "kept": requirements.get("kept"),
            "confirmed_at": requirements.get("confirmed_at"),
            "items": requirements.get("items", []),
        },
        "tasks": card_tasks,
        "summary": {
            "tasks": sum_tasks,
            "submissions": sum_subs,
            "graded": sum_graded,
            "improved": sum_improved,
        },
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "note": ("证据卡由 ProofPath 自动组装：评分是 AI 按任务卡标准的建议，不是判决；"
                 "分数可复核（每条 rubric 的「」引文都指向你自己的原文）。"),
    }


@app.delete("/jd/{jd_id}/tasks/{task_id}")
def delete_task(jd_id: int, task_id: str):
    """删错建的任务（硬删）；柜里没这个号就如实 404，不装没事发生"""
    tasks = _load_tasks(jd_id)
    remaining = [t for t in tasks if t["id"] != task_id]
    if len(remaining) == len(tasks):
        # 分两种情况说人话：JD 没确认过要求（防跳环同款）vs 单纯删错了号
        if not (DATA_DIR / f"{jd_id}-requirements.json").exists():
            raise HTTPException(404, "该JD还没有确认过要求，谈不上有任务")
        raise HTTPException(404, f"没有这个任务编号：{task_id}；现有任务：{[t['id'] for t in tasks]}")
    _save_tasks(jd_id, remaining)
    # 选A（task-10 裁决，待 Zoey 追认）：删任务连带删作业柜——「同号复活」根治：
    # 发号机只看现存最大号，删 T1 后重建会重发 T1；若旧柜还在，新 T1 会读到旧 T1 的
    # 作业（张冠李戴，评分正是下游受害者）。删任务=「建错了」的低频修复动作，
    # 错建期间的作业是垃圾数据，随柜作废；正常任务的历史永不删（task-09 承诺不变）。
    sub_file = SUBMISSIONS_DIR / f"{jd_id}-{task_id}.json"
    sub_count = 0
    if sub_file.exists():
        subs = json.loads(sub_file.read_text(encoding="utf-8"))["submissions"]
        sub_count = len(subs)
        sub_file.unlink()
    return {"ok": True, "deleted": task_id, "remaining": len(remaining),
            "submissions_purged": sub_count}


# ================== task-15：生产模式——后端把前端 build 产物挂成静态站 ==================
# dev 模式：vite(5173) 代理 /api 转给 8000（vite.config.ts）；生产模式：没有 vite，
# uvicorn 一条命令同时伺服页面+接口，页面和接口同源——CORS 这道关卡天然不存在。
# dist/ 不进 git（.gitignore），部署平台自己跑 npm run build 再起服。
# 挂在文件末尾：路由先注册、静态兜底后挂——FastAPI 按注册顺序匹配，接口永远优先。

DIST = Path(__file__).resolve().parent.parent / "frontend" / "dist"
if DIST.exists():
    # html=True：首页兜底——没命中的路由都回 index.html（单页应用的规矩）
    app.mount("/", StaticFiles(directory=DIST, html=True), name="frontend")
else:
    # 人话报错：不裸崩。本地没 build 过 / 平台漏了 build 步骤，都会走到这
    print(f"[ProofPath] 提示：没找到 {DIST}——生产页面挂不上，只跑接口。")
    print("[ProofPath] 先 cd frontend && npm run build，再起服就有完整页面了。")
