"""页封证必须归零 · 清残后证归零、摘要空白、灯灭；重封出新一轮世代与新证。"""
from __future__ import annotations

from app import service
from app.db import connect
from app.modules.页哈希封印 import 态无, 态绿


def _证数(程号: str) -> int:
    con = connect()
    n = con.execute("SELECT COUNT(*) c FROM 封印证 WHERE 程号=?", (程号,)).fetchone()["c"]
    con.close()
    return n


def test_清残后证归零且摘要空白灯灭(一成迁程):
    程号, _ = 一成迁程
    r = service.页封印(程号)
    assert r["ok"] is True
    assert _证数(程号) == 1

    q = service.页封清残(程号)
    assert q["ok"] is True

    # 证归零
    assert _证数(程号) == 0
    态 = service.页封态(程号)["封态"]
    assert 态["状态"] == 态无
    assert 态["封印证"] is None
    # 摘要退回空白
    assert 态["副本栏"]["页差帘摘要"] is None
    assert 态["原件栏"]["预拷流水摘要位"] is None
    # 禁改灯灭
    assert 态["原件栏"]["切轨窗禁改灯"] is False

    con = connect()
    窗 = con.execute("SELECT 禁改 FROM 切轨窗 WHERE 程号=?", (程号,)).fetchone()["禁改"]
    徽 = con.execute("SELECT 封徽 FROM 迁程条 WHERE 程号=?", (程号,)).fetchone()["封徽"]
    con.close()
    assert 窗 == 0
    assert 徽 is None


def test_重封世代递增且新证不与旧证同号(一成迁程):
    程号, _ = 一成迁程
    第一次 = service.页封印(程号)
    旧证 = 第一次["证号"]
    旧世代 = 第一次["封印世代"]
    service.页封清残(程号)

    第二次 = service.页封印(程号)
    assert 第二次["ok"] is True
    assert 第二次["证号"] != 旧证
    assert 第二次["封印世代"] == 旧世代 + 1
    assert 第二次["封态"]["状态"] == 态绿
    # 旧证已归零，库里只剩新证
    assert _证数(程号) == 1


def test_卸净连封印表一并清空(一成迁程):
    程号, _ = 一成迁程
    service.页封印(程号)
    assert _证数(程号) >= 1
    service.迁面卸净()
    con = connect()
    n = con.execute("SELECT COUNT(*) c FROM 封印证").fetchone()["c"]
    世代 = con.execute("SELECT 值 FROM 元 WHERE 键='封印世代'").fetchone()["值"]
    con.close()
    assert n == 0
    assert 世代 == "0"
