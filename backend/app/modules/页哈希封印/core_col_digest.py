"""页哈希封印 · 原件栏回写器（core_col_digest）。

原件栏三处，缺一即未封：
  1. 迁成核封印列（封印表/迁成核可见的封印世代与证号）
  2. 切轨窗禁改灯（窗.禁改 = 1）
  3. 预拷流水摘要位（预拷流水.页封摘要）

本模块只在调用方给定的事务连接上写原件，不自行提交，
以便与 :mod:`diff_row_digest` 的副本栏写入同生共死——不许各写一半。
"""
from __future__ import annotations

import sqlite3


def 回写原件(
    con: sqlite3.Connection,
    程号: str,
    摘要: str,
    封印世代: int,
    证号: str,
) -> None:
    """把封印三件回写到原件栏（不 commit）。"""
    # 1) 预拷流水摘要位（原件）
    cur = con.execute(
        "UPDATE 预拷流水 SET 页封摘要=? WHERE 程号=? AND 页封摘要 IS NULL",
        (摘要, 程号),
    )
    if cur.rowcount == 0:
        raise RuntimeError("页封-原件-预拷流水摘要位写入失败")
    # 2) 切轨窗禁改灯（原件）——封印完成后切轨窗禁改页
    cur = con.execute(
        "UPDATE 切轨窗 SET 禁改=1 WHERE 程号=? AND 态='合'",
        (程号,),
    )
    if cur.rowcount == 0:
        raise RuntimeError("页封-原件-切轨窗禁改灯写入失败")
    # 3) 迁成核封印列落在封印表（原件总账），由入口统一 INSERT；
    #    这里只回填迁程眉的原件指针，保证「迁程眉封徽」之外原件也有章。
    cur = con.execute(
        "UPDATE 迁程条 SET 封印世代=?, 封印证号=? WHERE 程号=?",
        (封印世代, 证号, 程号),
    )
    if cur.rowcount == 0:
        raise RuntimeError("页封-原件-迁成核封印列写入失败")


def 原件齐否(con: sqlite3.Connection, 程号: str) -> bool:
    """原件栏三处是否都已盖章。"""
    预 = con.execute(
        "SELECT 1 FROM 预拷流水 WHERE 程号=? AND 页封摘要 IS NOT NULL LIMIT 1",
        (程号,),
    ).fetchone()
    窗 = con.execute(
        "SELECT 1 FROM 切轨窗 WHERE 程号=? AND 禁改=1 LIMIT 1",
        (程号,),
    ).fetchone()
    条 = con.execute(
        "SELECT 1 FROM 迁程条 WHERE 程号=? AND 封印证号 IS NOT NULL LIMIT 1",
        (程号,),
    ).fetchone()
    return bool(预 and 窗 and 条)
