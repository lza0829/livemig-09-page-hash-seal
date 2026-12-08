from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

os.environ.setdefault("数据目录", str(ROOT / "data-smoke"))
os.environ.setdefault("预置目录", str(ROOT.parent / "fixtures"))

from app.main import app  # noqa: E402
from app.seed import 初始化库  # noqa: E402
from app import service  # noqa: E402


@pytest.fixture(autouse=True)
def _隔离库(tmp_path, monkeypatch):
    monkeypatch.setenv("数据目录", str(tmp_path / "data"))
    monkeypatch.setenv("预置目录", str(ROOT.parent / "fixtures"))
    初始化库()
    yield


@pytest.fixture()
def 客户端():
    return TestClient(app)


@pytest.fixture()
def 一成迁程():
    """跑通零一主链，返回 (程号, 主链结果)。"""
    主 = service.零一主链()
    assert 主["ok"] is True, 主
    return 主["开迁"]["程号"], 主
