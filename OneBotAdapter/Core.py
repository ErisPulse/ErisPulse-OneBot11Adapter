"""
OneBot11 适配器核心模块

实现 OneBot11 协议与 ErisPulse 2.7 框架的对接，支持 WebSocket Server/Client 混合运行模式。

{!--< tips >!--}
1. 支持多账户管理
2. 自动识别 bot_id（QQ 号）并关联到账户实例，event.reply() 无需关心账户配置
3. 提供 WebSocket Server/Client 混合运行模式
4. 完整的 ApiDSL 标准动作接口（OB11 动作名映射）
5. 查询类 Send 方法已标注废弃，推荐使用 Api DSL
{!--< /tips >!--}
"""

import asyncio
import base64 as _base64
import itertools
import json
import logging
import os
import random
import tempfile
import time
import warnings
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Union

from ErisPulse.Core import client, router
from ErisPulse.Core.Bases import BaseConfig, BotAccountConfig
from ErisPulse.Core.Bases.adapter import BaseAdapter, RequestDSL
from ErisPulse.Core.Bases.websocket import WSMessage

from .i18n import OneBot11I18n

try:
    from ErisPulse.runtime.tasks import spawn_background
except ImportError:  # pragma: no cover
    spawn_background = None

__version__ = "4.6.8"

# 软依赖的框架最低版本（运行时检测，仅提示不强制）
MIN_FRAMEWORK_VERSION = (2, 7, 1)

# 文件上传 URL 来源下载超时（秒）；用于 Api.upload_file 与 Send.File 的 URL 下载
FILE_URL_DOWNLOAD_TIMEOUT = 300

# get_supported_actions 返回的动作名：适配器侧有本地实现/映射的标准动作。
# OB11 同名动作（get_friend_list / 群组 5 个 / get_status）原样透传服务端，
# 支持性取决于服务端实现，不列入；send_message 经 Send DSL 发送。
SUPPORTED_ACTIONS = (
    "delete_message",
    "get_self_info",
    "get_supported_actions",
    "get_user_info",
    "leave_group",
    "upload_file",
)


def _forward_node_text(node: Dict) -> str:
    """提取合并转发节点 content 中全部 text 段文本（段间直接连接）"""
    data = node.get("data") or {}
    return "".join(
        str(seg.get("data", {}).get("text") or "")
        for seg in (data.get("content") or [])
        if isinstance(seg, dict) and seg.get("type") == "text"
    )


def _forward_nodes_plain(nodes, separator: str = "\n") -> str:
    """合并转发节点降级纯文本：每条「昵称: 正文」"""
    lines = []
    for node in nodes if isinstance(nodes, list) else [nodes]:
        if not isinstance(node, dict):
            continue
        data = node.get("data") or {}
        nickname = str(data.get("nickname") or "").strip()
        text = _forward_node_text(node).strip()
        if nickname and text:
            lines.append(f"{nickname}: {text}")
        elif text:
            lines.append(text)
    return separator.join(lines)


@dataclass
class OneBotGlobalConfig(BaseConfig):
    """OneBot11 适配器全局配置"""

    pass


@dataclass
class OneBotAccountConfig(BotAccountConfig):
    """
    OneBot11 账户配置

    {!--< tips >!--}
    1. mode 为 client 时使用 url + token 主动连接 OneBot 服务
    2. mode 为 server 时使用 server_path + token 作为被动 WS 路由
    {!--< /tips >!--}
    """

    mode: str = field(
        default="server",
        metadata={
            "description": {"i18n": "OneBotAdapter.mode", "default": "连接模式: server(被动) 或 client(主动)"},
            "required": False,
            "ui": {
                "widget": "select",
                "group": "connection",
                "order": 2,
                "options": [
                    {"label": {"i18n": "OneBotAdapter.mode_server", "default": "Server"}, "value": "server"},
                    {"label": {"i18n": "OneBotAdapter.mode_client", "default": "Client"}, "value": "client"},
                ],
            },
        },
    )
    url: Optional[str] = field(
        default="ws://127.0.0.1:3001",
        metadata={
            "description": {"i18n": "OneBotAdapter.url", "default": "Client模式 WebSocket 地址"},
            "required": False,
            "ui": {
                "widget": "text",
                "group": "client",
                "order": 3,
                "show_if": {"field": "mode", "op": "eq", "value": "client"},
            },
        },
    )
    token: Optional[str] = field(
        default="",
        metadata={
            "description": {"i18n": "OneBotAdapter.token", "default": "认证Token（Client模式连接Token / Server模式验证Token）"},
            "required": False,
            "secret": True,
            "ui": {"widget": "password", "group": "connection", "order": 4},
        },
    )
    server_path: Optional[str] = field(
        default="/",
        metadata={
            "description": {"i18n": "OneBotAdapter.server_path", "default": "Server模式 WebSocket 路径"},
            "required": False,
            "ui": {
                "widget": "text",
                "group": "server",
                "order": 5,
                "show_if": {"field": "mode", "op": "eq", "value": "server"},
            },
        },
    )


# 分组显示名（WebUI 用）
OneBotGlobalConfig._schema_meta = {
    "group_labels": {
        "connection": {"i18n": "OneBotAdapter.group_connection", "default": "连接设置"},
        "server": {"i18n": "OneBotAdapter.group_server", "default": "服务端模式"},
        "client": {"i18n": "OneBotAdapter.group_client", "default": "客户端模式"},
    }
}


def _deprecation_warning(old_method: str, new_method: str):
    """Send 查询类方法的废弃提示（软提示，不改变行为）"""
    msg = f"Send.{old_method}() 已废弃，推荐使用 {new_method} 替代"
    warnings.warn(msg, DeprecationWarning, stacklevel=3)
    try:
        from ErisPulse.Core import logger

        logger.debug(msg)
    except Exception as e:
        # best-effort：框架 logger 不可用时废弃提示已经 warnings.warn 发出，此处仅补留痕
        logging.getLogger("ErisPulse.OneBotAdapter").debug(f"废弃提示写入框架日志失败: {e}")


