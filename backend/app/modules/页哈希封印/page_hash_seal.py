"""页哈希封印 · 空桩入口（page_hash_seal）。

公证件盖在复写纸上，原件仍空白——本模块就是那台让「原件栏」和「副本栏」
同生共死的封印机。

副本栏（复写纸）：页差帘.摘要（diff_row_digest 写帘行）、迁程条.封徽。
原件栏（正本）：  迁成核封印列、切轨窗.禁改 禁改灯、预拷流水.页封摘要
                  （core_col_digest 回写核列）。
封印证：          封印证表，含 程号、摘要、封印世代、证号。

铁律
----
* 两路写入在同一个 ``BEGIN IMMEDIATE`` 事务里，最后一步才 commit；
  任一点抛错或进程被杀，SQLite 自动回滚，半枚印都不留（摘要退回空白）。
* 无封印证时，切轨窗禁改灯绝不亮。
* 两条封印路真双线程对撞，只认失败闭（``页封-对撞闭``），不允许各写一半。
* 撕证改页 → 重算摘要对不上 → ``page_seal_torn`` 红；清完再封 → 绿。
"""
from __future__ import annotations

import sqlite3

from app.db import connect, rows
from app.modules.页哈希封印 import core_col_digest, diff_row_digest

# ---- 状态机（机读码固定，勿改名）----
态绿 = "page_seal_ok"      # 整封可核：原件栏+副本栏+证齐全且摘要可核
态红 = "page_seal_torn"    # 只盖副本/撕证改页：两边对不上
态无 = "page_seal_empty"   # 未封：原件空白，禁改灯灭

# 错码前缀固定为「页封」，半齐错码固定为「封印半齐」。
错_半齐 = "页封-封印半齐"
错_对撞 = "页封-对撞闭"
错_无页集 = "页封-无待封页集"
错_禁改 = "页封-禁改"
错_已封 = "页封-已封"


# ---------------------------------------------------------------- 待封页集
def 待封页集(con: sqlite3.Connection, 程号: str) -> list[dict]:
    """seed 视角的待封页集：该迁程页差帘上的页账行。"""
    return rows(
        con,
        "SELECT 帘号,程号,源页账,对端页账,差数 FROM 页差帘 WHERE 程号=? ORDER BY 帘号",
        (程号,),
    )


def _下一世代(con: sqlite3.Connection) -> int:
    row = con.execute("SELECT 值 FROM 元 WHERE 键='封印世代'").fetchone()
    return int(row["值"]) + 1 if row else 1


def _下一证号(con: sqlite3.Connection, 世代: int) -> str:
    # 证号随单调封印世代走：清残删掉旧证后，重封也绝不复用旧证号。
    return f"证{世代:03d}"


# ---------------------------------------------------------------- 封态核对
def 封态(con: sqlite3.Connection, 程号: str) -> dict:
    """核对单个迁程的封印，返回原件栏/副本栏分列的状态。"""
    帘 = rows(con, "SELECT * FROM 页差帘 WHERE 程号=? ORDER BY 帘号", (程号,))
    条 = rows(con, "SELECT * FROM 迁程条 WHERE 程号=?", (程号,))
    证 = rows(con, "SELECT * FROM 封印证 WHERE 程号=? ORDER BY 证号 DESC LIMIT 1", (程号,))
    窗 = rows(con, "SELECT * FROM 切轨窗 WHERE 程号=? ORDER BY 窗号 DESC LIMIT 1", (程号,))
    预 = rows(con, "SELECT * FROM 预拷流水 WHERE 程号=? ORDER BY 流水号 DESC LIMIT 1", (程号,))

    副本摘要 = 帘[0]["摘要"] if 帘 and 帘[0]["摘要"] else None
    封徽 = 条[0]["封徽"] if 条 and 条[0]["封徽"] else None
    原件摘要 = 预[0]["页封摘要"] if 预 and 预[0]["页封摘要"] else None
    窗禁改 = bool(窗 and 窗[0]["禁改"] == 1)
    原件列齐 = core_col_digest.原件齐否(con, 程号)
    副本齐 = 副本摘要 is not None and 封徽 is not None

    # 重算当前页账摘要（撕证改页会让它和证面摘要对不上）。
    现摘要 = diff_row_digest.帘行摘要(
        帘[0]["源页账"], 帘[0]["对端页账"], 帘[0]["差数"],
    ) if 帘 else None

    # 只有态='封' 的证才算有效封印证；态='撕' 的残证不算数。
    证在 = bool(证) and 证[0]["态"] == "封"
    证摘要 = 证[0]["摘要"] if 证在 else None
    摘要可核 = 证在 and 现摘要 is not None and 现摘要 == 证摘要 == 副本摘要 == 原件摘要
    # 无有效封印证时，禁改灯禁亮（即便窗列残留禁改=1，也按灭呈现并判红）。
    禁改灯 = 窗禁改 and 证在

    out = {
        "程号": 程号,
        "状态": 态无,
        "颜色": "灭",
        "page_seal_ok": False,
        "page_seal_torn": False,
        "摘要可核": bool(摘要可核),
        "封印证": 证[0] if 证在 else None,
        "原件栏": {
            "迁成核封印列": (条[0]["封印证号"] if 条 and 条[0]["封印证号"] else None),
            "切轨窗禁改灯": 禁改灯,
            "预拷流水摘要位": 原件摘要,
            "齐": 原件列齐 and 证在,
        },
        "副本栏": {
            "页差帘摘要": 副本摘要,
            "迁程眉封徽": 封徽,
            "齐": 副本齐,
        },
        "现摘要": 现摘要,
    }

    if 摘要可核 and 原件列齐 and 副本齐 and 窗禁改:
        out.update(状态=态绿, 颜色="绿", page_seal_ok=True)
    elif 副本齐 or 原件列齐 or bool(证):
        # 有任何一边盖了章却凑不齐整封，或证被撕/页被改 → 红（只盖副本即此态）。
        out.update(状态=态红, 颜色="红", page_seal_torn=True)
    else:
        # 真未封：禁改灯必须灭，不许装绿。
        out["原件栏"]["切轨窗禁改灯"] = False
    return out


