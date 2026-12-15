[English](platform-features.en.md) | [简体中文](platform-features.md) | [繁體中文](platform-features.zh-TW.md) | [日本語](platform-features.ja.md) | [Русский](platform-features.ru.md)

# OneBot11 Platform Features

OneBot11Adapter is an adapter built on the OneBot V11 protocol.

---

## Document Info

- Module version: 4.6.10
- Maintainer: ErisPulse
- Last updated: 2026-12-15

## Overview

- Platform: OneBot is a chatbot application interface standard
- Adapter name: OneBotAdapter
- Supported protocol/API version: OneBot V11
- Multi-account: multi-account architecture by default; multiple OneBot accounts can be configured and run simultaneously
- Configuration key: `OneBotAdapter`

## v5 paradigm updates (since 4.3.0)

This adapter has completed v5 paradigm alignment (incremental upgrade, API compatible):

- **BaseConverter inheritance**: common converter fields (id/time/platform/self/raw) are built by the framework's build_base_event and overridden by OB11 field names (echo/time/self_id)
- **spawn_background task ownership**: the Client-mode connection task now uses Runtime.spawn_background (owner attribution, automatic reclaim on shutdown)
- **Soft framework dependency**: installing the adapter no longer declares a hard ErisPulse dependency, avoiding pip adjusting the framework version during resolution; runtime detects ErisPulse>=2.7.1 and logs a prompt when too old
- **Startup version log**: prints OneBotAdapter vX.Y.Z loaded at initialization

Existing capabilities (since 4.2.0): multi-account, Api DSL standard action mapping (get_self_info→get_login_info, etc.), Request DSL (friend/group request approval: event.approve() / event.reject()), EventMixin, i18n.

