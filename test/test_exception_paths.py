"""异常路径契约：旧连接关闭失败/超时留痕、坏 JSON 帧不整包打印、disconnect 元事件失败不阻断清理、合并转发失败回退留痕、临时文件清理失败留痕。"""

import asyncio
import logging
import os
import types

import OneBotAdapter.Core as core
import pytest
from OneBotAdapter.Core import OneBotAdapter


def make_adapter(monkeypatch):
    adapter = OneBotAdapter.__new__(OneBotAdapter)
    adapter.logger = logging.getLogger("ob11-exc-test")
    adapter._platform = "onebot"
    adapter._running = True
    adapter.connections = {}
    adapter._pending_connect_meta = set()
    adapter._bot_ids = {}
    adapter._api_response_futures = {}
    adapter._accounts_data = {
        "bot": types.SimpleNamespace(mode="client", url="ws://stub/ws", token="")
    }
    monkeypatch.setattr(OneBotAdapter, "accounts", property(lambda self: self._accounts_data))

    async def emit_meta(*args, **kwargs):
        return None

    adapter.emit_meta = emit_meta
    adapter._get_bot_id = lambda name: ""
    adapter._bot_id_display = lambda name: ""
    return adapter


@pytest.mark.asyncio
async def test_close_ws_failure_logged_not_raised(monkeypatch, caplog):
    """断线清理：close 抛错 → debug 留痕（含账户），登记仍被移除，不抛出。"""
    adapter = make_adapter(monkeypatch)

    class BadWS:
        async def close(self):
            raise ConnectionError("stub reset")

    ws = BadWS()
    adapter.connections["bot"] = ws

    with caplog.at_level(logging.DEBUG):
        await adapter._close_ws("bot", ws)

    assert "bot" not in adapter.connections
    assert any(
        r.levelno == logging.DEBUG and "关闭旧 WS 连接失败" in r.message and "bot" in r.message
        for r in caplog.records
    )


@pytest.mark.asyncio
async def test_close_ws_timeout_soft_degrades(monkeypatch, caplog):
    """超时：close 挂起超过 WS_CLOSE_TIMEOUT → debug 留痕，不阻断重连。"""
    adapter = make_adapter(monkeypatch)
    monkeypatch.setattr(adapter, "WS_CLOSE_TIMEOUT", 0.05)

    class HangWS:
        async def close(self):
            await asyncio.Event().wait()

    ws = HangWS()
    adapter.connections["bot"] = ws

    with caplog.at_level(logging.DEBUG):
        await asyncio.wait_for(adapter._close_ws("bot", ws), timeout=5)

    assert "bot" not in adapter.connections
    assert any(
        r.levelno == logging.DEBUG and "关闭旧 WS 连接失败" in r.message for r in caplog.records
    )


@pytest.mark.asyncio
async def test_bad_json_frame_error_without_raw_content(monkeypatch, caplog):
    """坏响应：非法 JSON 帧 → error 留痕含账户与长度，不整包打印原始帧。"""
    adapter = make_adapter(monkeypatch)
    raw = '{"access_token": "stub-secret-token", broken'

    with caplog.at_level(logging.DEBUG):
        await adapter._handle_message(raw, "bot")

    errors = [r for r in caplog.records if r.levelno == logging.ERROR]
    assert any("JSON解析失败" in r.message and "bot" in r.message for r in errors)
    assert all("stub-secret-token" not in r.message for r in caplog.records)


@pytest.mark.asyncio
async def test_disconnect_meta_failure_logged_and_cleanup(monkeypatch, caplog):
    """断线：receive_text 抛错且 disconnect 元事件失败 → debug 留痕，连接登记仍清理。"""
    adapter = make_adapter(monkeypatch)

    async def bad_emit(event, *args, **kwargs):
        if event == "disconnect":
            raise RuntimeError("stub emit fail")

    adapter.emit_meta = bad_emit

    class DropWS:
        async def receive_text(self):
            raise ConnectionError("stub drop")

    ws = DropWS()
    with caplog.at_level(logging.DEBUG):
        await asyncio.wait_for(adapter._ws_handler(ws, "bot"), timeout=5)

    assert "bot" not in adapter.connections
    assert any(
        r.levelno == logging.DEBUG and "disconnect 元事件失败" in r.message and "bot" in r.message
        for r in caplog.records
    )


@pytest.mark.asyncio
async def test_forward_failure_falls_back_with_debug(monkeypatch, caplog):
    """失败回退：合并转发端点抛错 → debug 留痕（含账户），回退 send_msg 直发。"""
    calls = []

    async def call_api(endpoint, _account_id=None, **params):
        calls.append(endpoint)
        if endpoint == "send_group_forward_msg":
            raise RuntimeError("stub forward unsupported")
        return {"status": "ok", "retcode": 0, "data": {"message_id": 1}}

    stub = types.SimpleNamespace(
        _adapter=types.SimpleNamespace(call_api=call_api, logger=logging.getLogger("ob11-exc-test")),
        send_context={"account_id": "bot"},
        _target_type="group",
        _target_id="123",
    )

    with caplog.at_level(logging.DEBUG):
        result = await OneBotAdapter.Send._do_send_forward(stub, [{"type": "node", "data": {}}])

    assert calls == ["send_group_forward_msg", "send_msg"]
    assert result["status"] == "ok"
    assert any(
        r.levelno == logging.DEBUG and "合并转发发送异常" in r.message and "bot" in r.message
        for r in caplog.records
    )


@pytest.mark.asyncio
async def test_upload_temp_cleanup_failure_logged(monkeypatch, caplog, tmp_path):
    """清理：临时文件 unlink 失败 → debug 留痕，上传响应照常返回。"""
    adapter = make_adapter(monkeypatch)

    async def call_api(endpoint, _account_id=None, file=None, **params):
        if str(file).startswith("base64://"):
            return {"status": "failed", "retcode": 1400, "message": "stub reject b64"}
        return {"status": "ok", "retcode": 0, "data": {}}

    adapter.call_api = call_api

    def fake_mkstemp(prefix="", suffix=""):
        path = tmp_path / f"{prefix}stub{suffix}"
        fd = os.open(str(path), os.O_CREAT | os.O_WRONLY)
        return fd, str(path)

    monkeypatch.setattr(core.tempfile, "mkstemp", fake_mkstemp)

    def boom_unlink(path):
        raise OSError("stub locked")

    monkeypatch.setattr(core.os, "unlink", boom_unlink)

    with caplog.at_level(logging.DEBUG):
        resp = await adapter._call_file_upload(
            "upload_group_file", "bot", "a.txt", {"group_id": 123}, file_bytes=b"hi"
        )

    assert resp["status"] == "ok"
    assert any(
        r.levelno == logging.DEBUG and "清理上传临时文件失败" in r.message and "bot" in r.message
        for r in caplog.records
    )