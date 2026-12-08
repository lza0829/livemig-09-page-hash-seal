"""页哈希封印 · 待封页集摘要算法。

算法名可导出（``摘要算法名``），封印证与导出件都只记这个名字，不内嵌实现，
避免同构换皮：换算法只改这一处，证上的算法名随之变化。
"""
from __future__ import annotations

import hashlib
from typing import Iterable, Mapping

#: 导出/证面使用的算法名（需求：算法名可导出）。
摘要算法名 = "sha256"


def 取算法名() -> str:
    """返回当前摘要算法名，供证面与导出件引用。"""
    return 摘要算法名


def 页集摘要(页集: Iterable[Mapping[str, object]]) -> str:
    """对待封页集求稳定摘要。

    页集是一组映射（行），按插入顺序逐行规范化后压入哈希；
    同一页集（同键同值同序）必得同一摘要，邻程改页只要动到本程页账就会换摘要。
    """
    h = hashlib.new(摘要算法名)
    for 行 in 页集:
        # 键排序，保证行内字段顺序不影响摘要；中文键原样参与。
        for 键 in sorted(行.keys()):
            h.update(str(键).encode("utf-8"))
            h.update(b"\x1f")
            h.update(str(行[键]).encode("utf-8"))
            h.update(b"\x1e")
        h.update(b"\n")
    return h.hexdigest()


def 帘行摘要(源页账: int, 对端页账: int, 差数: int) -> str:
    """页差帘一行的摘要：源/对端页账与差数三件同票。"""
    return 页集摘要([
        {"源页账": int(源页账), "对端页账": int(对端页账), "差数": int(差数)},
    ])