class OneBotAdapter(BaseAdapter):
    """
    OneBot11 协议适配器

    实现 OneBot11 标准（基于 OneBot v11 规范）与 ErisPulse 框架的对接，
    支持 WebSocket Server/Client 混合运行模式，提供消息收发、ApiDSL、事件转换等能力。

    {!--< tips >!--}
    1. 使用 mode=client 主动连接 OneBot 服务，mode=server 被动接收连接
    2. 支持多账户并行运行，每个账户独立管理连接和状态
    3. 自动识别 bot_id（QQ 号），event.reply() 无需手动指定账户
    4. ApiDSL 自动将 OB12 标准动作名映射到 OB11 动作名
    {!--< /tips >!--}
    """

    min_sdk_version = "2.7.1"

    ConfigClass = OneBotGlobalConfig
    AccountConfigClass = OneBotAccountConfig
    I18nClass = OneBot11I18n

    # 请求上下文留存：request_id → {request_type, sub_type, group_id, account, ts}
    _REQ_CTX_TTL = 3600
    _REQ_CTX_MAX = 512

    # ---- 客户端 WS 重连行为参数（connect / _listen / _close_ws 使用）----
    # 退避序列 base*2^(n-1)（含 ±JITTER 比例抖动），封顶 MAX_DELAY；
    # 连续失败达 MAX_FAILURES 后每次等待 COOLDOWN 秒再试探，不永久停止
    WS_RECONNECT_BASE_DELAY = 1.0
    WS_RECONNECT_MAX_DELAY = 60.0
    WS_RECONNECT_JITTER = 0.2
    WS_RECONNECT_MAX_FAILURES = 8
    WS_RECONNECT_COOLDOWN = 300.0
    # 连接存活 ≥ WS_STABLE_SECS 秒视为稳定，断开后退避计数清零
    WS_STABLE_SECS = 60.0
    # WS 心跳 ping 间隔；接收空闲超过 WS_RECEIVE_TIMEOUT 秒判定半开并触发重连
    WS_HEARTBEAT_SECS = 30.0
    WS_RECEIVE_TIMEOUT = 90.0
    # 重连前关闭旧连接的等待上限
    WS_CLOSE_TIMEOUT = 5.0

    class EventMixin:
        """
        OneBot11 平台事件扩展方法

        注册到事件包装类后，可在事件处理器中直接调用。
        """

        def get_raw_event(self) -> dict:
            """获取 OneBot11 原始事件数据"""
            return self.get("onebot11_raw", {}) or {}

        def get_raw_self_id(self) -> str:
            """获取原始 self_id（Bot 的 QQ 号）"""
            return self.get("self", {}).get("user_id", "")

        def get_sender_info(self) -> dict:
            """获取完整的发送者信息（包含 nickname、role、level 等）"""
            return self.get("onebot11_raw", {}).get("sender", {})

        def get_sender_role(self) -> str:
            """获取发送者在群内的角色（owner/admin/member）"""
            return self.get("onebot11_raw", {}).get("sender", {}).get("role", "")

        def get_sender_level(self) -> int:
            """获取发送者等级"""
            return self.get("onebot11_raw", {}).get("sender", {}).get("level", 0)

        def get_sender_title(self) -> str:
            """获取发送者群头衔"""
            return self.get("onebot11_raw", {}).get("sender", {}).get("title", "")

        def is_system_message(self) -> bool:
            """判断是否为系统消息（sub_type == "system"）"""
            return self.get("sub_type") == "system"

    class Api(BaseAdapter.Api):
        """
        OneBot11 标准 API 动作实现（ApiDSL）

        覆盖 OB12 标准动作名到 OB11 动作名的映射。

        {!--< tips >!--}
        1. get_self_info → get_login_info（字段标准化）
        2. get_user_info → get_stranger_info（字段标准化）
        3. delete_message → delete_msg（动作名映射）
        4. leave_group → set_group_leave（动作名映射）
        5. upload_file 扩展了 group_id/user_id 参数（OB11 文件上传绑定目标）
        6. 其他标准动作（get_friend_list/get_group_info 等）动作名一致，走默认实现
        {!--< /tips >!--}
        """

        async def get_self_info(self) -> dict:
            """获取机器人自身信息（映射到 get_login_info）"""
            raw = await self._adapter.call_api(
                "get_login_info", _account_id=self._account_id
            )
            if raw.get("status") != "ok":
                return raw
            data = raw.get("data", {}) or {}
            user_id = str(data.get("user_id", ""))
            user_name = data.get("nickname", "")
            return self._adapter.make_response(
                data={
                    "user_id": user_id,
                    "user_name": user_name,
                    "user_displayname": user_name,
                },
                raw=raw.get("onebot11_raw", raw),
            )

        async def get_user_info(self, user_id: str) -> dict:
            """获取用户信息（映射到 get_stranger_info）"""
            raw = await self._adapter.call_api(
                "get_stranger_info",
                _account_id=self._account_id,
                user_id=int(user_id),
            )
            if raw.get("status") != "ok":
                return raw
            data = raw.get("data", {}) or {}
            return self._adapter.make_response(
                data={
                    "user_id": str(data.get("user_id", user_id)),
                    "user_name": data.get("nickname", ""),
                    "user_displayname": data.get("nickname", ""),
                    "user_remark": "",
                },
                raw=raw.get("onebot11_raw", raw),
            )

        async def delete_message(self, message_id: str) -> dict:
            """撤回/删除消息（映射到 delete_msg）"""
            return await self._adapter.call_api(
                "delete_msg",
                _account_id=self._account_id,
                message_id=int(message_id),
            )

        async def leave_group(self, group_id: str) -> dict:
            """退出群（映射到 set_group_leave）"""
            return await self._adapter.call_api(
                "set_group_leave",
                _account_id=self._account_id,
                group_id=int(group_id),
            )

        async def upload_file(
            self,
            *,
            type: str,
            name: str,
            url: str | None = None,
            path: str | None = None,
            data: bytes | None = None,
            headers: dict[str, str] | None = None,
            sha256: str | None = None,
            group_id: str | None = None,
            user_id: str | None = None,
        ) -> dict:
            """
            上传文件（OB11 扩展：需指定 group_id 或 user_id）

            file 参数形态按实现能力选择：本地路径直传（失败回退 base64://）；
            bytes/URL 先 base64://，后端拒绝时写临时文件以本地路径重试。
            sha256 不消费（OB11 上传端点无校验参数）。

            :param type: 来源类型（url/path/data）
            :param name: 文件名
            :param url: 文件 URL（type=url 时必须提供）
            :param path: 本地路径（type=path 时必须提供）
            :param data: 文件字节（type=data 时必须提供）
            :param headers: URL 下载附加请求头
            :param sha256: 校验和（不消费）
            :param group_id: 群 ID（上传群文件）
            :param user_id: 用户 ID（上传私聊文件）
            :return: 标准响应；参数错误 10003，后端失败透传
            """
            if not group_id and not user_id:
                return self._adapter.make_error(
                    retcode=10003,
                    message="OneBot11 上传文件需指定 group_id 或 user_id",
                )
            if group_id:
                endpoint = "upload_group_file"
                target_params = {"group_id": int(group_id)}
            else:
                endpoint = "upload_private_file"
                target_params = {"user_id": int(user_id)}

            if type == "path":
                if not path:
                    return self._adapter.make_error(
                        retcode=10003, message="type=path 时必须提供 path"
                    )
                if not os.path.exists(path):
                    return self._adapter.make_error(
                        retcode=10003, message=f"读取文件失败: 文件不存在 {path}"
                    )
                return await self._adapter._call_file_upload(
                    endpoint, self._account_id, name, target_params, file_path=path
                )

            if type == "data":
                if data is None:
                    return self._adapter.make_error(
                        retcode=10003, message="type=data 时必须提供 data"
                    )
                file_bytes = data
            elif type == "url":
                if not url:
                    return self._adapter.make_error(
                        retcode=10003, message="type=url 时必须提供 url"
                    )
                try:
                    file_bytes = await self._adapter._fetch_file_bytes(url, headers)
                except Exception as e:
                    return self._adapter.make_error(
                        retcode=10003, message=f"读取文件失败: {e}"
                    )
            else:
                return self._adapter.make_error(
                    retcode=10003, message=f"不支持的 type: {type}"
                )

            return await self._adapter._call_file_upload(
                endpoint, self._account_id, name, target_params, file_bytes=file_bytes
            )

        async def get_supported_actions(self) -> dict:
            """获取支持的动作列表（本地可保证集合）

            返回适配器侧有本地实现/映射的标准动作名。OB11 同名动作
            （get_friend_list / get_group_info / get_group_list /
            get_group_member_info / get_group_member_list / set_group_name /
            get_status）原样透传服务端，支持性取决于服务端实现，不列入；
            OB12 特有动作名在 OB11 协议无对应；send_message 经 Send DSL。

            :return: 标准响应，data 为排序的动作名字符串数组
            """
            return self._adapter.make_response(data=list(SUPPORTED_ACTIONS))

    class Send(BaseAdapter.Send):
        """
        OneBot11 消息发送 DSL

        {!--< tips >!--}
        1. 所有发送方法返回 asyncio.Task 对象
        2. 消息段会自动经过修饰器处理和 OB12→OB11 格式转换
        3. 查询类方法（GetMsg/GetLoginInfo 等）已废弃，推荐使用 Api DSL
        {!--< /tips >!--}
        """

        def _build_ob11_message(self, message: Union[str, List[Dict]]) -> List[Dict]:
            if isinstance(message, str):
                segments = [{"type": "text", "data": {"text": message}}]
            else:
                segments = list(message)

            segments = self._apply_modifiers(segments)
            segments = self._convert_ob12_to_ob11(segments)
            self._insert_text_separators(segments)
            return segments

        def _insert_text_separators(self, message_list: List[Dict]):
            result = []
            for i, segment in enumerate(message_list):
                seg_type = segment.get("type", "")
                result.append(segment)

                if i < len(message_list) - 1:
                    next_seg = message_list[i + 1]
                    next_type = next_seg.get("type", "")

                    if seg_type == "text" and next_type == "text":
                        result.append({"type": "text", "data": {"text": " "}})
                    elif seg_type == "at" and next_type == "text":
                        next_text = next_seg.get("data", {}).get("text", "")
                        if next_text and not next_text.startswith(" "):
                            result.append({"type": "text", "data": {"text": " "}})
                    elif seg_type == "text" and next_type == "at":
                        current_text = segment.get("data", {}).get("text", "")
                        if current_text and not current_text.endswith(" "):
                            result.append({"type": "text", "data": {"text": " "}})

            message_list.clear()
            message_list.extend(result)

        def _file_to_base64(self, file: Union[str, bytes]) -> Optional[str]:
            """bytes 转 base64://；http(s)/base64:///data: 原样透传；file:// 剥前缀；其余按本地路径读取，失败返回 None"""
            if isinstance(file, bytes):
                return "base64://" + _base64.b64encode(file).decode("ascii")
            if not isinstance(file, str):
                return file
            if file.startswith(("base64://", "http://", "https://", "data:")):
                return file
            if file.startswith("file://"):
                file = file[7:]
            try:
                file_path = os.path.abspath(file)
                with open(file_path, "rb") as f:
                    return "base64://" + _base64.b64encode(f.read()).decode("ascii")
            except Exception:
                return None

        @staticmethod
        def _derive_filename(file: Union[str, bytes], default: str) -> str:
            """从 file 推导文件名：URL 取 basename（剥 ?query/#fragment）、本地路径取 basename，取不到返回 default"""
            if not isinstance(file, str) or not file:
                return default
            if file.startswith(("http://", "https://")):
                path = file.split("?", 1)[0].split("#", 1)[0]
                name = path.rstrip("/").rsplit("/", 1)[-1]
                return name or default
            if file.startswith(("base64://", "data:")):
                return default
            if file.startswith("file://"):
                file = file[len("file://"):]
            name = os.path.basename(file)
            return name or default

        async def _file_read_failed(self, file) -> dict:
            """返回本地文件读取失败的标准失败响应"""
            name = file if isinstance(file, str) else f"<{type(file).__name__}>"
            return self._adapter.make_error(
                retcode=10003, message=f"读取文件失败: {name}"
            )

        def Text(self, text: str):
            """发送纯文本消息"""
            return self.Raw_ob12([{"type": "text", "data": {"text": text}}])

        def Image(self, file: Union[str, bytes], filename: Optional[str] = None):
            """发送图片消息（支持 URL、本地路径、base64://、data URI 或 bytes）"""
            if not filename:
                filename = self._derive_filename(file, "image.png")
            converted = self._file_to_base64(file)
            if converted is None:
                return asyncio.create_task(self._file_read_failed(file))
            return self.Raw_ob12(
                [{"type": "image", "data": {"file": converted, "file_name": filename}}]
            )

        def Voice(self, file: Union[str, bytes], filename: Optional[str] = None):
            """发送语音消息"""
            if not filename:
                filename = self._derive_filename(file, "voice.amr")
            converted = self._file_to_base64(file)
            if converted is None:
                return asyncio.create_task(self._file_read_failed(file))
            return self.Raw_ob12(
                [{"type": "audio", "data": {"file": converted, "file_name": filename}}]
            )

        def Video(self, file: Union[str, bytes], filename: Optional[str] = None):
            """发送视频消息"""
            if not filename:
                filename = self._derive_filename(file, "video.mp4")
            converted = self._file_to_base64(file)
            if converted is None:
                return asyncio.create_task(self._file_read_failed(file))
            return self.Raw_ob12(
                [{"type": "video", "data": {"file": converted, "file_name": filename}}]
            )

        def Face(self, id: Union[str, int]):
            """发送 QQ 表情"""
            return self.Raw_ob12([{"type": "face", "data": {"id": str(id)}}])

        @staticmethod
        def _decode_data_uri(value: str) -> Optional[bytes]:
            """data URI 解码为 bytes（base64 或百分号编码载荷）；格式不符返回 None"""
            header, sep, payload = value.partition(",")
            if not sep:
                return None
            if header.endswith(";base64"):
                try:
                    return _base64.b64decode(payload)
                except Exception:
                    return None
            from urllib.parse import unquote_to_bytes

            return unquote_to_bytes(payload)

        def File(self, file: Union[str, bytes], filename: Optional[str] = None):
            """发送文件到当前会话（经 upload_group_file / upload_private_file）

            本地路径直传路径；bytes/base64:///data: 与 URL 按实现能力回退
            （base64:// → 临时文件路径）。

            :param file: 文件来源（本地路径、file://、http(s) URL、base64://、data URI 或 bytes）。
            :param filename: 文件名（缺省从来源推导）。
            :return: [asyncio.Task] 标准响应。
            """
            if not filename:
                filename = self._derive_filename(file, "file.dat")
            account_id = self.send_context.get("account_id")
            if self._target_type == "user":
                endpoint = "upload_private_file"
                target_params = {"user_id": int(self._target_id)}
            else:
                endpoint = "upload_group_file"
                target_params = {"group_id": int(self._target_id)}

            if isinstance(file, bytes):
                return asyncio.create_task(
                    self._adapter._call_file_upload(
                        endpoint, account_id, filename, target_params, file_bytes=file
                    )
                )
            if not isinstance(file, str):
                return asyncio.create_task(self._file_read_failed(file))
            if file.startswith(("http://", "https://")):
                async def _from_url():
                    try:
                        data = await self._adapter._fetch_file_bytes(file)
                    except Exception as e:
                        return self._adapter.make_error(
                            retcode=10003, message=f"读取文件失败: {e}"
                        )
                    return await self._adapter._call_file_upload(
                        endpoint, account_id, filename, target_params, file_bytes=data
                    )
                return asyncio.create_task(_from_url())
            if file.startswith("base64://"):
                try:
                    data = _base64.b64decode(file[9:])
                except Exception:
                    return asyncio.create_task(self._file_read_failed(file))
                return asyncio.create_task(
                    self._adapter._call_file_upload(
                        endpoint, account_id, filename, target_params, file_bytes=data
                    )
                )
            if file.startswith("data:"):
                data = self._decode_data_uri(file)
                if data is None:
                    return asyncio.create_task(self._file_read_failed(file))
                return asyncio.create_task(
                    self._adapter._call_file_upload(
                        endpoint, account_id, filename, target_params, file_bytes=data
                    )
                )
            path = file[7:] if file.startswith("file://") else file
            return asyncio.create_task(
                self._adapter._call_file_upload(
                    endpoint, account_id, filename, target_params, file_path=path
                )
            )

        def Raw_ob12(self, message, **kwargs):
            """发送原始 OB12 格式消息段（自动转换为 OB11）"""
            if isinstance(message, dict):
                message = [message]

            # 纯 node 列表走合并转发端点（NapCat 等实现拒绝 send_msg 携带 node 段，
            # retcode 1400；端点返回 failed 时回退 send_msg 直发 node 段）；
            # 混合列表中的 node 段降级为「昵称: 正文」文本并入正文发送。
            if message and all(
                isinstance(seg, dict) and str(seg.get("type")) == "node" for seg in message
            ):
                return asyncio.create_task(self._do_send_forward(list(message), **kwargs))
            message = [
                {"type": "text", "data": {"text": _forward_nodes_plain(seg)}}
                if isinstance(seg, dict) and str(seg.get("type")) == "node"
                else seg
                for seg in message
            ]

            ob11_message = self._build_ob11_message(message)

            async def _do_send():
                return await self._adapter.call_api(
                    endpoint="send_msg",
                    _account_id=self.send_context.get("account_id"),
                    message_type="private" if self._target_type == "user" else "group",
                    user_id=int(self._target_id) if self._target_type == "user" else None,
                    group_id=int(self._target_id) if self._target_type == "group" else None,
                    message=ob11_message,
                    **kwargs,
                )

            return asyncio.create_task(_do_send())

        async def _do_send_forward(self, nodes, **kwargs):
            forward_endpoint = (
                "send_group_forward_msg" if self._target_type == "group" else "send_private_forward_msg"
            )
            target_params = (
                {"group_id": int(self._target_id)} if self._target_type == "group" else {"user_id": int(self._target_id)}
            )
            try:
                result = await self._adapter.call_api(
                    endpoint=forward_endpoint,
                    _account_id=self.send_context.get("account_id"),
                    messages=nodes,
                    **target_params,
                )
                if not (isinstance(result, dict) and str(result.get("status") or "") == "failed"):
                    return result
                self._adapter.logger.debug(
                    f"账户 {self.send_context.get('account_id')} 合并转发端点返回失败，回退 send_msg 直发"
                )
            except Exception as e:
                # 合并转发端点不可用（部分实现不支持）软降级为 send_msg 直发 node 段
                self._adapter.logger.debug(
                    f"账户 {self.send_context.get('account_id')} 合并转发发送异常，回退 send_msg: {e}"
                )
            return await self._adapter.call_api(
                endpoint="send_msg",
                _account_id=self.send_context.get("account_id"),
                message_type="private" if self._target_type == "user" else "group",
                user_id=int(self._target_id) if self._target_type == "user" else None,
                group_id=int(self._target_id) if self._target_type == "group" else None,
                message=nodes,
                **kwargs,
            )

        def MergeForward(self, nodes):
            if isinstance(nodes, dict):
                nodes = [nodes]
            segments = [seg for seg in nodes if isinstance(seg, dict)]
            return asyncio.create_task(self._do_send_forward(segments))

        def Recall(self, message_id: Union[str, int]):
            """撤回消息"""
            return asyncio.create_task(
                self._adapter.call_api(
                    endpoint="delete_msg",
                    _account_id=self.send_context.get("account_id"),
                    message_id=int(message_id),
                )
            )

        def Like(self, user_id: Union[str, int], times: int = 1):
            """发送好友赞（最大 10 次）"""
            return asyncio.create_task(
                self._adapter.call_api(
                    endpoint="send_like",
                    _account_id=self.send_context.get("account_id"),
                    user_id=int(user_id),
                    times=times,
                )
            )

        def Kick(self, user_id: Union[str, int], reject_add_request: bool = False):
            """群组踢人（需通过 To("group", group_id) 指定群）"""
            return asyncio.create_task(
                self._adapter.call_api(
                    endpoint="set_group_kick",
                    _account_id=self.send_context.get("account_id"),
                    group_id=int(self._target_id),
                    user_id=int(user_id),
                    reject_add_request=reject_add_request,
                )
            )

        def Ban(self, user_id: Union[str, int], duration: int = 1800):
            """群组单人禁言（需通过 To("group", group_id) 指定群）"""
            return asyncio.create_task(
                self._adapter.call_api(
                    endpoint="set_group_ban",
                    _account_id=self.send_context.get("account_id"),
                    group_id=int(self._target_id),
                    user_id=int(user_id),
                    duration=duration,
                )
            )

        def WholeBan(self, enable: bool = True):
            """群组全员禁言（需通过 To("group", group_id) 指定群）"""
            return asyncio.create_task(
                self._adapter.call_api(
                    endpoint="set_group_whole_ban",
                    _account_id=self.send_context.get("account_id"),
                    group_id=int(self._target_id),
                    enable=enable,
                )
            )

        def SetAdmin(self, user_id: Union[str, int], enable: bool = True):
            """设置/取消群管理员（需通过 To("group", group_id) 指定群）"""
            return asyncio.create_task(
                self._adapter.call_api(
                    endpoint="set_group_admin",
                    _account_id=self.send_context.get("account_id"),
                    group_id=int(self._target_id),
                    user_id=int(user_id),
                    enable=enable,
                )
            )

        def SetCard(self, user_id: Union[str, int], card: str = ""):
            """设置群名片（需通过 To("group", group_id) 指定群）"""
            return asyncio.create_task(
                self._adapter.call_api(
                    endpoint="set_group_card",
                    _account_id=self.send_context.get("account_id"),
                    group_id=int(self._target_id),
                    user_id=int(user_id),
                    card=card,
                )
            )

        def SetGroupName(self, name: str):
            """设置群名（需通过 To("group", group_id) 指定群）"""
            return asyncio.create_task(
                self._adapter.call_api(
                    endpoint="set_group_name",
                    _account_id=self.send_context.get("account_id"),
                    group_id=int(self._target_id),
                    group_name=name,
                )
            )

        def Leave(self, is_dismiss: bool = False):
            """退群（需通过 To("group", group_id) 指定群）"""
            return asyncio.create_task(
                self._adapter.call_api(
                    endpoint="set_group_leave",
                    _account_id=self.send_context.get("account_id"),
                    group_id=int(self._target_id),
                    is_dismiss=is_dismiss,
                )
            )

        def SetTitle(self, user_id: Union[str, int], title: str = ""):
            """设置群头衔（需通过 To("group", group_id) 指定群）"""
            return asyncio.create_task(
                self._adapter.call_api(
                    endpoint="set_group_special_title",
                    _account_id=self.send_context.get("account_id"),
                    group_id=int(self._target_id),
                    user_id=int(user_id),
                    special_title=title,
                )
            )

        def SetPortrait(self, file: Union[str, bytes]):
            """设置群头像（需通过 To("group", group_id) 指定群）"""
            converted = self._file_to_base64(file)
            if converted is None:
                return asyncio.create_task(self._file_read_failed(file))
            return asyncio.create_task(
                self._adapter.call_api(
                    endpoint="set_group_portrait",
                    _account_id=self.send_context.get("account_id"),
                    group_id=int(self._target_id),
                    file=converted,
                )
            )

        # ==================== 已废弃的查询方法（推荐使用 Api DSL） ====================

        def GetMsg(self, message_id: Union[str, int]):
            """[已废弃] 获取消息内容，推荐使用 Api.call('get_msg', ...)"""
            _deprecation_warning("GetMsg", "Api.call('get_msg', ...)")
            return asyncio.create_task(
                self._adapter.call_api(
                    endpoint="get_msg",
                    _account_id=self.send_context.get("account_id"),
                    message_id=int(message_id),
                )
            )

        def GetForwardMsg(self, id: Union[str, int]):
            """[已废弃] 获取合并转发消息，推荐使用 Api.call('get_forward_msg', ...)"""
            _deprecation_warning("GetForwardMsg", "Api.call('get_forward_msg', ...)")
            return asyncio.create_task(
                self._adapter.call_api(
                    endpoint="get_forward_msg",
                    _account_id=self.send_context.get("account_id"),
                    id=str(id),
                )
            )

        def GetLoginInfo(self):
            """[已废弃] 获取登录号信息，推荐使用 Api.get_self_info()"""
            _deprecation_warning("GetLoginInfo", "Api.get_self_info()")
            return asyncio.create_task(
                self._adapter.call_api(
                    endpoint="get_login_info",
                    _account_id=self.send_context.get("account_id"),
                )
            )

        def GetFriendList(self):
            """[已废弃] 获取好友列表，推荐使用 Api.get_friend_list()"""
            _deprecation_warning("GetFriendList", "Api.get_friend_list()")
            return asyncio.create_task(
                self._adapter.call_api(
                    endpoint="get_friend_list",
                    _account_id=self.send_context.get("account_id"),
                )
            )

        def GetGroupInfo(self):
            """[已废弃] 获取群信息，推荐使用 Api.get_group_info(group_id)"""
            _deprecation_warning("GetGroupInfo", "Api.get_group_info(group_id)")
            return asyncio.create_task(
                self._adapter.call_api(
                    endpoint="get_group_info",
                    _account_id=self.send_context.get("account_id"),
                    group_id=int(self._target_id),
                )
            )

        def GetGroupList(self):
            """[已废弃] 获取群列表，推荐使用 Api.get_group_list()"""
            _deprecation_warning("GetGroupList", "Api.get_group_list()")
            return asyncio.create_task(
                self._adapter.call_api(
                    endpoint="get_group_list",
                    _account_id=self.send_context.get("account_id"),
                )
            )

        def GetGroupMemberInfo(self, user_id: Union[str, int]):
            """[已废弃] 获取群成员信息，推荐使用 Api.get_group_member_info(group_id, user_id)"""
            _deprecation_warning(
                "GetGroupMemberInfo", "Api.get_group_member_info(group_id, user_id)"
            )
            return asyncio.create_task(
                self._adapter.call_api(
                    endpoint="get_group_member_info",
                    _account_id=self.send_context.get("account_id"),
                    group_id=int(self._target_id),
                    user_id=int(user_id),
                )
            )

        def GetGroupMemberList(self):
            """[已废弃] 获取群成员列表，推荐使用 Api.get_group_member_list(group_id)"""
            _deprecation_warning(
                "GetGroupMemberList", "Api.get_group_member_list(group_id)"
            )
            return asyncio.create_task(
                self._adapter.call_api(
                    endpoint="get_group_member_list",
                    _account_id=self.send_context.get("account_id"),
                    group_id=int(self._target_id),
                )
            )

        def _convert_ob12_to_ob11(self, message: List[Dict]) -> List[Dict]:
            """
            将 OB12 消息段转换为 OB11 格式

            {!--< internal-use >!--}
            """
            ob11_message = []

            for segment in message:
                seg_type = segment.get("type", "")
                seg_data = segment.get("data", {})

                if seg_type == "text":
                    ob11_message.append(
                        {"type": "text", "data": {"text": seg_data.get("text", "")}}
                    )
                elif seg_type == "image":
                    file = seg_data.get("file") or seg_data.get("url", "")
                    if isinstance(file, bytes):
                        file = "base64://" + _base64.b64encode(file).decode("ascii")
                    ob11_message.append({"type": "image", "data": {"file": file}})
                elif seg_type in ("audio", "record"):
                    file = seg_data.get("file") or seg_data.get("url", "")
                    if isinstance(file, bytes):
                        file = "base64://" + _base64.b64encode(file).decode("ascii")
                    ob11_message.append({"type": "record", "data": {"file": file}})
                elif seg_type == "video":
                    file = seg_data.get("file") or seg_data.get("url", "")
                    if isinstance(file, bytes):
                        file = "base64://" + _base64.b64encode(file).decode("ascii")
                    ob11_message.append({"type": "video", "data": {"file": file}})
                elif seg_type == "file":
                    file = seg_data.get("file") or seg_data.get("url", "")
                    if isinstance(file, bytes):
                        file = "base64://" + _base64.b64encode(file).decode("ascii")
                    # filename 为 SDK 标准键，file_name 为本适配器历史键
                    file_name = seg_data.get("filename") or seg_data.get("file_name", "")
                    data = {"file": file}
                    if file_name:
                        data["name"] = file_name
                    ob11_message.append({"type": "file", "data": data})
                elif seg_type == "face":
                    ob11_message.append(
                        {"type": "face", "data": {"id": seg_data.get("id", "")}}
                    )
                elif seg_type in ("mention", "at"):
                    ob11_message.append(
                        {
                            "type": "at",
                            "data": {
                                "qq": str(
                                    seg_data.get("user_id", seg_data.get("qq", ""))
                                )
                            },
                        }
                    )
                elif seg_type == "mention_all":
                    ob11_message.append({"type": "at", "data": {"qq": "all"}})
                elif seg_type == "reply":
                    ob11_message.append(
                        {
                            "type": "reply",
                            "data": {
                                "id": str(
                                    seg_data.get("message_id", seg_data.get("id", ""))
                                )
                            },
                        }
                    )
                elif seg_type.startswith("onebot11_"):
                    cq_type = seg_type[10:]
                    ob11_message.append({"type": cq_type, "data": seg_data})
                else:
                    self._adapter.logger.warning(
                        f"未知的消息段类型 {seg_type!r}，原样透传给 OneBot 实现"
                    )
                    ob11_message.append({"type": seg_type, "data": seg_data})

            return ob11_message

    class Request(RequestDSL):
        """
        OneBot11 请求处理 DSL

        用于处理好友请求和群请求（加群/邀请），提供接受和拒绝操作。
        端点路由优先级：kwargs 显式传参 > 事件留存上下文 > 回退好友端点并告警。
        """

        def _route(self, **kwargs) -> dict[str, Any]:
            # 只取标准路由参数；_request_type 等下划线私有名一律忽略
            cached = self._adapter._request_ctx.get(self._request_id, {})
            ctx = {
                k: kwargs.get(k) or cached.get(k)
                for k in ("request_type", "sub_type", "group_id")
            }
            ctx["account"] = kwargs.get("account") or cached.get("account")
            if not ctx["request_type"]:
                self._adapter.logger.warning(
                    f"请求 {self._request_id} 类型未知，按好友端点回退"
                )
                ctx["request_type"] = "friend"
            return ctx

        def _resolve_or_fail(self, account):
            """
            审批账户归属校验：解析失败快速失败（34005），不回退默认账户

            回退默认账户会把操作打到错误连接（flag 在该账户会话不存在，
            平台报 invalid，多账户下表现为「只有第一个账户能操作」）。

            :param account: 审批目标账户标识（账户名 / bot_id / Using 传入值）
            :return: ((账户名, 账户实例), None) 或 (None, 错误标记)
            """
            if not account:
                return None, None
            # 运行时 bot_id 表反查（事件到达即回填，本事件链内必命中）：
            # 覆盖 _accounts_data 未填充 / accounts property 重建实例导致
            # setattr 回填不可见的形态
            runtime = getattr(self._adapter, "_bot_ids", {}) or {}
            for rt_name, rt_id in runtime.items():
                if str(account) == str(rt_id):
                    resolved = self._adapter._resolve_account(rt_name)
                    return resolved, None
            name, inst = self._adapter._resolve_account(account)
            hit = str(account) == str(name) or str(account) == str(
                getattr(inst, "bot_id", "") or ""
            )
            if not hit:
                self._adapter.logger.warning(
                    f"请求 {self._request_id} 的账户 {account} 无法解析，拒绝回退默认账户"
                )
                return None, "34005"
            return (name, inst), None

        async def _do_accept(self, **kwargs) -> dict[str, Any]:
            return await self._do_action(approve=True, **kwargs)

        async def _do_reject(self, **kwargs) -> dict[str, Any]:
            return await self._do_action(approve=False, **kwargs)

        async def _do_action(self, approve: bool, **kwargs) -> dict[str, Any]:
            ctx = self._route(**kwargs)
            # Using() > 事件链自动绑定（request_context）> 留存账户兜底
            account = self.request_context.get("account_id") or ctx.get("account")
            _resolved, fail = self._resolve_or_fail(account)
            if fail:
                return self._adapter.make_error(
                    retcode=34005,
                    message=f"请求账户 {account} 无法解析到账户实例",
                )
            if _resolved and _resolved[0]:
                # 归属校验命中后改传账户名（第一优先级精确匹配，避免
                # 数字 bot_id 依赖运行期回填的窗口期）
                account = _resolved[0]
            try:
                if ctx["request_type"] == "group":
                    result = await self._adapter.call_api(
                        endpoint="set_group_add_request",
                        account_id=account,
                        flag=self._request_id,
                        sub_type=ctx.get("sub_type") or "add",
                        approve=approve,
                    )
                else:
                    result = await self._adapter.call_api(
                        endpoint="set_friend_add_request",
                        account_id=account,
                        flag=self._request_id,
                        approve=approve,
                    )
            except Exception as e:
                return self._adapter.make_error(message=str(e))
            if result.get("status") == "ok":
                self._adapter._request_ctx.pop(self._request_id, None)
                self._adapter._persist_ctx()
            return result

    def __init__(self, sdk_ref=None):
        super().__init__(sdk_ref)
        self._bot_ids: Dict[str, str] = {}
        self._pending_connect_meta: set = set()
        self.connections: Dict[str, Any] = {}
        self._api_response_futures: Dict[str, Dict[str, asyncio.Future]] = {}
        self.reconnect_tasks: Dict[str, asyncio.Task] = {}
        # WS 请求 echo 关联用自增序列：hash() 在并发同参数调用时会碰撞串台
        self._echo_seq = itertools.count(1)
        self._request_ctx: Dict[str, Dict[str, Any]] = {}
        # 拒绝 base64:// 文件上传的账户名集合（upload_group_file/upload_private_file 能力记忆）
        self._file_b64_rejected: set = set()
        self._ctx_store_key = None   # start 时按配置键生成（统一存储单键快照）
        self._running = False
        self.default_timeout = 30
        self.default_retry_interval = 30

        from .Converter import OneBot11Converter

        platform = self._platform or "onebot11"
        self._converter = OneBot11Converter(platform=platform)
        self.convert = self._converter.convert

        self._check_framework_version()
        self._get_logger().info(f"OneBotAdapter v{__version__} 已加载")

    async def _fetch_file_bytes(self, url: str, headers: Optional[dict] = None) -> bytes:
        """下载 URL 文件内容

        :param url: 文件 URL。
        :param headers: 附加请求头。
        :return: [bytes] 文件字节。
        :raises Exception: 网络请求失败时透传底层异常。
        """
        resp = await client.get(url, headers=headers or {}, timeout=FILE_URL_DOWNLOAD_TIMEOUT)
        return await resp.read()

    async def _call_file_upload(
        self,
        endpoint: str,
        account_id: Optional[str],
        name: str,
        target_params: Dict,
        *,
        file_path: Optional[str] = None,
        file_bytes: Optional[bytes] = None,
    ) -> dict:
        """调用 OB11 文件上传端点，file 参数按实现能力选择形态

        OB11 实现对 upload_group_file/upload_private_file 的 file 参数支持不同：
        go-cqhttp 仅接受本地路径，NapCat 支持 base64://。本地路径直传，
        失败回退 base64://；字节内容先 base64://，后端拒绝时写临时文件以
        本地路径重试，并记忆该账户拒绝 base64（后续直走临时文件）。
        两次尝试均失败时透传最后一次后端响应。

        :param endpoint: upload_group_file / upload_private_file。
        :param account_id: 账户名。
        :param name: 文件名。
        :param target_params: 目标参数（group_id 或 user_id）。
        :param file_path: 本地文件路径（与 file_bytes 二选一，路径优先）。
        :param file_bytes: 文件字节。
        :return: [dict] 标准响应。
        """
        rejected = getattr(self, "_file_b64_rejected", None)
        if rejected is None:
            rejected = self._file_b64_rejected = set()
        account_key = account_id or ""

        async def _attempt(file_param: str) -> dict:
            try:
                return await self.call_api(
                    endpoint, _account_id=account_id, file=file_param, name=name, **target_params
                )
            except Exception as e:
                return self.make_error(retcode=33001, message=f"文件上传调用失败: {e}")

        if file_path:
            result = await _attempt(os.path.abspath(file_path))
            if not (isinstance(result, dict) and result.get("status") == "failed"):
                return result
            if file_bytes is None:
                try:
                    with open(file_path, "rb") as f:
                        file_bytes = f.read()
                except Exception as e:
                    # 本地文件不可读时无法回退 base64，透传上一次失败响应
                    self.logger.debug(f"账户 {account_key} 读取上传文件失败，透传失败响应 ({file_path}): {e}")
                    return result
            return await _attempt("base64://" + _base64.b64encode(file_bytes).decode("ascii"))

        if file_bytes is None:
            return self.make_error(retcode=10003, message="文件上传缺少文件内容")

        if account_key not in rejected:
            result = await _attempt("base64://" + _base64.b64encode(file_bytes).decode("ascii"))
            if not (isinstance(result, dict) and result.get("status") == "failed"):
                return result

        fd, temp_path = tempfile.mkstemp(
            prefix="erispulse_upload_", suffix=os.path.splitext(name or "")[1]
        )
        try:
            with os.fdopen(fd, "wb") as f:
                f.write(file_bytes)
            retry = await _attempt(temp_path)
            if isinstance(retry, dict) and retry.get("status") != "failed":
                rejected.add(account_key)
            return retry
        finally:
            try:
                os.unlink(temp_path)
            except OSError as e:
                # best-effort：临时文件可能已被占用/删除，清理失败不阻断响应返回
                self.logger.debug(f"账户 {account_key} 清理上传临时文件失败 ({temp_path}): {e}")

    def remember_request(
        self,
        request_id: str,
        *,
        request_type: str,
        sub_type: Optional[str] = None,
        group_id: Optional[str] = None,
        account: Optional[str] = None,
    ):
        """事件侧留存请求上下文，accept/reject 按此路由端点与账户"""
        now = time.time()
        expired = [k for k, c in self._request_ctx.items() if now - c["ts"] > self._REQ_CTX_TTL]
        for k in expired:
            self._request_ctx.pop(k)
        while len(self._request_ctx) >= self._REQ_CTX_MAX:
            self._request_ctx.pop(min(self._request_ctx, key=lambda k: self._request_ctx[k]["ts"]))
        self._request_ctx[request_id] = {
            "request_type": request_type,
            "sub_type": sub_type,
            "group_id": group_id,
            "account": account,
            "ts": now,
        }
        self._persist_ctx()

    @staticmethod
    def _parse_version(version_str: str) -> tuple:
        """解析版本号为可比较的三元组（忽略 dev/预发布后缀，如 2.8.0-dev.3 → (2, 8, 0)）"""
        parts = []
        for piece in str(version_str).split("."):
            digits = "".join(ch for ch in piece if ch.isdigit())
            parts.append(int(digits) if digits else 0)
        while len(parts) < 3:
            parts.append(0)
        return tuple(parts[:3])

    def _check_framework_version(self):
        """软依赖检测：框架版本过低时打警告（不阻断加载）"""
        try:
            from importlib.metadata import version as _pkg_version

            raw = _pkg_version("ErisPulse")
        except Exception as e:
            # 框架未以分发包安装时取不到版本，跳过版本提示
            self._get_logger().debug(f"读取框架版本失败，跳过版本提示: {e}")
            return
        try:
            if self._parse_version(raw) < MIN_FRAMEWORK_VERSION:
                self._get_logger().warning(
                    f"当前 ErisPulse 版本 {raw} 过低：OneBotAdapter v{__version__} 需要 >= "
                    f"{'.'.join(map(str, MIN_FRAMEWORK_VERSION))}"
                    "（BaseConverter / Api DSL / spawn_background 等特性），"
                    "部分功能可能不可用，建议升级框架"
                )
        except Exception as e:
            # 版本比较失败不阻断加载，仅放弃过低版本提示
            self._get_logger().debug(f"框架版本比较失败，跳过版本提示: {e}")

    def _get_config_key(self) -> str:
        return "OneBotAdapter"

    def _get_bot_id(self, account_name: str) -> str:
        return self._bot_ids.get(account_name, "")

    def _bot_id_display(self, account_name: str) -> str:
        return self._bot_ids.get(account_name, "待确认")

    def _update_bot_id(self, account_name: str, self_id: str):
        old = self._bot_ids.get(account_name)
        if not old:
            self.logger.info(f"账户 {account_name} 自动识别 bot_id: {self_id}")
        elif old != self_id:
            self.logger.warning(f"账户 {account_name} bot_id 变更: {old} → {self_id}")
        self._bot_ids[account_name] = self_id
        account = (self._accounts_data or {}).get(account_name)
        if account is not None:
            setattr(account, "bot_id", self_id)

    async def call_api(self, endpoint: str, _account_id: str = None, **params):
        """
        调用 OneBot11 HTTP API

        通过 WebSocket 连接发送 API 请求并等待响应，支持超时控制和多账户路由。

        :param endpoint: API 端点名称（如 send_msg、get_login_info 等）
        :param _account_id: 账户标识
        :param params: API 参数
        :return: 标准响应结果
        """
        # get_supported_actions 本地应答（不依赖账户连接）；其余动作透传服务端
        if endpoint == "get_supported_actions":
            return self.make_response(data=list(SUPPORTED_ACTIONS))
                # 标准字段 account_id 与旧名 _account_id 双兼容（ApiDSL.Using 传标准名）
        account_id = params.pop("account_id", None) or _account_id
        account_name, account = self._resolve_account(account_id)
        # 剥离 None 参数——OneBot 11 约定缺省参数应省略而非传 null，
        # OneBot实现的参数校验会拒绝 null 值（如私聊 send_msg 携带 group_id: null
        # 报 retcode 1400 "expected a positive integer"），导致消息静默未送达
        params = {key: value for key, value in params.items() if value is not None}

        connection = self.connections.get(account_name)
        if not connection:
            return self.make_error(retcode=33001, message=f"账户 {account_name} 尚未连接")

        if hasattr(connection, "closed") and connection.closed:
            return self.make_error(retcode=33001, message=f"账户 {account_name} 的连接已关闭")

        if account_name not in self._api_response_futures:
            self._api_response_futures[account_name] = {}

        echo = f"ob11-{next(self._echo_seq)}"
        future = asyncio.get_event_loop().create_future()
        self._api_response_futures[account_name][echo] = future

        payload = {"action": endpoint, "params": params, "echo": echo}

        try:
            await connection.send_text(json.dumps(payload))
        except Exception as e:
            self.logger.error(
                f"账户 {account_name} (bot_id: {self._bot_id_display(account_name)}) 发送请求失败: {str(e)}"
            )
            if echo in self._api_response_futures[account_name]:
                del self._api_response_futures[account_name][echo]
            raise

        try:
            self.logger.debug(
                f"账户 {account_name} (bot_id: {self._bot_id_display(account_name)}) 请求: {payload}"
            )

            raw_response = await asyncio.wait_for(future, timeout=self.default_timeout)

            self.logger.debug(
                f"账户 {account_name} (bot_id: {self._bot_id_display(account_name)}) 响应: {raw_response}"
            )

            message_id = ""
            if isinstance(raw_response.get("data"), dict):
                message_id = str(raw_response["data"].get("message_id", ""))

            retcode = raw_response.get("retcode", 0)
            status = "ok" if retcode == 0 else "failed"

            return self.make_response(
                status=status,
                retcode=retcode,
                data=raw_response.get("data"),
                message_id=message_id,
                message=raw_response.get("message", ""),
                raw=raw_response,
            )

        except asyncio.TimeoutError:
            self.logger.error(
                f"账户 {account_name} (bot_id: {self._bot_id_display(account_name)}) API调用超时: {endpoint}"
            )
            if not future.done():
                future.cancel()

            return self.make_error(
                retcode=33001,
                message=f"账户 {account_name} (bot_id: {self._bot_id_display(account_name)}) API调用超时: {endpoint}",
                raw=None,
            )

        finally:

            async def cleanup():
                await asyncio.sleep(0.1)
                if (
                    account_name in self._api_response_futures
                    and echo in self._api_response_futures[account_name]
                ):
                    del self._api_response_futures[account_name][echo]

            asyncio.create_task(cleanup())

    def _ws_reconnect_delay(self, failures: int) -> float:
        """
        计算第 failures 次连续失败后的重连等待秒数

        退避序列为 WS_RECONNECT_BASE_DELAY * 2^(failures-1)，封顶
        WS_RECONNECT_MAX_DELAY，叠加 ±WS_RECONNECT_JITTER 比例抖动；
        failures >= WS_RECONNECT_MAX_FAILURES 时固定返回
        WS_RECONNECT_COOLDOWN（冷却后继续试探，不永久停止）。

        :param failures: int 连续失败次数（>= 1）
        :return: float 等待秒数
        """
        if failures >= self.WS_RECONNECT_MAX_FAILURES:
            return self.WS_RECONNECT_COOLDOWN
        base = min(
            self.WS_RECONNECT_BASE_DELAY * (2 ** (failures - 1)),
            self.WS_RECONNECT_MAX_DELAY,
        )
        return base * (1.0 + random.uniform(-self.WS_RECONNECT_JITTER, self.WS_RECONNECT_JITTER))

    async def _close_ws(self, account_name: str, ws: Any) -> None:
        """
        显式关闭旧 WS 连接并清理登记（幂等，关闭异常不影响重连）

        :param account_name: str 账户名
        :param ws: Any 待关闭的连接对象（可为 None）
        :return: [None] 无返回值
        """
        if ws is not None and self.connections.get(account_name) is ws:
            self.connections.pop(account_name, None)
        if ws is None:
            return
        try:
            await asyncio.wait_for(ws.close(), timeout=self.WS_CLOSE_TIMEOUT)
        except Exception as e:
            # best-effort：连接可能已被对端断开，close 失败/超时不阻断重连
            self.logger.debug(f"账户 {account_name} 关闭旧 WS 连接失败: {e}")

    async def connect(self, account_name: str):
        """
        以 Client 模式连接 OneBot 服务（断线自动重连）

        重连等待为指数退避+抖动+上限，连续失败达上限后进入冷却再试探；
        每轮重连前显式关闭旧连接；连接存活超过 WS_STABLE_SECS 视为稳定，
        断开后退避计数清零。_running 为 False 时退出循环。

        :param account_name: str 账户名
        :return: [None] 无返回值
        :raises ValueError: 账户不存在
        """
        if account_name not in self.accounts:
            raise ValueError(f"账户 {account_name} 不存在")

        account = self.accounts[account_name]
        if account.mode != "client":
            return

        headers = {}
        if account.token:
            headers["Authorization"] = f"Bearer {account.token}"

        url = account.url

        failures = 0
        while self._running:
            ws = None
            connected_at = None
            try:
                self.logger.debug(
                    f"账户 {account_name} 正在连接: url={url}, token={'***' if headers.get('Authorization') else '(none)'}"
                )
                ws = await client.ws_connect(url, headers=headers, heartbeat=self.WS_HEARTBEAT_SECS)
                connected_at = time.monotonic()
                self.logger.debug(
                    f"账户 {account_name} WS对象: closed={ws.closed}, type={type(ws).__name__}"
                )
                self.connections[account_name] = ws
                self.logger.info(
                    f"账户 {account_name} (bot_id: {self._bot_id_display(account_name)}) 连接成功"
                )
                await self.emit_meta("connect", self._get_bot_id(account_name))
                if not self._get_bot_id(account_name):
                    self._pending_connect_meta.add(account_name)
                await self._listen(account_name)
            except Exception as e:
                if not self._running:
                    return
                self.logger.error(
                    f"账户 {account_name} (bot_id: {self._bot_id_display(account_name)}) 连接失败: {str(e)}"
                )
            finally:
                await self._close_ws(account_name, ws)
            if not self._running:
                return
            if connected_at is not None and time.monotonic() - connected_at >= self.WS_STABLE_SECS:
                failures = 0
            failures += 1
            delay = self._ws_reconnect_delay(failures)
            self.logger.info(
                f"账户 {account_name} (bot_id: {self._bot_id_display(account_name)}) "
                f"{delay:.1f}秒后重连（连续失败 {failures} 次）..."
            )
            await asyncio.sleep(delay)

    async def _listen(self, account_name: str):
        """
        监听 WebSocket 连接的消息流

        接收空闲超过 WS_RECEIVE_TIMEOUT 秒判定半开连接并退出（由 connect 重连）；
        CLOSE/ERROR 帧或异常同样退出，退出时发出 disconnect 元事件。

        :param account_name: str 账户名
        :return: [None] 无返回值
        """
        connection = self.connections.get(account_name)
        if not connection:
            return

        account = self.accounts.get(account_name)

        try:
            while True:
                try:
                    msg = await asyncio.wait_for(connection.receive(), timeout=self.WS_RECEIVE_TIMEOUT)
                except asyncio.TimeoutError:
                    self.logger.warning(
                        f"账户 {account_name} (bot_id: {self._bot_id_display(account_name)}) "
                        f"接收空闲超过 {self.WS_RECEIVE_TIMEOUT:.0f} 秒，判定半开连接，触发重连"
                    )
                    break
                if msg.type == WSMessage.TEXT:
                    # 文本帧可能含 token/敏感内容，只留长度不打印内容
                    self.logger.debug(
                        f"账户 {account_name} 收到WS文本 (len={len(str(msg.data))})"
                    )
                    asyncio.create_task(self._handle_message(msg.data, account_name))
                elif msg.type == WSMessage.BINARY:
                    self.logger.debug(f"账户 {account_name} 收到WS二进制数据")
                elif msg.type == WSMessage.CLOSE:
                    self.logger.info(
                        f"账户 {account_name} (bot_id: {self._bot_id_display(account_name)}) 收到CLOSE帧"
                    )
                    break
                elif msg.type == WSMessage.ERROR:
                    self.logger.error(
                        f"账户 {account_name} (bot_id: {self._bot_id_display(account_name)}) 收到ERROR帧"
                    )
                    break
                else:
                    self.logger.warning(
                        f"账户 {account_name} 收到未知消息类型: {msg.type}"
                    )
        except Exception as e:
            self.logger.error(
                f"账户 {account_name} (bot_id: {self._bot_id_display(account_name)}) 监听异常: {str(e)}",
                exc_info=True,
            )
        finally:
            try:
                await self.emit_meta(
                    "disconnect", self._get_bot_id(account_name) if account else ""
                )
            except Exception as e:
                # best-effort：disconnect 元事件发射失败不阻断连接清理
                self.logger.debug(f"账户 {account_name} 断开时发射 disconnect 元事件失败: {e}")
            self.connections.pop(account_name, None)

    async def _handle_message(self, raw_msg: str, account_name: str):
        """处理收到的原始消息"""
        try:
            data = json.loads(raw_msg)
            account = self.accounts.get(account_name)
            if not account:
                return

            if "echo" in data:
                future = self._api_response_futures.get(account_name, {}).get(
                    data["echo"]
                )
                if future and not future.done():
                    future.set_result(data)
                return

            from ErisPulse.Core import adapter as adapter_mgr

            onebot_event = self.convert(data)
            if onebot_event:
                raw_self_id = onebot_event.get("self", {}).get("user_id", "")
                if raw_self_id:
                    self._update_bot_id(account_name, str(raw_self_id))
                    if account_name in self._pending_connect_meta:
                        self._pending_connect_meta.discard(account_name)
                        await self.emit_meta("connect", str(raw_self_id))
                if onebot_event.get("type") == "request" and onebot_event.get("request_id"):
                    self.remember_request(
                        onebot_event["request_id"],
                        request_type=onebot_event.get("detail_type", ""),
                        sub_type=onebot_event.get("sub_type"),
                        group_id=onebot_event.get("group_id"),
                        account=raw_self_id,
                    )
                await adapter_mgr.emit(onebot_event)

        except json.JSONDecodeError as e:
            # 原始帧可能含 token/敏感内容，只留长度与解析错误位置
            self.logger.error(f"账户 {account_name} JSON解析失败 (len={len(raw_msg)}): {e}")
        except Exception as e:
            self.logger.error(f"账户 {account_name} 消息处理异常: {str(e)}")

    async def _ws_handler(self, websocket, account_name: str = "default"):
        """Server 模式 WebSocket 连接处理器"""
        account = self.accounts.get(account_name)
        if account:
            self.logger.info(
                f"账户 {account_name} (bot_id: {self._bot_id_display(account_name)}) 客户端已连接"
            )

        self.connections[account_name] = websocket

        await self.emit_meta(
            "connect", self._get_bot_id(account_name) if account else ""
        )
        if account and not self._get_bot_id(account_name):
            self._pending_connect_meta.add(account_name)

        try:
            while True:
                data = await websocket.receive_text()
                asyncio.create_task(self._handle_message(data, account_name))
        except Exception:
            self.logger.info(
                f"账户 {account_name} (bot_id: {self._bot_id_display(account_name) if account else ''}) 客户端断开连接"
            )
        finally:
            try:
                await self.emit_meta(
                    "disconnect", self._get_bot_id(account_name) if account else ""
                )
            except Exception as e:
                # best-effort：disconnect 元事件发射失败不阻断连接清理
                self.logger.debug(f"账户 {account_name} 断开时发射 disconnect 元事件失败: {e}")
            if account_name in self.connections:
                del self.connections[account_name]

    async def _auth_handler(self, websocket, account_name: str = "default"):
        """Server 模式 WebSocket 认证处理器"""
        if account_name not in self.accounts:
            await websocket.close(code=1008)
            return False

        account = self.accounts[account_name]
        if account.token:
            client_token = websocket.headers.get("Authorization", "").replace(
                "Bearer ", ""
            )
            if not client_token:
                query = dict(websocket.query_params)
                client_token = query.get("token", "")

            if client_token != account.token:
                self.logger.warning(
                    f"账户 {account_name} (bot_id: {self._bot_id_display(account_name)}) Token无效"
                )
                await websocket.close(code=1008)
                return False
        return True

    async def register_websocket(self):
        """注册 Server 模式的 WebSocket 路由"""
        for account_name, account in self.enabled_accounts.items():
            if account.mode == "server":
                path = account.server_path

                def make_ws_handler(name):
                    async def handler(ws):
                        await self._ws_handler(ws, name)

                    return handler

                def make_auth_handler(name):
                    async def handler(ws):
                        return await self._auth_handler(ws, name)

                    return handler

                router.register_websocket(
                    f"{self._platform}_{account_name}",
                    path,
                    make_ws_handler(account_name),
                    auth_handler=make_auth_handler(account_name),
                )
                self.logger.info(
                    f"已注册账户 {account_name} (bot_id: {self._bot_id_display(account_name)}) 的Server路由: {path}"
                )

    def _ctx_key(self) -> str:
        """请求上下文的统一存储键（单键整快照）"""
        if self._ctx_store_key is None:
            self._ctx_store_key = f"{self._get_config_key()}:request_ctx"
        return self._ctx_store_key

    def _persist_ctx(self) -> None:
        """请求上下文单键快照写透（存储不可用降级仅内存，不阻断事件流）"""
        try:
            self.sdk.storage.set(self._ctx_key(), self._request_ctx)
        except Exception as e:
            self._get_logger().warning(f"请求上下文写透失败（降级仅内存）: {e}")

    async def start(self):
        """启动适配器"""
        self._running = True

        # 加载持久化的请求上下文（重启后仍可审批）；存储不可用按冷启动处理
        try:
            loaded = self.sdk.storage.get(self._ctx_key(), {}) or {}
            now = time.time()
            self._request_ctx = {
                k: v for k, v in loaded.items()
                if now - v.get("ts", 0) <= self._REQ_CTX_TTL
            }
        except Exception as e:
            self._get_logger().warning(f"请求上下文加载失败（按冷启动处理）: {e}")

        server_accounts = [
            name for name, acc in self.enabled_accounts.items() if acc.mode == "server"
        ]
        client_accounts = [
            name for name, acc in self.enabled_accounts.items() if acc.mode == "client"
        ]

        if server_accounts:
            await self.register_websocket()

        for account_name in client_accounts:
            self.logger.info(
                f"启动Client模式账户: {account_name} (bot_id: {self._bot_id_display(account_name)})"
            )
            coro = self.connect(account_name)
            # 生命周期任务使用 spawn_background（owner 归属，shutdown 自动回收）
            self.reconnect_tasks[account_name] = (
                spawn_background(coro) if spawn_background is not None else asyncio.create_task(coro)
            )

        enabled_count = len(server_accounts) + len(client_accounts)
        self.logger.info(f"OneBot11适配器启动完成，共 {enabled_count} 个账户")

    async def shutdown(self):
        """关闭适配器"""
        self._running = False

        for task in self.reconnect_tasks.values():
            if not task.done():
                task.cancel()
        self.reconnect_tasks.clear()

        for account_name, connection in list(self.connections.items()):
            account = self.accounts.get(account_name)
            try:
                if hasattr(connection, "closed") and not connection.closed:
                    await connection.close()
            except Exception as e:
                self.logger.error(
                    f"关闭账户 {account_name} (bot_id: {self._bot_id_display(account_name) if account else ''}) 连接失败: {str(e)}"
                )
        self.connections.clear()

        self.logger.info("OneBot11适配器已关闭")