def 全量封态(con: sqlite3.Connection) -> list[dict]:
    程号s = [r["程号"] for r in rows(con, "SELECT DISTINCT 程号 FROM 迁程条 ORDER BY 程号")]
    return [封态(con, c) for c in 程号s]


# ---------------------------------------------------------------- 封印
def 封印(程号: str | None = None, 故障点: str | None = None) -> dict:
    """双路原子封印。故障点供半写/对撞脚本注入，正常调用留空。"""
    con = connect()
    # 切 autocommit：全程手动 BEGIN IMMEDIATE/COMMIT/ROLLBACK，
    # 避免 sqlite3 隐式事务与显式 BEGIN 相撞。
    con.isolation_level = None
    # 对撞即报 database is locked，不靠等待；失败闭由下面统一归类。
    con.execute("PRAGMA busy_timeout=0")
    try:
        if 程号 is None:
            活 = rows(
                con,
                "SELECT 程号 FROM 迁程条 WHERE 态='成' ORDER BY 程号 DESC LIMIT 1",
            )
            if not 活:
                return {"ok": False, "err": 错_无页集}
            程号 = 活[0]["程号"]

        页集 = 待封页集(con, 程号)
        if not 页集:
            return {"ok": False, "err": 错_无页集}

        # 重封前必须是干净的：红/半枚状态先清残，不允许在半截印上再盖。
        当下 = 封态(con, 程号)
        if 当下["page_seal_ok"]:
            return {"ok": False, "err": 错_已封, "封态": 当下}
        if 当下["状态"] == 态红:
            清残(con, 程号)

        摘要 = diff_row_digest.帘行摘要(
            页集[0]["源页账"], 页集[0]["对端页账"], 页集[0]["差数"],
        )

        try:
            con.execute("BEGIN IMMEDIATE")
        except sqlite3.OperationalError:
            # 两条封印路真线程对撞：抢不到写锁即失败闭，不硬闯。
            return {"ok": False, "err": 错_对撞, "程号": 程号}

        try:
            世代 = _下一世代(con)
            证号 = _下一证号(con, 世代)
            算法名 = diff_row_digest.取算法名()

            # 全局封印世代随本次封印推进（清残不回退，保证证号不复用）。
            con.execute("UPDATE 元 SET 值=? WHERE 键='封印世代'", (str(世代),))

            # —— 副本栏：摘要跟页差帘行写入，迁程眉封徽点亮 ——
            con.execute(
                "UPDATE 页差帘 SET 摘要=?, 封印世代=?, 封印证号=? WHERE 程号=?",
                (摘要, 世代, 证号, 程号),
            )
            con.execute(
                "UPDATE 迁程条 SET 封徽=? WHERE 程号=?",
                ("绿", 程号),
            )
            if 故障点 == "副本后":
                # 印油只洇到复写纸半边：此刻进程当被杀，事务未提交 → 自动回滚。
                raise RuntimeError(错_半齐)

            # —— 原件栏：核列回写（预拷摘要位/切轨窗禁改灯/迁成核封印列）——
            core_col_digest.回写原件(con, 程号, 摘要, 世代, 证号)
            if 故障点 == "原件后":
                raise RuntimeError(错_半齐)

            # —— 封印证：程号、摘要、封印世代、证号 ——
            con.execute(
                "INSERT INTO 封印证(证号,程号,摘要,封印世代,算法名,候号,态) "
                "VALUES (?,?,?,?,?,?,?)",
                (证号, 程号, 摘要, 世代, 算法名, 证号, "封"),
            )
            if 故障点 == "证半":
                raise RuntimeError(错_半齐)

            con.commit()
        except Exception as e:
            # 任一点失败：整笔回滚，副本/原件都退回空白，半枚印不留。
            撞锁 = isinstance(e, sqlite3.OperationalError) and "locked" in str(e).lower()
            if 撞锁:
                错码 = 错_对撞
            elif 故障点:
                错码 = 错_半齐
            else:
                错码 = f"页封-{type(e).__name__}"
            con.rollback()
            return {
                "ok": False,
                "err": 错码,
                "程号": 程号,
                "故障点": 故障点,
                "封态": 封态(con, 程号),
            }
        态 = 封态(con, 程号)
        return {
            "ok": True,
            "程号": 程号,
            "证号": 证号,
            "封印世代": 世代,
            "摘要": 摘要,
            "算法名": 算法名,
            "封态": 态,
        }
    finally:
        con.close()


