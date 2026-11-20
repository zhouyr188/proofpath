# ProofPath 后端入口 —— W1：只有一个 /health 心跳接口
from datetime import datetime

from fastapi import FastAPI, HTTPException

# 应用名和版本写在一个地方，以后升级只改这里
APP_NAME = "ProofPath"
APP_VERSION = "0.1.0"

# 创建一个 FastAPI 应用实例，起名 app（后面所有接口都挂在它身上）
app = FastAPI(title=APP_NAME)
from pydantic import BaseModel, field_validator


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


jds: dict[int, str] = {}
next_id = 1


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
        raise HTTPException(404,"没有这个编号的JD")
    return {"id":jd_id, "text": jds[jd_id]}