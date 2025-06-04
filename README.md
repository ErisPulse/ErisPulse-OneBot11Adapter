[English](README.md) | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-TW.md) | [日本語](README.ja.md) | [Русский](README.ru.md)

<div align="center">

<img src="https://raw.githubusercontent.com/ErisPulse/ErisPulse/main/.github/assets/ErisPulseLogo.png" width="180" alt="ErisPulse-OneBot11Adapter" />

# ErisPulse-OneBot11Adapter

**ErisPulse OneBot 11 adapter — compatible with any V11 protocol implementation**

<p>
  <a href="https://github.com/ErisPulse/ErisPulse/blob/main/LICENSE"><img src="https://img.shields.io/badge/License-MIT-blue?style=for-the-badge" alt="License"></a>
  <img src="https://raw.githubusercontent.com/ErisPulse/.github/main/assets/badges/adapter.svg" alt="ErisPulse">
</p>

</div>

---

## Overview
OneBotAdapter is an **OneBot V11 protocol adapter module** built on the [ErisPulse](https://github.com/ErisPulse/ErisPulse/) architecture. It provides unified event handling, connection management, and supports both Server and Connect run modes.

---

### Message sending examples (DSL chained style)

#### Text message
```python
await onebot.Send.To("group", 123456).Text("Hello World!")
```

#### Image message
```python
await onebot.Send.To("user", 123456).Image("http://example.com/image.jpg")
```

#### Voice message
```python
await onebot.Send.To("user", 123456).Voice("http://example.com/audio.mp3")
```

#### Video message
```python
await onebot.Send.To("group", 123456).Video("http://example.com/video.mp4")
```

#### Face message
```python
await onebot.Send.To("user", 123456).Face(1)  # Send the face with ID 1
```

#### @ message
```python
await onebot.Send.To("group", 123456).At(789012, "Username")
```

#### Rock-paper-scissors message
```python
await onebot.Send.To("user", 123456).Rps()
```

#### Dice message
```python
await onebot.Send.To("user", 123456).Dice()
```

#### Location message
```python
await onebot.Send.To("group", 123456).Location(39.9042, 116.4074, "Beijing", "Capital of the People's Republic of China")
```

#### Music share
```python
await onebot.Send.To("user", 123456).Music(
    type="custom",
    url="https://music.163.com/#/song?id=123456",
    audio="https://music.163.com/song/media/outer/url?id=123456.mp3",
    title="Test music",
    content="ErisPulse test",
    image="https://http.cat/200"
)
```

#### XML message
```python
xml_data = '''<?xml version='1.0' encoding='UTF-8' standalone='yes' ?>
<msg serviceID="1" templateID="1" action="web" brief="Test XML" 
     sourceName="ErisPulse" url="https://github.com">
    <item layout="2">
        <picture cover="https://http.cat/200"/>
        <title>XML message test</title>
        <summary>This is an XML-format message</summary>
    </item>
</msg>'''
await onebot.Send.To("user", 123456).Xml(xml_data)
```

#### JSON message
```python
json_data = '{"app":"com.tencent.miniapp","desc":"ErisPulse test","view":"notification","ver":"0.0.1","prompt":"[ErisPulse JSON message]","appID":"","sourceName":"ErisPulse","actionData":"{\"type\":\"jump\",\"url\":\"https://github.com\"}","content":"[\\"ErisPulse test JSON message\\"]","sourceUrl":"","meta":{"notification":{"appInfo.icon":10001,"appInfo.name":"ErisPulse","data":[{"title":"JSON message test","value":"This is a JSON-format message"}],"title":"ErisPulse notification","button":[{"name":"View details"}],"emphasis_keyword":""}},"text":"","extra":""}'
await onebot.Send.To("user", 123456).Json(json_data)
```

#### Poke
```python
await onebot.Send.To("user", 123456).Poke("poke", 789012)
```

#### Send native CQ message
```python
await onebot.Send.To("user", 123456).Raw([
    {"type": "text", "data": {"text": "Hello"}},
    {"type": "image", "data": {"file": "http://example.com/image.png"}}
])
```

#### Recall message
```python
await onebot.Send.To("group", 123456).Recall(123456789)
```

#### Edit message
```python
await onebot.Send.To("user", 123456).Edit(123456789, "Edited content")
```

#### Batch send
```python
await onebot.Send.To("user", [123456, 789012, 345678]).Batch(["123456", "789012", "345678"], "Batch message")
```

#### Group management: kick
```python
await onebot.Send.To("group", 123456).Kick(789012)
```

#### Group management: mute
```python
await onebot.Send.To("group", 123456).Ban(789012, duration=1800)  # Mute for 30 minutes
await onebot.Send.To("group", 123456).Ban(789012, duration=0)     # Unmute
```

#### Group management: whole-group mute
```python
await onebot.Send.To("group", 123456).WholeBan(enable=True)
```

#### Group management: set admin
```python
await onebot.Send.To("group", 123456).SetAdmin(789012, enable=True)
```

#### Group management: set group card
```python
await onebot.Send.To("group", 123456).SetCard(789012, "New card")
```

#### Group management: set group name
```python
await onebot.Send.To("group", 123456).SetGroupName("New group name")
```

#### Group management: leave group
```python
await onebot.Send.To("group", 123456).Leave()
```

#### Group management: set title
```python
await onebot.Send.To("group", 123456).SetTitle(789012, "Exclusive title")
```

#### Group management: set group avatar
```python
await onebot.Send.To("group", 123456).SetPortrait("http://example.com/avatar.jpg")
```

#### Get message
```python
await onebot.Send.GetMsg(123456789)
```

#### Get login info
```python
await onebot.Send.GetLoginInfo()
```

#### Get friend list
```python
await onebot.Send.GetFriendList()
```

#### Get group info
```python
await onebot.Send.To("group", 123456).GetGroupInfo()
```

#### Get group list
```python
await onebot.Send.GetGroupList()
```

#### Get group member info
```python
await onebot.Send.To("group", 123456).GetGroupMemberInfo(789012)
```

#### Get group member list
```python
await onebot.Send.To("group", 123456).GetGroupMemberList()
```

#### Send file
```python
await onebot.Send.To("user", 123456).File("http://example.com/file.pdf")
```

#### Like
```python
await onebot.Send.To("user", 123456).Like(789012, times=10)
```

---

## Request handling

Friend requests and group requests (join application/invitation) are converted into standard `request` events: `detail_type` is `friend` / `group`, group requests carry `sub_type` (`add` join application / `invite` group invitation), and `request_id` is the OB11 `flag`. Approve or reject with the Request DSL:

```python
from ErisPulse.Core.Event import request

@request.on_request()
async def handle_request(event):
    if event.get_platform() == "onebot11":
        await onebot.Request(event.get("request_id")).accept()  # or .reject()
```

On receiving a request event the adapter retains a `request_id → {request type, sub type, group id, account}` context (TTL 1 hour, capacity cap 512 entries, cleaned after a successful operation) and auto-routes the endpoint accordingly: group requests use `set_group_add_request`, friend requests use `set_friend_add_request`. In multi-account mode, without an explicit `Using()`, the request is handled by the account the event arrived on; if the context is expired/lost it falls back to the friend endpoint and logs a WARNING, or you can override with explicit parameters:

```python
await onebot.Request(flag).accept(request_type="group", sub_type="invite", group_id=123456)
```

---

## Supported message types and methods

| Method | Parameters | Purpose |
|----------|----------|------|
| `.Text(text: str)` | Send a plain-text message | Basic message type |
| `.Image(file: str/bytes)` | Send an image message (URL, Base64 or bytes) | CQ format supported |
| `.Voice(file: str/bytes)` | Send a voice message | CQ format supported |
| `.Video(file: str/bytes)` | Send a video message | CQ format supported |
| `.Face(id: Union[str, int])` | Send a face | CQ-code face |
| `.At(user_id: Union[str, int], name: str = None)` | Send an @ message | Group @ feature |
| `.Rps()` | Send a rock-paper-scissors magic face | Interactive face |
| `.Dice()` | Send a dice magic face | Interactive face |
| `.Shake()` | Send a window shake (poke) | Interactive feature |
| `.Location(lat: float, lon: float, title: str = "", content: str = "")` | Send a location | Location share |
| `.Music(type: str, ...)` | Send a music share | Music share |
| `.Reply(message_id: Union[str, int])` | Send a reply message | Message reply |
| `.Xml(data: str)` | Send an XML message | Rich media message |
| `.Json(data: str)` | Send a JSON message | Rich media message |
| `.Poke(type: str, id: Union[str, int] = None, name: str = None)` | Send a poke | Interactive feature |
| `.Raw(message_list: List[Dict])` | Send a raw OneBot message structure | Custom message content |
| `.Recall(message_id: Union[str, int])` | Recall a given message | Message management |
| `.Edit(message_id: Union[str, int], new_text: str)` | Edit a message (recall + resend) | Message management |
| `.Batch(target_ids: List[str], text: str)` | Batch-send messages | Bulk send |
| `.File(file: Union[str, bytes], filename: str = "file.dat")` | Send a file | File transfer |
| `.Like(user_id: Union[str, int], times: int = 1)` | Send a friend like | Interactive feature |
| `.Kick(user_id: Union[str, int], reject_add_request: bool = False)` | Remove a group member | Group management |
| `.Ban(user_id: Union[str, int], duration: int = 1800)` | Mute in group | Group management |
| `.WholeBan(enable: bool = True)` | Whole-group mute | Group management |
| `.SetAdmin(user_id: Union[str, int], enable: bool = True)` | Set admin | Group management |
| `.SetCard(user_id: Union[str, int], card: str = "")` | Set group card | Group management |
| `.SetGroupName(name: str)` | Set group name | Group management |
| `.Leave(is_dismiss: bool = False)` | Leave / dismiss group | Group management |
| `.SetTitle(user_id: Union[str, int], title: str = "")` | Set group title | Group management |
| `.SetPortrait(file: Union[str, bytes])` | Set group avatar | Group management |
| `.GetMsg(message_id: Union[str, int])` | Get message content | API |
| `.GetForwardMsg(id: Union[str, int])` | Get a merge-forward message | API |
| `.GetLoginInfo()` | Get login account info | API |
| `.GetFriendList()` | Get friend list | API |
| `.GetGroupInfo()` | Get group info (requires To) | API |
| `.GetGroupList()` | Get group list | API |
| `.GetGroupMemberInfo(user_id: Union[str, int])` | Get group member info (requires To) | API |
| `.GetGroupMemberList()` | Get group member list (requires To) | API |

---

## Configuration

### Multi-account configuration

The OneBot11 adapter supports multi-account configuration; each bot is configured independently:

```toml
# Main account (Server mode, passively accepts connections)
[OneBotAdapter.bots.main]
bot_id = "123456789"           # Bot QQ number (required)
mode = "server"                # server or client
server_path = "/onebot"        # WebSocket path
token = "your_token_here"      # Authentication Token
enabled = true

# Backup account (Client mode, actively connects)
[OneBotAdapter.bots.backup]
bot_id = "987654321"
mode = "client"
url = "ws://127.0.0.1:3002"   # WS address to actively connect to
token = "backup_token_here"
enabled = true

# Test account (disabled)
[OneBotAdapter.bots.test]
bot_id = "111111111"
mode = "client"
url = "ws://127.0.0.1:3003"
enabled = false
```

### Configuration fields

Each account independently configures the following options:

| Field | Type | Required | Description |
|--------|------|------|------|
| `bot_id` | string | Yes | Bot QQ number |
| `mode` | string | No | Run mode: "server" (passive) or "client" (active), default "server" |
| `token` | string | No | Authentication Token (Server mode verifies clients / Client mode sends the auth header) |
| `server_path` | string | No | WebSocket path in Server mode, default "/" |
| `url` | string | No | WebSocket address to connect to in Client mode, default "ws://127.0.0.1:3001" |
| `enabled` | bool | No | Whether to enable this account, default true |

---

## API call forms

### Multi-account message sending

```python
from ErisPulse.Core import adapter
onebot = adapter.get("onebot11")

# Specify the bot by account name
await onebot.Send.Using("main").To("group", 123456).Text("Message from the main account")

# Specify the bot by bot_id
await onebot.Send.Using("987654321").To("group", 123456).Text("Message from the backup bot")

# Without specification, the first enabled account is used
await onebot.Send.To("group", 123456).Text("Message from the default account")
```

---

## Event handling

Listening via the standard Event module decorators is recommended:

```python
from ErisPulse.Core.Event import message, notice, request

@message.on_message()
async def handle_message(event):
    if event.get_platform() == "onebot11":
        await event.reply(f"Message received: {event.get_text()}")

@notice.on_notice()
async def handle_notice(event):
    if event.get_platform() == "onebot11":
        if event.get("detail_type") == "group_member_increase":
            await event.reply(f"Welcome new member!")

@request.on_friend_request()
async def handle_friend_request(event):
    await event.reply("Friend request received")
```

Supported event types: `message`, `notice`, `request`, `meta_event`.

---

## Run modes

### Multi-account run modes

The OneBot11 adapter supports running multiple accounts simultaneously; each account can be independently configured as Server or Client mode:

```python
from ErisPulse.Core import adapter
onebot = adapter.get("onebot11")

# View all accounts
for name, account in onebot.accounts.items():
    print(f"{name}: bot_id={account.bot_id}, mode={account.mode}, enabled={account.enabled}")
```

### Server mode (listen for connections as a server)

- Starts a WebSocket server waiting for OneBot clients to connect.
- Suitable for deploying multiple bot clients connecting to the same server.
- Each Server account registers an independent WebSocket route path.

### Client mode (actively connect to OneBot)

- Actively connects to any OneBot V11 protocol server.
- Better suited to a single bot instance connecting directly.
- Supports automatic reconnection.

---

## Notes

1. In production, enable Token authentication for security
2. Binary content (images, voice, etc.) accepts `str` (URL/path) and `bytes`
3. Server mode needs no public IP; Client mode requires the OneBot server to be reachable
4. Each Server-mode account registers an independent WebSocket route path

---

## Reference links

- [ErisPulse main repository](https://github.com/ErisPulse/ErisPulse/)
- [OneBot V11 protocol documentation](https://github.com/botuniverse/onebot-11)
- [Module development guide](https://github.com/ErisPulse/ErisPulse/tree/main/docs/DEVELOPMENT.md)
