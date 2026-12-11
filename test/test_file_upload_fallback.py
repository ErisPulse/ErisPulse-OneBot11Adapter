"""文件上传能力回退契约：路径→base64→临时文件（OB11 实现差异，不改协议）。

go-cqhttp 的 upload_group_file/upload_private_file 仅接受本地路径，
NapCat 支持 base64://；发送前按来源选择形态，失败时回退并记忆账户能力。
"""

import base64
import os
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

import OneBotAdapter.Core as CoreModule
from OneBotAdapter.Core import OneBotAdapter

OK = {"status": "ok", "retcode": 0, "data": {}, "message_id": "", "message": ""}
FAILED = {"status": "failed", "retcode": 1400, "data": None, "message_id": "", "message": "bad file"}


def _record_local_file(record, file):
    if isinstance(file, str) and not file.startswith("base64://"):
        record["file_exists"] = os.path.exists(file)
        if os.path.exists(file):
            with open(file, "rb") as f:
                record["file_bytes"] = f.read()


def make_adapter(responses=None):
    obj = OneBotAdapter.__new__(OneBotAdapter)
    obj._file_b64_rejected = set()
    obj.logger = SimpleNamespace(
        debug=lambda *a, **k: None,
        info=lambda *a, **k: None,
        warning=lambda *a, **k: None,
        error=lambda *a, **k: None,
    )
    calls = []
    queue = list(responses or [])

    async def call_api(endpoint, _account_id=None, **params):
        record = {"endpoint": endpoint, "account": _account_id, "params": params}
        _record_local_file(record, params.get("file"))
        calls.append(record)
        if queue:
            item = queue.pop(0)
            if isinstance(item, Exception):
                raise item
            return item
        return dict(OK)

    obj.call_api = call_api
    return obj, calls


@pytest.mark.asyncio
async def test_upload_file_path_passes_local_path(tmp_path):
    f = tmp_path / "a.txt"
    f.write_bytes(b"hello")
    obj, calls = make_adapter()

    result = await OneBotAdapter.Api(obj).upload_file(
        type="path", name="a.txt", path=str(f), group_id="123"
    )

    assert result["status"] == "ok"
    assert len(calls) == 1
    assert calls[0]["endpoint"] == "upload_group_file"
    assert calls[0]["params"]["file"] == str(f)
    assert calls[0]["params"]["name"] == "a.txt"
    assert calls[0]["params"]["group_id"] == 123


@pytest.mark.asyncio
async def test_upload_file_path_falls_back_to_base64(tmp_path):
    f = tmp_path / "a.txt"
    f.write_bytes(b"hello")
    obj, calls = make_adapter([FAILED, OK])

    result = await OneBotAdapter.Api(obj).upload_file(
        type="path", name="a.txt", path=str(f), group_id="123"
    )

    assert result["status"] == "ok"
    assert len(calls) == 2
    assert calls[1]["params"]["file"].startswith("base64://")
    assert base64.b64decode(calls[1]["params"]["file"][9:]) == b"hello"


@pytest.mark.asyncio
async def test_upload_file_data_tries_base64_first():
    obj, calls = make_adapter([OK])

    result = await OneBotAdapter.Api(obj).upload_file(
        type="data", name="b.bin", data=b"\x00\x01", group_id="123"
    )

    assert result["status"] == "ok"
    assert len(calls) == 1
    assert calls[0]["params"]["file"] == "base64://" + base64.b64encode(b"\x00\x01").decode()


@pytest.mark.asyncio
async def test_upload_file_data_falls_back_to_temp_file():
    obj, calls = make_adapter([FAILED, OK])

    result = await OneBotAdapter.Api(obj).upload_file(
        type="data", name="b.bin", data=b"\x00\x01", group_id="123"
    )

    assert result["status"] == "ok"
    assert len(calls) == 2
    second = calls[1]["params"]["file"]
    assert not second.startswith("base64://")
    assert calls[1]["file_exists"] is True
    assert calls[1]["file_bytes"] == b"\x00\x01"
    assert not os.path.exists(second)


