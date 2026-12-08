from __future__ import annotations

import os
from pathlib import Path

from app.db import connect, data_dir


DDL = """
CREATE TABLE IF NOT EXISTS 元(键 TEXT PRIMARY KEY, 值 TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS 客机档(
  机号 TEXT PRIMARY KEY, 名文 TEXT, 内存页估 INTEGER, 态 TEXT
);
CREATE TABLE IF NOT EXISTS 迁程条(
  程号 TEXT PRIMARY KEY, 机号 TEXT, 源宿 TEXT, 对端宿 TEXT, 世代 INTEGER, 态 TEXT
);
CREATE TABLE IF NOT EXISTS 预拷流水(
  流水号 TEXT PRIMARY KEY, 程号 TEXT, 轮次 INTEGER, 页数 INTEGER, 字节估 INTEGER,
  页封摘要 TEXT
);
CREATE TABLE IF NOT EXISTS 脏页环(
  环号 TEXT PRIMARY KEY, 程号 TEXT, 迭代 INTEGER, 脏页数 INTEGER, 收敛 TEXT
);
CREATE TABLE IF NOT EXISTS 切轨窗(
  窗号 TEXT PRIMARY KEY, 程号 TEXT, 停机毫秒 INTEGER, 态 TEXT,
  禁改 INTEGER DEFAULT 0
);
CREATE TABLE IF NOT EXISTS 认领席(
  席号 TEXT PRIMARY KEY, 程号 TEXT, 对端卷号 TEXT, 态 TEXT
);
CREATE TABLE IF NOT EXISTS 页差帘(
  帘号 TEXT PRIMARY KEY, 程号 TEXT, 源页账 INTEGER, 对端页账 INTEGER, 差数 INTEGER,
  摘要 TEXT, 封印世代 INTEGER, 封印证号 TEXT
);
CREATE TABLE IF NOT EXISTS 封印证(
  证号 TEXT PRIMARY KEY, 程号 TEXT, 摘要 TEXT, 封印世代 INTEGER,
  算法名 TEXT, 候号 TEXT, 态 TEXT
);
CREATE TABLE IF NOT EXISTS 空桩名录(名 TEXT PRIMARY KEY);
"""

# 既有库的幂等加列（CREATE TABLE IF NOT EXISTS 不会改已存在的表）。
_迁移列 = [
    ("预拷流水", "页封摘要", "TEXT"),
    ("切轨窗", "禁改", "INTEGER DEFAULT 0"),
    ("页差帘", "摘要", "TEXT"),
    ("页差帘", "封印世代", "INTEGER"),
    ("页差帘", "封印证号", "TEXT"),
    ("迁程条", "封徽", "TEXT"),
    ("迁程条", "封印世代", "INTEGER"),
    ("迁程条", "封印证号", "TEXT"),
]


def _迁移(con) -> None:
    for 表, 列, 声明 in _迁移列:
        已有 = {r["name"] for r in con.execute(f"PRAGMA table_info({表})").fetchall()}
        if 列 not in 已有:
            con.execute(f"ALTER TABLE {表} ADD COLUMN {列} {声明}")


def 预置目录() -> Path:
    return Path(os.environ.get("预置目录", str(Path(__file__).resolve().parents[2] / "fixtures")))


def 初始化库() -> None:
    data_dir().mkdir(parents=True, exist_ok=True)
    con = connect()
    con.executescript(DDL)
    _迁移(con)
    for name in [
        "预拷半截回滚", "同机幂等开迁", "双程争机互斥", "对端离线拒切", "跨宿架构禁迁",
        "迁程世代钉", "脏页顶格拒追", "追赶超时作废", "页账哈希核", "只读迁程禁改",
        "序轮空洞搁置", "忙点停机拒切", "邻机禁借页", "预拷半截收口", "维护冻迁写",
        "内存页容量钉", "封印拒开迁", "机迁卷位", "悬空对端收口", "预拷切轨热切",
        "入口宿钉闸", "同票迁核",
    ]:
        con.execute("INSERT OR IGNORE INTO 空桩名录(名) VALUES (?)", (name,))
    con.execute("INSERT OR IGNORE INTO 元(键,值) VALUES ('迁面世代','0')")
    con.execute("INSERT OR IGNORE INTO 元(键,值) VALUES ('封印世代','0')")
    con.commit()
    con.close()