Since 4.3.1 request event handling follows the specification; see the [Standardization alignment](#standardization-alignment) section below.

---
## Standard Api actions (Api DSL)

The adapter automatically maps OneBot12 standard action names to OB11 action names, so modules can call uniformly across platforms:

| OB12 standard action | OB11 action | Description |
|--------------|-----------|------|
| get_self_info | get_login_info | Field standardization user_id/user_name/user_displayname |
| get_user_info | get_stranger_info | Field standardization |
| delete_message | delete_msg | Recall a message |
| leave_group | set_group_leave | Leave a group |
| get_friend_list | get_friend_list | Same action name, pass-through by default |
| get_group_info | get_group_info | Same action name, pass-through by default |
| upload_file | upload_group_file / upload_private_file | Extended group_id/user_id parameters; the file parameter form falls back by implementation capability (local path → base64:// → temp file) |
| get_file / upload_file_fragmented / get_file_fragmented | Same-named or backend extension actions | Pass-through by OB11 backend capability; when unsupported the backend's original error code is returned (no 10002 answered on its behalf) |

> **File upload implementation differences**: OB11 implementations differ in their support for the `file` parameter of `upload_group_file` / `upload_private_file` — go-cqhttp accepts only local paths, NapCat supports `base64://`. Before sending, the adapter chooses the form by source: local paths are sent directly (falling back to `base64://` on failure); bytes/URL use `base64://` first, and if the backend rejects it, a temp file is written and retried as a local path, remembering that account's base64 rejection (subsequent sends go straight to temp files, deleted after use). If both attempts fail, the last backend response is passed through.

### Action declaration (get_supported_actions)

`Api.get_supported_actions()` and `call_api("get_supported_actions")` are answered locally (independent of account connection); data is a sorted array of action names listing only standard actions with a local implementation/mapping on the adapter side:

`delete_message` / `get_self_info` / `get_supported_actions` / `get_user_info` / `leave_group` / `upload_file`

Pass-through semantics (not listed in the declaration):

- OB11 same-named actions (`get_friend_list` / `get_group_info` / `get_group_list` / `get_group_member_info` / `get_group_member_list` / `set_group_name` / `get_status`) are passed through to the server as-is; a standard OB11 server can be expected to support them, and data uses OB11 protocol fields (not normalized to OB12 standard fields)
- OB12-specific action names (12 channel actions, `get_file`, 2 fragmented actions, `get_latest_events`, `get_version`) have no OB11 counterpart; after pass-through the server returns its original error code (the adapter does not answer 10002 on its behalf)
- `send_message` is sent via the Send DSL (`send_msg`) and is not in the call_api action declaration
- `upload_file` additionally requires `group_id` or `user_id` (OB11 upload binds a target)

### Basic usage

```python
from ErisPulse import sdk
onebot = sdk.adapter.get("onebot11")

# Get bot info
result = await onebot.Api.get_self_info()
print(result["data"]["user_id"], result["data"]["user_name"])

# Recall a message
await onebot.Api.delete_message(message_id=123456)

# Upload a group file (local path sent directly; bytes/URL sources fall back to base64/temp file by implementation capability)
result = await onebot.Api.upload_file(type="path", name="file.zip", path="/path/to/file.zip", group_id=123456)

# Specify account (multi-account)
result = await onebot.Api.Using("main").get_self_info()

# Unmapped OB11 actions are called via the call() escape hatch (common for NapCat/Lagrange extensions)
result = await onebot.Api.call("send_poke", group_id=123, user_id=456)
```

### OB11 protocol extensions (common to NapCat/go-cqhttp/SnowLuma)

Frequently used extension actions are wrapped as typed methods (the `OB11ExtensionApi` mixin), supporting IDE completion:

```python
await onebot.Api.send_poke(user_id=789, group_id=123456)
await onebot.Api.set_msg_emoji_like(message_id=123, emoji_id="76")
await onebot.Api.mark_msg_as_read(group_id=123456)
result = await onebot.Api.get_group_msg_history(group_id=123456, count=20)
await onebot.Api.set_essence_msg(message_id=123)
result = await onebot.Api.ocr_image(image="https://example.com/img.png")
```

> Extension actions use OB11 action names directly, without a platform prefix. The few unwrapped actions are called via `Api.call("action_name", ...)`.

### Send query methods (deprecated)

The following Send methods still work but are marked deprecated; the Api DSL is recommended instead:

| Send method (deprecated) | Api DSL replacement |
|------------------|-------------|
| `Send.GetLoginInfo()` | `Api.get_self_info()` |
| `Send.GetFriendList()` | `Api.get_friend_list()` |
| `Send.GetGroupInfo()` | `Api.get_group_info(group_id)` |
| `Send.GetGroupList()` | `Api.get_group_list()` |
| `Send.GetGroupMemberInfo(uid)` | `Api.get_group_member_info(gid, uid)` |
| `Send.GetGroupMemberList()` | `Api.get_group_member_list(gid)` |
| `Send.GetMsg(mid)` | `Api.call("get_msg", message_id=mid)` |
| `Send.GetForwardMsg(id)` | `Api.call("get_forward_msg", id=id)` |

## Standardization alignment

This section describes how the adapter aligns with the ErisPulse standardization specifications. See the SDK documents Request Action Specification (`docs/zh-CN/standards/request-action-spec.md`) and API Response Specification (`docs/zh-CN/standards/api-response.md`) for details.

### Request event handling (since 4.3.1)

The adapter implements receiving and responding to request events per the request action specification:

- **Context retention**: the event entry maps `request_id` to `{request_type, sub_type, group_id, account, ts}` and caches it (TTL 3600 seconds, cap 512 entries, cleaned after successful handling), for subsequent `accept()`/`reject()` routing
- **Endpoint routing priority**: explicit kwargs of `accept()`/`reject()` (`request_type`/`sub_type`/`group_id` are reserved names) > event-retained context > fallback to the friend endpoint (`set_friend_add_request`) with a WARNING
- **Group invitation/join request**: when `request_type == "group"` it routes correctly to `set_group_add_request` (join `sub_type="add"`, invitation `sub_type="invite"`)
- **Deprecation note**: before 4.3.1 the request type was specified via the private parameter `_request_type`; this is deprecated and ignored if passed

### call_api error handling

- When the account is not connected or the connection is closed, `call_api` no longer raises `ConnectionError` but returns a standard failure response (`status="failed"`, `retcode=33001`)
- API call timeouts likewise return a standard failure response (`retcode=33001`)

### Account field dual compatibility

- `call_api` accepts both the standard field `account_id` and the legacy name `_account_id` (standard name preferred); the framework ApiDSL adapts automatically, module code should use `account_id`
- All Send DSL methods read `send_context`: within an event chain the current event's originating account is used automatically; an account explicitly set via `Using()` takes precedence

### Error code specification

| retcode | Meaning | Trigger scenario |
|---------|------|----------|
| 0 | Success | Action executed successfully |
| 33001 | Network error | Account not connected, connection closed, API call timeout |
| 10002 | Unsupported action | Not generated by the adapter itself; the action is decided by the OB11 backend, and when unimplemented its original error code and response are passed through |
| 10003 | Parameter error | Missing required parameters |

> The platform's raw response data is kept in the `onebot11_raw` field.

---
## Supported message sending types

All sending methods use chained syntax, for example:
```python
from ErisPulse.Core import adapter
onebot = adapter.get("onebot11")

# Send with the default account
await onebot.Send.To("group", group_id).Text("Hello World!")

# Send with a specific account
await onebot.Send.Using("main").To("group", group_id).Text("Message from the main account")

# Chain modifiers: @user + reply
await onebot.Send.To("group", group_id).At(123456).Reply(msg_id).Text("Reply message")

# @everyone
await onebot.Send.To("group", group_id).AtAll().Text("Announcement message")
```

### Basic sending methods

- `.Text(text: str)`: send a plain-text message.
- `.Image(file: Union[str, bytes], filename: str = "image.png")`: send an image (URL, Base64 or bytes supported).
- `.Voice(file: Union[str, bytes], filename: str = "voice.amr")`: send a voice message.
- `.Video(file: Union[str, bytes], filename: str = "video.mp4")`: send a video message.
- `.Face(id: Union[str, int])`: send a QQ face.
- `.File(file: Union[str, bytes], filename: str = None)`: send a file to the current session (via `upload_group_file` / `upload_private_file`; local paths sent directly, bytes/base64:///data:/URL fall back to base64/temp file by implementation capability).
- `.Raw_ob12(message: List[Dict], **kwargs)`: send an OneBot12-format message (auto-converted to OB11).
- `.Recall(message_id: Union[str, int])`: recall a message.

### Group operation methods

The following methods require specifying the target group via `To("group", group_id)` and operate using the group context:

- `.Kick(user_id, reject_add_request=False)`: kick a group member.
- `.Ban(user_id, duration=1800)`: mute a group member (seconds); 0 unmutes.
- `.WholeBan(enable=True)`: enable/disable whole-group mute.
- `.SetAdmin(user_id, enable=True)`: set/unset a group admin.
- `.SetCard(user_id, card="")`: set the group card.
- `.SetGroupName(name)`: change the group name.
- `.Leave(is_dismiss=False)`: leave the group (the owner can dismiss it).
- `.SetTitle(user_id, title="")`: set the group title.
- `.SetPortrait(file)`: set the group avatar.

### Query methods

- `.GetMsg(message_id)`: get message content.
- `.GetForwardMsg(id)`: get a merge-forward message.
- `.GetLoginInfo()`: get the current login account info.
- `.GetFriendList()`: get the friend list.
- `.GetGroupInfo()`: get group info (requires `To("group", group_id)`).
- `.GetGroupList()`: get the group list.
- `.GetGroupMemberInfo(user_id)`: get group member info (requires `To("group", group_id)`).
- `.GetGroupMemberList()`: get the group member list (requires `To("group", group_id)`).

### Friend operation methods

- `.Like(user_id, times=1)`: send a friend like (up to 10 times).

### Chain modifier methods (composable)

Chain modifier methods return `self`, support chaining, and must be called before the final sending method:

- `.At(user_id: Union[str, int], name: str = None)`: @ a given user (can be called multiple times).
- `.AtAll()`: @ everyone.
- `.Reply(message_id: Union[str, int])`: reply to a given message.

### Chained call examples

```python
# Basic send
await onebot.Send.To("group", 123456).Text("Hello")

# @ a single user
await onebot.Send.To("group", 123456).At(789012).Text("Hello")

# @ multiple users
await onebot.Send.To("group", 123456).At(111).At(222).At(333).Text("Hello everyone")

# Send an OneBot12-format message
ob12_msg = [{"type": "text", "data": {"text": "Hello"}}]
await onebot.Send.To("group", 123456).Raw_ob12(ob12_msg)

# Like
await onebot.Send.Like(123456, times=10)

# Mute a group member
await onebot.Send.To("group", 123456).Ban(789012, duration=3600)

# Unmute
await onebot.Send.To("group", 123456).Ban(789012, duration=0)

# Kick
await onebot.Send.To("group", 123456).Kick(789012)

# Set a group admin
await onebot.Send.To("group", 123456).SetAdmin(789012)

# Change the group name
await onebot.Send.To("group", 123456).SetGroupName("New group name")

# Get group info
result = await onebot.Send.To("group", 123456).GetGroupInfo()

# Operate with a specified account
await onebot.Send.Using("main").To("group", 123456).Ban(789012)
```

### Unsupported type handling

If an undefined sending method is called, the adapter returns a text prompt:
```python
# Call a nonexistent method
await onebot.Send.To("group", 123456).SomeUnsupportedMethod(arg1, arg2)
# Actually sent: "[Unsupported send type] method: SomeUnsupportedMethod, args: [...]"
```

## Request operations (Request DSL)

The adapter provides a request operation DSL for approve/reject of friend requests and group requests (join/invitation).

### Event shortcut methods

Request events support the `event.approve()` and `event.reject()` shortcuts, which call the Request DSL internally:

```python
from ErisPulse.Core.Event import request

@request.on_friend_request()
async def handle_friend_request(event):
    comment = event.get("comment", "")

    if comment == "passphrase":
        await event.approve()
    else:
        await event.reject()

@request.on_group_request()
async def handle_group_request(event):
    group_id = event.get("group_id")
    await event.approve()
```

### Calling Request DSL manually

```python
# Approve the request
await onebot.Request("flag_string").accept()

# Reject the request
await onebot.Request("flag_string").reject()

# Operate with a specified account
await onebot.Request("flag_string").Using("main").accept()
```

### Full example

```python
from ErisPulse.Core.Event import request

@request.on_friend_request()
async def handle_friend_request(event):
    comment = event.get("comment", "")

    # Option 1: use the Event shortcut
    if comment == "passphrase":
        await event.approve()
    else:
        await event.reject()

    # Option 2: use the Request DSL
    flag = event.get("flag")
    if comment == "passphrase":
        await onebot.Request(flag).accept()
    else:
        await onebot.Request(flag).reject()
```

### Request operation return value

```python
{
    "status": "ok",
    "retcode": 0,
    "data": {...},
    "message_id": "",
    "message": ""
}
```

## Event type mapping

### Standard OB12 mapping

| OB11 original type | Converted detail_type | Description |
|--------------|-------------------|------|
| message_type: private | `private` | Private message |
| message_type: group | `group` | Group message |
| request_type: friend | `friend` | Friend request |
| request_type: group | `group` | Group request |
| meta_event_type: heartbeat | `heartbeat` | Heartbeat |
| notice_type: group_upload | `group_file_upload` | Group file upload |
| notice_type: group_admin | `group_admin_change` | Group admin change |
| notice_type: group_increase | `group_member_increase` | Group member increase |
| notice_type: group_decrease | `group_member_decrease` | Group member decrease |
| notice_type: group_ban | `group_ban` | Group mute |
| notice_type: friend_add | `friend_increase` | Friend added |
| notice_type: friend_delete | `friend_decrease` | Friend deleted |
| notice_type: group_recall / friend_recall | `message_recall` | Message recall |

### Platform-specific events (onebot11_ prefix)

| OB11 original type | Converted detail_type | Description |
|--------------|-------------------|------|
| meta_event_type: lifecycle | `onebot11_lifecycle` | OneBot implementation lifecycle |
| notify + sub_type: honor | `onebot11_honor` | Group honor change |
| notify + sub_type: poke | `onebot11_poke` | Poke |
| notify + sub_type: lucky_king | `onebot11_lucky_king` | Group red-packet lucky king |
| Unknown CQ code type | Segment `onebot11_{type}` | Unrecognized CQ code |

### Event examples

```json
// Friend request
{
  "type": "request",
  "detail_type": "friend",
  "user_id": "789012",
  "comment": "Please add me as a friend",
  "request_id": "flag_abc123",
  "flag": "flag_abc123"
}

// Heartbeat
{
  "type": "meta_event",
  "detail_type": "heartbeat",
  "interval": 5000,
  "status": {...}
}

// Lifecycle (platform-specific)
{
  "type": "meta_event",
  "detail_type": "onebot11_lifecycle",
  "sub_type": "enable"
}

// Poke (platform-specific)
{
  "type": "notice",
  "detail_type": "onebot11_poke",
  "group_id": "123456",
  "user_id": "789012",
  "target_id": "345678"
}

// Group red-packet lucky king (platform-specific)
{
  "type": "notice",
  "detail_type": "onebot11_lucky_king",
  "group_id": "123456",
  "user_id": "789012",
  "target_id": "345678"
}

// Honor change (platform-specific)
{
  "type": "notice",
  "detail_type": "onebot11_honor",
  "group_id": "123456",
  "user_id": "789012",
  "honor_type": "talkative"
}

// CQ code extension segment
{
  "type": "message",
  "message": [
    {"type": "onebot11_shake", "data": {}}
  ]
}
```

### Extension fields

- All specific fields are marked with the `onebot11_` prefix
- Original event data is kept in the `onebot11_raw` field
- The original event type is kept in the `onebot11_raw_type` field
- CQ codes in message content are converted to the corresponding segments (standard types have no prefix; unknown types get the `onebot11_` prefix)
- Reply messages add a `reply`-type segment
- @ messages add a `mention`-type segment

## Event extension methods

The OneBot11 adapter registers the following platform-specific methods on event objects, callable directly in event handlers:

```python
from ErisPulse.Core.Event import message

@message.on_message()
async def handle_message(event):
    raw_event = event.get_raw_event()
    raw_self_id = event.get_raw_self_id()
    sender_info = event.get_sender_info()
    sender_role = event.get_sender_role()
```

### Method list

| Method | Return type | Description |
|------|----------|------|
| `get_raw_event()` | `dict` | Get the full original OneBot11 event data |
| `get_raw_self_id()` | `str` | Get the original self_id (the bot's QQ number) |
| `get_sender_info()` | `dict` | Get full sender info (including nickname, role, level, etc.) |
| `get_sender_role()` | `str` | Get the sender's role in the group (owner/admin/member) |
| `get_sender_level()` | `int` | Get the sender's level |
| `get_sender_title()` | `str` | Get the sender's group title |
| `is_system_message()` | `bool` | Whether it is a system message (sub_type == "system") |

### Usage example

```python
from ErisPulse.Core.Event import message, command

@message.on_group_message()
async def handle_group(event):
    role = event.get_sender_role()
    if role == "admin" or role == "owner":
        await event.reply("Hello, admin!")

    title = event.get_sender_title()
    if title:
        await event.reply(f"Your title is: {title}")

@command("whoami")
async def whoami(event):
    info = event.get_sender_info()
    nickname = info.get("nickname", "Unknown")
    level = event.get_sender_level()
    await event.reply(f"Nickname: {nickname}, level: {level}")
```

## Configuration options

The OneBot11 adapter uses a multi-account architecture; each account is configured independently. The configuration key is `OneBotAdapter`.

### Account configuration fields

| Field | Type | Required | Default | Description |
|------|------|------|--------|------|
| `bot_id` | `str` | Yes | `""` | Bot QQ number, identifies the account |
| `mode` | `str` | No | `"server"` | Run mode: `"server"` (passive listen) or `"client"` (active connect) |
| `url` | `str` | No | `"ws://127.0.0.1:3001"` | WebSocket address for Client mode |
| `token` | `str` | No | `""` | Authentication Token (Client-mode connection Token / Server-mode verification Token) |
| `server_path` | `str` | No | `"/"` | WebSocket path for Server mode |
| `enabled` | `bool` | No | `true` | Whether to enable this account |
| `name` | `str` | No | `""` | Account remark name |

### Built-in defaults

- Reconnect interval: 30 seconds
- API call timeout: 30 seconds

### Configuration example

```toml
[OneBotAdapter.accounts.main]
bot_id = "123456789"
mode = "server"
server_path = "/onebot-main"
token = "main_token"
enabled = true

[OneBotAdapter.accounts.backup]
bot_id = "987654321"
mode = "client"
url = "ws://127.0.0.1:3002"
token = "backup_token"
enabled = true

[OneBotAdapter.accounts.test]
bot_id = "111222333"
mode = "client"
url = "ws://127.0.0.1:3003"
enabled = false
```

### Default configuration

If no account is configured, the adapter creates one automatically:
```toml
[OneBotAdapter.accounts.default]
bot_id = ""
mode = "server"
server_path = "/"
enabled = true
```

## Sending method return values

All sending methods return a Task object that can be awaited directly for the send result. Results follow the ErisPulse adapter standardized return specification:

```python
{
    "status": "ok",
    "retcode": 0,
    "data": {...},
    "message_id": "123456",
    "message": "",
    "onebot11_raw": {...}
}
```

### Multi-account sending syntax

```python
# Account selection methods
await onebot.Send.Using("main").To("group", 123456).Text("Main account message")
await onebot.Send.Using("backup").To("group", 123456).Image("http://example.com/image.jpg")

# Select the account by bot_id
await onebot.Send.Using("123456789").To("group", 123456).Text("Selected by QQ number")

# API call form
await onebot.call_api("send_msg", account_id="main", group_id=123456, message="Hello")
```

### Account resolution priority

Resolution priority of the `account_id` parameter in `call_api` and `Using()`:
1. Exact match of the account name
2. Match the `bot_id` field
3. Match any `str`-typed field of the account
4. Fall back to the first enabled account

## Asynchronous processing

The OneBot11 adapter uses an asynchronous non-blocking design, ensuring:
1. Message sending does not block the event handling loop
2. Multiple concurrent send operations can proceed simultaneously
3. API responses are handled promptly
4. The WebSocket connection stays active
5. Multi-account concurrent processing; each account runs independently

## Error handling

The adapter provides a complete error handling mechanism:
1. Automatic reconnection on network errors (per-account independent reconnection, 30-second interval)
2. API call timeout handling (fixed 30-second timeout; timeout returns the `retcode=33001` standard failure response)
3. When the account is not connected / the connection is closed, `call_api` returns the `retcode=33001` standard failure response instead of raising `ConnectionError`
4. Automatic interval-based retries on connection failure

## Event handling enhancements

In multi-account mode, account information is added to all events automatically:
```python
{
    "type": "message",
    "detail_type": "private",
    "self": {"user_id": "123456789", "platform": "onebot11"},
    "platform": "onebot11",
    // ... other event fields
}
```

The adapter maintains a `self_id → account_name` mapping automatically; `event.reply()` routes to the originating account correctly without manually specifying an account.

## Management interface

```python
# Get all account info
accounts = onebot.accounts

# Check account connection status
connection_status = {
    account_id: connection is not None and not connection.closed
    for account_id, connection in onebot.connections.items()
}

# Dynamically enable/disable an account (requires adapter restart)
onebot.accounts["test"].enabled = False
```

## Automatic self_id mapping

The adapter automatically builds a mapping from OneBot `self_id` (QQ number) to `account_name` for event return routing:

```python
# Done automatically inside the adapter
# When an event is received, self.user_id is filled with bot_id
# The adapter records automatically: self_id("123456789") → account_name("main")

# So event.reply() can automatically find the correct account to send from
@message.on_message()
async def handler(event):
    await event.reply("Automatically routed to the correct account")
```
