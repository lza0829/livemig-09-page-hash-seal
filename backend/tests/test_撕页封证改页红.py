"""撕页封证改页红 · 绿封禁改；撕证或改页后摘要对不上即 page_seal_torn。"""
from __future__ import annotations

from app import service
from app.modules.页哈希封印 import 态绿, 态红


def test_绿封下切轨窗改页被拒(一成迁程):
    程号, _ = 一成迁程
    service.页封印(程号)
    r = service.页封改页(程号, 1234)
    assert r["ok"] is False
    assert r["err"] == "页封-禁改"
    # 仍是绿
    assert service.页封态(程号)["封态"]["状态"] == 态绿


def test_撕证后转红且灯灭(一成迁程):
    程号, _ = 一成迁程
    service.页封印(程号)
    s = service.页封撕证(程号)
    assert s["ok"] is True

    态 = service.页封态(程号)["封态"]
    assert 态["状态"] == 态红
    assert 态["page_seal_torn"] is True
    assert 态["摘要可核"] is False
    # 证被撕，整封不成立 → 禁改灯不得再亮
    assert 态["原件栏"]["切轨窗禁改灯"] is False


def test_清残后改页再封为绿(一成迁程):
    程号, _ = 一成迁程
    service.页封印(程号)
    service.页封撕证(程号)
    assert service.页封态(程号)["封态"]["状态"] == 态红

    service.页封清残(程号)
    # 未封态可改页
    改 = service.页封改页(程号, 7777)
    assert 改["ok"] is True

    # 对改后的页重新封印 → 绿，且新证摘要等于改后重算摘要
    r = service.页封印(程号)
    assert r["ok"] is True, r
    态 = r["封态"]
    assert 态["状态"] == 态绿
    assert 态["摘要可核"] is True
    assert 态["封印证"]["摘要"] == 态["现摘要"] == 态["副本栏"]["页差帘摘要"]


def test_改页后旧证摘要对不上即红(一成迁程):
    程号, _ = 一成迁程
    封 = service.页封印(程号)
    旧摘要 = 封["摘要"]
    service.页封清残(程号)

    # 未封时改页
    assert service.页封改页(程号, 4242)["ok"] is True
    # 再封得到新摘要（不同于旧摘要）
    新 = service.页封印(程号)
    assert 新["摘要"] != 旧摘要
    assert 新["封态"]["状态"] == 态绿

    # 模拟撕证后改页：清残→封→撕证→改页，应红
    service.页封清残(程号)
    service.页封印(程号)
    service.页封撕证(程号)
    改 = service.页封改页(程号, 5555)
    assert 改["ok"] is True
    态 = service.页封态(程号)["封态"]
    assert 态["状态"] == 态红
    assert 态["摘要可核"] is False