# ---------------------------------------------------------------- 清残
def 清残(con: sqlite3.Connection | None = None, 程号: str | None = None) -> dict:
    """清掉半写/撕证残留：封印列全退回空白，残证归零。禁改灯保持灭。"""
    own = con is None
    if own:
        con = connect()
    try:
        if 程号 is None:
            程s = [r["程号"] for r in rows(con, "SELECT DISTINCT 程号 FROM 迁程条")]
        else:
            程s = [程号]
        for c in 程s:
            con.execute("DELETE FROM 封印证 WHERE 程号=?", (c,))
            con.execute(
                "UPDATE 页差帘 SET 摘要=NULL, 封印世代=NULL, 封印证号=NULL WHERE 程号=?",
                (c,),
            )
            con.execute(
                "UPDATE 迁程条 SET 封徽=NULL, 封印世代=NULL, 封印证号=NULL WHERE 程号=?",
                (c,),
            )
            con.execute("UPDATE 切轨窗 SET 禁改=0 WHERE 程号=?", (c,))
            con.execute("UPDATE 预拷流水 SET 页封摘要=NULL WHERE 程号=?", (c,))
        if own:
            con.commit()
        return {"ok": True, "清残程": 程s}
    finally:
        if own:
            con.close()


# ---------------------------------------------------------------- 撕证 / 改页
def 只盖副本(程号: str) -> dict:
    """故障注入：只在副本栏盖章（页差帘摘要+迁程眉封徽），原件栏全空白。

    复刻开篇病态「公证件盖在复写纸上，原件仍空白」。
    正常封印流程永远走不到这里；仅供半截/对撞测试构造 page_seal_torn。
    """
    con = connect()
    con.isolation_level = None
    try:
        页集 = 待封页集(con, 程号)
        if not 页集:
            return {"ok": False, "err": 错_无页集}
        摘要 = diff_row_digest.帘行摘要(
            页集[0]["源页账"], 页集[0]["对端页账"], 页集[0]["差数"],
        )
        世代 = _下一世代(con)
        证号 = _下一证号(con, 世代)
        con.execute(
            "UPDATE 页差帘 SET 摘要=?, 封印世代=?, 封印证号=? WHERE 程号=?",
            (摘要, 世代, 证号, 程号),
        )
        con.execute("UPDATE 迁程条 SET 封徽='绿' WHERE 程号=?", (程号,))
        # 故意不写 预拷摘要位 / 切轨窗禁改灯 / 封印证 —— 原件仍空白。
        return {"ok": True, "程号": 程号, "封态": 封态(con, 程号)}
    finally:
        con.close()


def 撕封印证(程号: str) -> dict:
    """模拟撕掉封印证（证面被毁），页账暂未动——供撕证改页测试。"""
    con = connect()
    try:
        cur = con.execute("UPDATE 封印证 SET 态='撕' WHERE 程号=? AND 态='封'", (程号,))
        con.commit()
        return {"ok": cur.rowcount > 0, "程号": 程号}
    finally:
        con.close()


def 改页账(程号: str, 源页账: int) -> dict:
    """经切轨窗改页账。封印完整（绿、禁改灯亮）时拒改；否则放行。"""
    con = connect()
    try:
        态 = 封态(con, 程号)
        if 态["page_seal_ok"] and 态["原件栏"]["切轨窗禁改灯"]:
            return {"ok": False, "err": 错_禁改, "程号": 程号, "封态": 态}
        帘 = rows(con, "SELECT 帘号,对端页账 FROM 页差帘 WHERE 程号=? ORDER BY 帘号", (程号,))
        if not 帘:
            return {"ok": False, "err": 错_无页集, "程号": 程号}
        对端 = int(帘[0]["对端页账"])
        con.execute(
            "UPDATE 页差帘 SET 源页账=?, 差数=? WHERE 帘号=?",
            (int(源页账), abs(int(源页账) - 对端), 帘[0]["帘号"]),
        )
        con.commit()
        return {"ok": True, "程号": 程号, "改后封态": 封态(con, 程号)}
    finally:
        con.close()


# ---------------------------------------------------------------- 导出
def 导出(程号: str | None = None) -> dict:
    """按 摘要、封印世代、证号、程号 排序导出；算法名随件可导出。"""
    con = connect()
    try:
        sql = "SELECT 摘要,封印世代,证号,程号,算法名,态 FROM 封印证"
        args: tuple = ()
        if 程号 is not None:
            sql += " WHERE 程号=?"
            args = (程号,)
        sql += " ORDER BY 摘要, 封印世代, 证号, 程号"
        件 = rows(con, sql, args)
        return {
            "ok": True,
            "算法名": diff_row_digest.取算法名(),
            "件数": len(件),
            "件": 件,
        }
    finally:
        con.close()
