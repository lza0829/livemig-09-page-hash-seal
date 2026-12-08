"""页封摘要可核 · 整封后两栏齐全、灯亮、摘要三处同值且可重算。"""
from __future__ import annotations

from app import service
from app.db import connect, rows
from app.modules.页哈希封印 import diff_row_digest, 态绿


def _跑到成(机号: str, 源宿: str, 对端宿: str) -> str:
    a = service.开迁程(机号, 源宿, 对端宿)
    assert a["ok"], a
    程号 = a["程号"]
    b = service.追赶一轮(程号)
    while b.get("ok") and b.get("收敛") != "是":
        b = service.追赶一轮(程号)
    assert service.开窗切轨(程号)["ok"]
    assert service.对端认领起卷(程号)["ok"]
    return 程号


def test_整封后两栏齐全且摘要可核(一成迁程):
    程号, _ = 一成迁程
    r = service.页封印(程号)
    assert r["ok"] is True, r
    态 = r["封态"]

    # 机读状态码
    assert 态["状态"] == 态绿
    assert 态["page_seal_ok"] is True
    assert 态["page_seal_torn"] is False
    assert 态["颜色"] == "绿"
    assert 态["摘要可核"] is True

    # 原件栏三处齐
    原 = 态["原件栏"]
    assert 原["齐"] is True
    assert 原["迁成核封印列"] == r["证号"]
    assert 原["切轨窗禁改灯"] is True
    assert 原["预拷流水摘要位"] == r["摘要"]

    # 副本栏两处齐
    副 = 态["副本栏"]
    assert 副["齐"] is True
    assert 副["页差帘摘要"] == r["摘要"]
    assert 副["迁程眉封徽"] == "绿"

    # 摘要可核：用导出的算法名重算，必须等于证面摘要
    con = connect()
    帘 = rows(con, "SELECT 源页账,对端页账,差数 FROM 页差帘 WHERE 程号=?", (程号,))[0]
    con.close()
    重算 = diff_row_digest.帘行摘要(帘["源页账"], 帘["对端页账"], 帘["差数"])
    assert 重算 == r["摘要"]
    assert diff_row_digest.取算法名() == r["算法名"]

    # 封印证四件：程号、摘要、封印世代、证号
    证 = 态["封印证"]
    assert 证["程号"] == 程号
    assert 证["摘要"] == r["摘要"]
    assert 证["封印世代"] == r["封印世代"]
    assert 证["证号"] == r["证号"]
    assert 证["态"] == "封"


def test_封印完成后切轨窗禁改页(一成迁程):
    程号, _ = 一成迁程
    service.页封印(程号)
    # 封印在，禁改灯亮 → 改页被拒
    r = service.页封改页(程号, 999999)
    assert r["ok"] is False
    assert r["err"] == "页封-禁改"


def test_无封印证时禁改灯不亮(一成迁程):
    程号, _ = 一成迁程
    态 = service.页封态(程号)["封态"]
    assert 态["page_seal_ok"] is False
    assert 态["原件栏"]["切轨窗禁改灯"] is False


def test_算法名与导出(一成迁程):
    程号, _ = 一成迁程
    service.页封印(程号)
    导 = service.页封导出(程号)
    assert 导["ok"] is True
    assert 导["算法名"] == diff_row_digest.取算法名()
    assert 导["件数"] == 1
    件 = 导["件"][0]
    # 导出按 摘要、封印世代、证号、程号 出件
    assert set(件.keys()) >= {"摘要", "封印世代", "证号", "程号", "算法名"}
    assert 件["程号"] == 程号


def test_邻程改页碰不得本封摘要(一成迁程):
    甲程, _ = 一成迁程
    service.页封印(甲程)
    本摘要 = service.页封态(甲程)["封态"]["封印证"]["摘要"]

    # 另起一条邻程（机乙），跑到成，但不封印
    乙程 = _跑到成("机乙", "宿丙", "宿丁")
    # 邻程未封，允许改页
    改 = service.页封改页(乙程, 8888)
    assert 改["ok"] is True, 改

    # 本封摘要与绿态纹丝不动
    态甲 = service.页封态(甲程)["封态"]
    assert 态甲["page_seal_ok"] is True
    assert 态甲["摘要可核"] is True
    assert 态甲["封印证"]["摘要"] == 本摘要
    assert 态甲["封印证"]["摘要"] == 态甲["副本栏"]["页差帘摘要"]
