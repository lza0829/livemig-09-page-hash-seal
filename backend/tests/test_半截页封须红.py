"""半截页封须红 · 半枚印即 page_seal_torn；故障注入须整笔回滚不留半印。"""
from __future__ import annotations

from app import service
from app.db import connect, rows
from app.modules.页哈希封印 import page_hash_seal, 态红, 态绿, 态无


def test_只盖副本即红且原件空白(一成迁程):
    程号, _ = 一成迁程
    r = page_hash_seal.只盖副本(程号)
    assert r["ok"] is True
    态 = r["封态"]

    # 副本有章、原件空白 → 半截，红
    assert 态["状态"] == 态红
    assert 态["page_seal_torn"] is True
    assert 态["page_seal_ok"] is False
    assert 态["颜色"] == "红"
    assert 态["副本栏"]["齐"] is True
    assert 态["原件栏"]["齐"] is False

    # 原件空白时，禁改灯不许亮（不许熄着装没看见 → 它就是该灭，且态为红）
    assert 态["原件栏"]["切轨窗禁改灯"] is False
    assert 态["原件栏"]["预拷流水摘要位"] is None
    assert 态["原件栏"]["迁成核封印列"] is None

    # 无封印证
    assert 态["封印证"] is None

    con = connect()
    证数 = con.execute("SELECT COUNT(*) c FROM 封印证 WHERE 程号=?", (程号,)).fetchone()["c"]
    窗禁 = con.execute("SELECT 禁改 FROM 切轨窗 WHERE 程号=?", (程号,)).fetchone()["禁改"]
    con.close()
    assert 证数 == 0
    assert 窗禁 == 0


def test_清残后再封为绿(一成迁程):
    程号, _ = 一成迁程
    page_hash_seal.只盖副本(程号)
    assert service.页封态(程号)["封态"]["状态"] == 态红

    # 清残
    q = service.页封清残(程号)
    assert q["ok"] is True
    中 = service.页封态(程号)["封态"]
    assert 中["状态"] == 态无
    assert 中["原件栏"]["切轨窗禁改灯"] is False
    assert 中["副本栏"]["页差帘摘要"] is None

    # 再封 → 绿
    r = service.页封印(程号)
    assert r["ok"] is True, r
    assert r["封态"]["状态"] == 态绿
    assert r["封态"]["原件栏"]["切轨窗禁改灯"] is True


def test_故障注入三处都整笔回滚(一成迁程):
    程号, _ = 一成迁程
    for 点 in ("副本后", "原件后", "证半"):
        # 每个故障点都从干净态开始
        service.页封清残(程号)
        r = service.页封印(程号, 故障点=点)
        assert r["ok"] is False
        assert r["err"] == "页封-封印半齐"

        # 半写不得留下半枚印：摘要退回空白，两栏皆空，灯灭
        态 = service.页封态(程号)["封态"]
        assert 态["状态"] == 态无, (点, 态)
        assert 态["副本栏"]["页差帘摘要"] is None
        assert 态["副本栏"]["迁程眉封徽"] is None
        assert 态["原件栏"]["预拷流水摘要位"] is None
        assert 态["原件栏"]["切轨窗禁改灯"] is False

        con = connect()
        证 = rows(con, "SELECT * FROM 封印证 WHERE 程号=?", (程号,))
        帘 = rows(con, "SELECT 摘要 FROM 页差帘 WHERE 程号=?", (程号,))
        con.close()
        assert 证 == []
        assert all(x["摘要"] is None for x in 帘)

    # 清完（本就干净）再封 → 绿
    r = service.页封印(程号)
    assert r["ok"] is True
    assert r["封态"]["状态"] == 态绿


def test_在红态上直接封印会先清残再成绿(一成迁程):
    程号, _ = 一成迁程
    page_hash_seal.只盖副本(程号)
    # 不手动清残，直接再封：入口须自行清残，结果为绿
    r = service.页封印(程号)
    assert r["ok"] is True, r
    assert r["封态"]["状态"] == 态绿
    assert r["封态"]["摘要可核"] is True
