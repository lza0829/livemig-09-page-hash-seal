from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app import service

api = APIRouter(prefix="/api")


class 开迁体(BaseModel):
    机号: str = "机甲"
    源宿: str = "宿甲"
    对端宿: str = "宿乙"


class 程号体(BaseModel):
    程号: str | None = None


class 封印体(BaseModel):
    程号: str | None = None
    故障点: str | None = None


class 改页体(BaseModel):
    程号: str
    源页账: int


class 撕证体(BaseModel):
    程号: str


@api.get("/健康")
def 健康():
    return {"ok": True, "名": "活迁"}


@api.get("/总览")
def 总览():
    return service.总览()


@api.get("/迁成核")
def 迁成核():
    return service.迁成核()


@api.post("/迁面卸净")
def 迁面卸净():
    return service.迁面卸净()


@api.post("/纳入客机")
def 纳入客机():
    return service.纳入客机()


@api.post("/开迁程")
def 开迁程(body: 开迁体):
    return service.开迁程(body.机号, body.源宿, body.对端宿)


@api.post("/追赶一轮")
def 追赶一轮(body: 程号体 = 程号体()):
    return service.追赶一轮(body.程号)


@api.post("/开窗切轨")
def 开窗切轨(body: 程号体 = 程号体()):
    return service.开窗切轨(body.程号)


@api.post("/对端认领起卷")
def 对端认领起卷(body: 程号体 = 程号体()):
    return service.对端认领起卷(body.程号)


@api.post("/零一主链")
def 零一主链():
    return service.零一主链()


@api.post("/页封印")
def 页封印(body: 封印体 = 封印体()):
    return service.页封印(body.程号, body.故障点)


@api.post("/页封清残")
def 页封清残(body: 程号体 = 程号体()):
    return service.页封清残(body.程号)


@api.post("/页封撕证")
def 页封撕证(body: 撕证体):
    return service.页封撕证(body.程号)


@api.post("/页封改页")
def 页封改页(body: 改页体):
    return service.页封改页(body.程号, body.源页账)


@api.get("/页封态")
def 页封态(程号: str | None = None):
    return service.页封态(程号)


@api.get("/页封导出")
def 页封导出(程号: str | None = None):
    return service.页封导出(程号)
