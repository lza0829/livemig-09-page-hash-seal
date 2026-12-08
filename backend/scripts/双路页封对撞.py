"""双路页封对撞 · 两条封印路真双线程对撞，只认失败闭。

跑法（在 backend/ 下）：
    python scripts/双路页封对撞.py

铁律：
* 同程两路并发封印，至多一路成绿，其余必须吃 ``页封-对撞闭``；
* 绝不允许两路各写一半；结束后封态只能是 page_seal_ok 或干净的未封，
  不得出现 page_seal_torn，封印证至多一张。
"""
from __future__ import annotations

import os
import sys
import tempfile
import threading
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

_临时 = tempfile.mkdtemp(prefix="页封对撞-")
os.environ["数据目录"] = _临时
os.environ["预置目录"] = str(BACKEND.parent / "fixtures")

from app import service  # noqa: E402
from app.seed import 初始化库  # noqa: E402
from app.modules.页哈希封印 import page_hash_seal  # noqa: E402


def _一路(程号: str, 发令: threading.Barrier, 结局: list, idx: int) -> None:
    try:
        发令.wait()  # 两路在同一刻抢写锁
        结局[idx] = page_hash_seal.封印(程号)
    except Exception as e:  # 真线程里任何冒泡都算失败闭，不许静默
        结局[idx] = {"ok": False, "err": f"线程异常:{type(e).__name__}:{e}"}


def main() -> int:
    初始化库()
    service.迁面卸净()
    service.纳入客机()
    主 = service.零一主链()
    assert 主["ok"], 主
    程号 = 主["开迁"]["程号"]

    轮数 = 5
    for 轮 in range(1, 轮数 + 1):
        # 每轮从干净态起
        service.页封清残(程号)
        发令 = threading.Barrier(2)
        结局: list = [None, None]
        t = [threading.Thread(target=_一路, args=(程号, 发令, 结局, i)) for i in range(2)]
        for x in t:
            x.start()
        for x in t:
            x.join()

        成 = [r for r in 结局 if r and r.get("ok")]
        撞 = [r for r in 结局 if r and not r.get("ok") and r.get("err") == "页封-对撞闭"]

        态 = service.页封态(程号)["封态"]
        证数 = len(service.页封导出(程号)["件"])

        ok = (
            len(成) == 1
            and len(撞) == 1
            and 态["状态"] == "page_seal_ok"
            and 证数 == 1
            and 态["原件栏"]["齐"]
            and 态["副本栏"]["齐"]
        )
        print(
            f"第{轮}轮 成路={len(成)} 对撞闭={len(撞)} "
            f"封态={态['状态']} 证数={证数} -> {'PASS' if ok else 'FAIL'}"
        )
        if not ok:
            print("  结局:", 结局)
            return 1
        # 下一轮先卸绿
        service.页封清残(程号)

    print("双路对撞：始终一路成绿、一路对撞闭，无半写。PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