@pytest.mark.asyncio
async def test_b64_rejection_is_remembered_per_account():
    obj, calls = make_adapter([FAILED, OK, OK])
    api = OneBotAdapter.Api(obj)

    await api.upload_file(type="data", name="b.bin", data=b"x", group_id="123")
    calls.clear()
    await api.upload_file(type="data", name="c.bin", data=b"y", group_id="123")

    assert len(calls) == 1
    assert not calls[0]["params"]["file"].startswith("base64://")
    assert calls[0]["file_bytes"] == b"y"


@pytest.mark.asyncio
async def test_both_attempts_fail_passes_through_last():
    last = {"status": "failed", "retcode": 1404, "data": None, "message_id": "", "message": "nope"}
    obj, calls = make_adapter([FAILED, last])

    result = await OneBotAdapter.Api(obj).upload_file(
        type="data", name="b.bin", data=b"x", group_id="123"
    )

    assert result is last
    assert len(calls) == 2


@pytest.mark.asyncio
async def test_upload_file_private_routing():
    obj, calls = make_adapter([OK])

    await OneBotAdapter.Api(obj).upload_file(
        type="data", name="b.bin", data=b"x", user_id="42"
    )

    assert calls[0]["endpoint"] == "upload_private_file"
    assert calls[0]["params"]["user_id"] == 42


@pytest.mark.asyncio
async def test_upload_file_requires_target():
    obj, calls = make_adapter()

    result = await OneBotAdapter.Api(obj).upload_file(type="data", name="b.bin", data=b"x")

    assert result["retcode"] == 10003
    assert not calls


@pytest.mark.asyncio
async def test_send_file_group_routes_upload_endpoint():
    obj, calls = make_adapter([OK])
    send = OneBotAdapter.Send(obj, target_type="group", target_id="123")

    result = await send.File(b"data")

    assert result["status"] == "ok"
    assert calls[0]["endpoint"] == "upload_group_file"
    assert calls[0]["params"]["group_id"] == 123
    assert calls[0]["params"]["file"].startswith("base64://")


@pytest.mark.asyncio
async def test_send_file_local_path_direct(tmp_path):
    f = tmp_path / "doc.txt"
    f.write_bytes(b"body")
    obj, calls = make_adapter([OK])
    send = OneBotAdapter.Send(obj, target_type="group", target_id="123")

    await send.File(str(f))

    assert calls[0]["params"]["file"] == str(f)


@pytest.mark.asyncio
async def test_send_file_url_downloads_then_base64(monkeypatch):
    get = AsyncMock(return_value=SimpleNamespace(read=AsyncMock(return_value=b"remote")))
    monkeypatch.setattr(CoreModule.client, "get", get)
    obj, calls = make_adapter([OK])
    send = OneBotAdapter.Send(obj, target_type="user", target_id="42")

    await send.File("https://example.com/f.bin")

    assert calls[0]["endpoint"] == "upload_private_file"
    assert calls[0]["params"]["file"] == "base64://" + base64.b64encode(b"remote").decode()


@pytest.mark.asyncio
async def test_send_file_base64_input_decodes():
    obj, calls = make_adapter([OK])
    send = OneBotAdapter.Send(obj, target_type="group", target_id="123")

    await send.File("base64://" + base64.b64encode(b"abc").decode())

    assert calls[0]["params"]["file"] == "base64://" + base64.b64encode(b"abc").decode()


@pytest.mark.asyncio
async def test_send_file_temp_fallback_and_cleanup():
    obj, calls = make_adapter([FAILED, OK])
    send = OneBotAdapter.Send(obj, target_type="group", target_id="123")

    result = await send.File(b"payload", filename="p.dat")

    assert result["status"] == "ok"
    assert len(calls) == 2
    assert calls[1]["file_bytes"] == b"payload"
    assert calls[1]["params"]["name"] == "p.dat"
    assert not os.path.exists(calls[1]["params"]["file"])