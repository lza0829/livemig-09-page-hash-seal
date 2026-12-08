"""页封证半写 · 印油只洇到复写纸半边，进程当杀，半枚印不得留下。

跑法（在 backend/ 下）：
    python scripts/页封证半写.py

动作链（对应验收口径）：
  先点封印，在半边处杀掉进程 → 读证（应无证、摘要退回空白、灯灭）
  → 清残 → 再封看绿 → 撕证改页看红。
"""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

_临时 = tempfile.mkdtemp(prefix="页封半写-")
os.environ["数据目录"] = _临时
os.environ["预置目录"] = str(BACKEND.parent / "fixtures")

from app import service  # noqa: E402
from app.seed import 初始化库  # noqa: E402
from app.modules.页哈希封印 import page_hash_seal  # noqa: E402

故障点序列 = ("副本后", "原件后", "证半")


def _断言(cond: bool, 话: str) -> None:
    print(("  ✓ " if cond else "  ✗ ") + 话)
    if not cond:
        raise AssertionError(话)


def main() -> int:
    初始化库()
    service.迁面卸净()
    service.纳入客机()
    主 = service.零一主链()
    assert 主["ok"], 主
    程号 = 主["开迁"]["程号"]

    # 1) 半边处杀掉进程：三个故障点逐一注入，事务回滚，半枚印不留
    for 点 in 故障点序列:
        service.页封清残(程号)
        r = page_hash_seal.封印(程号, 故障点=点)
        _断言(r["ok"] is False and r["err"] == "页封-封印半齐", f"故障点[{点}] 返回封印半齐")

        态 = service.页封态(程号)["封态"]
        _断言(态["状态"] == "page_seal_empty", f"故障点[{点}] 后状态为未封（实际 {态['状态']}）")
        _断言(态["封印证"] is None, f"故障点[{点}] 读证为空")
        _断言(态["副本栏"]["页差帘摘要"] is None, f"故障点[{点}] 摘要退回空白（副本）")
        _断言(态["原件栏"]["预拷流水摘要位"] is None, f"故障点[{点}] 摘要退回空白（原件）")
        _断言(态["原件栏"]["切轨窗禁改灯"] is False, f"故障点[{点}] 禁改灯保持灭")
        _断言(service.页封导出(程号)["件数"] == 0, f"故障点[{点}] 封印证表无残证")

    # 2) 清残（此时本就干净，确认清残幂等且灯仍灭）
    q = service.页封清残(程号)
    _断言(q["ok"] is True, "清残完成")
    _断言(service.页封态(程号)["封态"]["原件栏"]["切轨窗禁改灯"] is False, "清残期间禁改灯保持灭")

    # 3) 再封看绿
    r = service.页封印(程号)
    _断言(r["ok"] is True, "重新封印成功")
    态 = service.页封态(程号)["封态"]
    _断言(态["状态"] == "page_seal_ok" and 态["颜色"] == "绿", "再封为绿")
    _断言(态["摘要可核"] is True, "绿封摘要可核")
    _断言(态["原件栏"]["切轨窗禁改灯"] is True, "绿封禁改灯亮、切轨窗禁改页")
    证号 = r["证号"]

    # 绿封下改页必须被拒
    拒 = service.页封改页(程号, 999999)
    _断言(拒["ok"] is False and 拒["err"] == "页封-禁改", "绿封下切轨窗改页被拒")

    # 4) 撕证改页看红
    _断言(service.页封撕证(程号)["ok"] is True, "撕封印证")
    撕态 = service.页封态(程号)["封态"]
    _断言(撕态["状态"] == "page_seal_torn" and 撕态["颜色"] == "红", "撕证后转红")
    _断言(撕态["原件栏"]["切轨窗禁改灯"] is False, "撕证后无有效证，禁改灯禁亮")

    改 = service.页封改页(程号, 4242)
    _断言(改["ok"] is True, "红态（无证）放行改页")
    红态 = service.页封态(程号)["封态"]
    _断言(红态["状态"] == "page_seal_torn" and 红态["摘要可核"] is False, "改页后摘要对不上，仍红")

    # 5) 清残再封恢复绿（闭环）
    service.页封清残(程号)
    终 = service.页封印(程号)
    _断言(终["ok"] is True and 终["证号"] != 证号, "清残再封为绿且新证号不复用")
    _断言(终["封态"]["状态"] == "page_seal_ok", "终态绿")

    print("页封证半写：半写回滚无半印、清残再封绿、撕证改页红。PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
