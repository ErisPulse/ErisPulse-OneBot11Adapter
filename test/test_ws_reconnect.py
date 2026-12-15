"""OneBot11 客户端 WS 重连契约：指数退避+抖动+上限、上限后冷却再试探、旧连接显式关闭、错误帧重连、稳定后重置。"""

import asyncio
import logging
import types

import pytest

import OneBotAdapter.Core as core
from ErisPulse.Core.Bases.websocket import WSMessage
from OneBotAdapter.Core import OneBotAdapter


class FakeWS:
    """离线 WS 桩：receive 默认挂起，close 记录调用。"""

    def __init__(self, first_msg=None):
        self.closed = False
        self.close_calls = 0
        self._first_msg = first_msg

    async def close(self):
        self.close_calls += 1
        self.closed = True

    async def receive(self):
        if self._first_msg is not None:
            msg = self._first_msg
            self._first_msg = None
            return msg
        await asyncio.sleep(3600)
        raise AssertionError("unreachable")


class FakeClock:
    def __init__(self):
        self.now = 1000.0

    def monotonic(self):
        return self.now


def make_adapter(monkeypatch=None):
    adapter = OneBotAdapter.__new__(OneBotAdapter)
    adapter.logger = logging.getLogger("ob11-reconnect-test")
    adapter._running = True
    adapter.connections = {}
    adapter._pending_connect_meta = set()
    adapter._bot_ids = {}
    adapter._accounts_data = {
        "bot": types.SimpleNamespace(mode="client", url="ws://stub/ws", token="")
    }
    if monkeypatch is not None:
        monkeypatch.setattr(OneBotAdapter, "accounts", property(lambda self: self._accounts_data))

    async def emit_meta(*args, **kwargs):
        return None

    adapter.emit_meta = emit_meta
    adapter._get_bot_id = lambda name: ""
    adapter._bot_id_display = lambda name: ""
    return adapter


def patch_sleep(monkeypatch, adapter, delays, stop_after):
    async def fake_sleep(delay):
        delays.append(delay)
        if len(delays) >= stop_after:
            adapter._running = False

    monkeypatch.setattr(core.asyncio, "sleep", fake_sleep)


def test_backoff_sequence_exponential_capped_and_jittered():
    adapter = make_adapter()
    base = adapter.WS_RECONNECT_BASE_DELAY
    cap = adapter.WS_RECONNECT_MAX_DELAY
    jitter = adapter.WS_RECONNECT_JITTER
    prev_base = 0.0
    for n in range(1, adapter.WS_RECONNECT_MAX_FAILURES):
        expected = min(base * (2 ** (n - 1)), cap)
        assert expected >= prev_base
        prev_base = expected
        for _ in range(20):
            delay = adapter._ws_reconnect_delay(n)
            assert expected * (1 - jitter) <= delay <= expected * (1 + jitter)


def test_cooldown_after_cap_and_never_stops():
    adapter = make_adapter()
    assert adapter._ws_reconnect_delay(adapter.WS_RECONNECT_MAX_FAILURES) == adapter.WS_RECONNECT_COOLDOWN
    assert adapter._ws_reconnect_delay(adapter.WS_RECONNECT_MAX_FAILURES + 5) == adapter.WS_RECONNECT_COOLDOWN


@pytest.mark.asyncio
async def test_connect_closes_old_ws_and_passes_heartbeat(monkeypatch):
    adapter = make_adapter(monkeypatch)
    created = []

    async def fake_ws_connect(url, **kwargs):
        ws = FakeWS()
        created.append((ws, kwargs))
        return ws

    monkeypatch.setattr(core, "client", types.SimpleNamespace(ws_connect=fake_ws_connect))

    async def fake_listen(name):
        return None

    adapter._listen = fake_listen
    delays = []
    patch_sleep(monkeypatch, adapter, delays, stop_after=3)

    await asyncio.wait_for(adapter.connect("bot"), timeout=5)

    assert len(created) == 3
    assert len(delays) == 3
    for ws, kwargs in created:
        assert ws.close_calls == 1
        assert kwargs.get("heartbeat") == adapter.WS_HEARTBEAT_SECS


@pytest.mark.asyncio
async def test_listen_error_frame_exits(monkeypatch):
    """底层心跳超时以 ERROR 帧结束 receive：监听退出并清理连接"""
    adapter = make_adapter(monkeypatch)
    ws = FakeWS(first_msg=WSMessage(WSMessage.ERROR))
    adapter.connections["bot"] = ws

    await asyncio.wait_for(adapter._listen("bot"), timeout=2)

    assert "bot" not in adapter.connections


@pytest.mark.asyncio
async def test_failure_backoff_escalates_then_cooldown_and_probes_again(monkeypatch):
    adapter = make_adapter(monkeypatch)
    attempts = []

    async def fake_ws_connect(url, **kwargs):
        attempts.append(url)
        raise ConnectionError("stub refuse")

    monkeypatch.setattr(core, "client", types.SimpleNamespace(ws_connect=fake_ws_connect))
    delays = []
    stop_after = adapter.WS_RECONNECT_MAX_FAILURES + 2
    patch_sleep(monkeypatch, adapter, delays, stop_after=stop_after)

    await asyncio.wait_for(adapter.connect("bot"), timeout=5)

    assert len(attempts) == stop_after
    assert len(delays) == stop_after
    assert delays[0] < delays[1] < delays[2]
    assert delays[-1] == adapter.WS_RECONNECT_COOLDOWN
    assert delays[-2] == adapter.WS_RECONNECT_COOLDOWN


@pytest.mark.asyncio
async def test_backoff_resets_after_stable_connection(monkeypatch):
    adapter = make_adapter(monkeypatch)
    clock = FakeClock()
    monkeypatch.setattr(core, "time", clock)
    calls = []

    async def fake_ws_connect(url, **kwargs):
        calls.append(url)
        if len(calls) <= 2:
            raise ConnectionError("stub refuse")
        return FakeWS()

    monkeypatch.setattr(core, "client", types.SimpleNamespace(ws_connect=fake_ws_connect))

    async def fake_listen(name):
        clock.now += adapter.WS_STABLE_SECS + 1

    adapter._listen = fake_listen
    delays = []
    patch_sleep(monkeypatch, adapter, delays, stop_after=3)

    await asyncio.wait_for(adapter.connect("bot"), timeout=5)

    base = adapter.WS_RECONNECT_BASE_DELAY
    jitter = adapter.WS_RECONNECT_JITTER
    assert delays[0] <= base * (1 + jitter)
    assert delays[1] > base * (1 + jitter)
    assert delays[2] <= base * (1 + jitter)