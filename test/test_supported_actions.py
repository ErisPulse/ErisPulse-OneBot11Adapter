"""get_supported_actions 契约：本地可保证动作列表离线可答，透传动作不入列。"""

import logging
import types

import pytest

from OneBotAdapter.Core import OneBotAdapter

# 适配器侧有本地实现/映射的标准动作（org 口径：透传动作不列入）
EXPECTED_ACTIONS = [
    "delete_message",
    "get_self_info",
    "get_supported_actions",
    "get_user_info",
    "leave_group",
    "upload_file",
]

# OB11 同名透传 / OB12 特有动作：不得出现在本地声明中
PASSTHROUGH_ACTIONS = [
    "get_friend_list",
    "get_group_info",
    "get_group_list",
    "get_group_member_info",
    "get_group_member_list",
    "set_group_name",
    "get_status",
    "get_version",
    "get_guild_list",
    "get_file",
    "get_latest_events",
]


def make_adapter(monkeypatch):
    adapter = OneBotAdapter.__new__(OneBotAdapter)
    adapter.logger = logging.getLogger("ob11-actions-test")
    adapter._platform = "onebot"
    adapter._running = False
    adapter.connections = {}
    adapter._bot_ids = {}
    adapter._api_response_futures = {}
    adapter._accounts_data = {
        "bot": types.SimpleNamespace(mode="client", url="ws://stub/ws", token="")
    }
    monkeypatch.setattr(
        OneBotAdapter, "accounts", property(lambda self: self._accounts_data)
    )
    adapter.Api = OneBotAdapter.Api(adapter)
    return adapter


@pytest.mark.asyncio
async def test_call_api_answers_locally_without_connection(monkeypatch):
    """无连接/无账户解析依赖：call_api 直接本地应答。"""
    adapter = make_adapter(monkeypatch)
    resp = await adapter.call_api("get_supported_actions")
    assert resp["status"] == "ok"
    assert resp["retcode"] == 0
    assert resp["data"] == EXPECTED_ACTIONS


@pytest.mark.asyncio
async def test_api_dsl_returns_same_list(monkeypatch):
    """Api.get_supported_actions 与 call_api 返回一致。"""
    adapter = make_adapter(monkeypatch)
    resp = await adapter.Api.get_supported_actions()
    assert resp["status"] == "ok"
    assert resp["data"] == EXPECTED_ACTIONS


@pytest.mark.asyncio
async def test_passthrough_actions_not_declared(monkeypatch):
    """透传动作不列入本地可保证集合。"""
    adapter = make_adapter(monkeypatch)
    resp = await adapter.call_api("get_supported_actions")
    for action in PASSTHROUGH_ACTIONS:
        assert action not in resp["data"]


@pytest.mark.asyncio
async def test_list_sorted_unique_strings(monkeypatch):
    """data 为去重排序的字符串数组。"""
    adapter = make_adapter(monkeypatch)
    data = (await adapter.call_api("get_supported_actions"))["data"]
    assert all(isinstance(a, str) for a in data)
    assert data == sorted(set(data))