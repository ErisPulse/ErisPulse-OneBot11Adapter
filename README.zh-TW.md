[English](README.md) | [簡體中文](README.zh-CN.md) | [繁體中文](README.zh-TW.md) | [日本語](README.ja.md) | [Русский](README.ru.md)

<div align="center">

<img src="https://raw.githubusercontent.com/ErisPulse/ErisPulse/main/.github/assets/ErisPulseLogo.png" width="180" alt="ErisPulse-OneBot11Adapter" />

# ErisPulse-OneBot11Adapter

**ErisPulse OneBot 11 適配器 — 相容任意 V11 協議實現**

<p>
  <a href="https://github.com/ErisPulse/ErisPulse/blob/main/LICENSE"><img src="https://img.shields.io/badge/License-MIT-blue?style=for-the-badge" alt="License"></a>
  <img src="https://raw.githubusercontent.com/ErisPulse/.github/main/assets/badges/adapter.svg" alt="ErisPulse">
</p>

</div>

---

## 簡介
OneBotAdapter 是基於 [ErisPulse](https://github.com/ErisPulse/ErisPulse/) 架構開發的 **OneBot V11 協議適配器模塊**。它提供統一的事件處理機制、連線管理功能，並支持 Server 和 Connect 兩種運行模式。

---

### 訊息發送示例（DSL 鏈式風格）

#### 文字訊息
```python
await onebot.Send.To("group", 123456).Text("Hello World!")
```

#### 圖片訊息
```python
await onebot.Send.To("user", 123456).Image("http://example.com/image.jpg")
```

#### 語音訊息
```python
await onebot.Send.To("user", 123456).Voice("http://example.com/audio.mp3")
```

#### 視頻訊息
```python
await onebot.Send.To("group", 123456).Video("http://example.com/video.mp4")
```

#### 表情訊息
```python
await onebot.Send.To("user", 123456).Face(1)  # 發送ID為1的表情
```

#### @訊息
```python
await onebot.Send.To("group", 123456).At(789012, "用戶名")
```

#### 猜拳訊息
```python
await onebot.Send.To("user", 123456).Rps()
```

#### 擲骰子訊息
```python
await onebot.Send.To("user", 123456).Dice()
```

#### 位置訊息
```python
await onebot.Send.To("group", 123456).Location(39.9042, 116.4074, "北京市", "中華人民共和國首都")
```

#### 音樂分享
```python
await onebot.Send.To("user", 123456).Music(
    type="custom",
    url="https://music.163.com/#/song?id=123456",
    audio="https://music.163.com/song/media/outer/url?id=123456.mp3",
    title="測試音樂",
    content="ErisPulse測試",
    image="https://http.cat/200"
)
```

#### XML訊息
```python
xml_data = '''<?xml version='1.0' encoding='UTF-8' standalone='yes' ?>
<msg serviceID="1" templateID="1" action="web" brief="測試XML" 
     sourceName="ErisPulse" url="https://github.com">
    <item layout="2">
        <picture cover="https://http.cat/200"/>
        <title>XML訊息測試</title>
        <summary>這是一條XML格式的訊息</summary>
    </item>
</msg>'''
await onebot.Send.To("user", 123456).Xml(xml_data)
```

#### JSON訊息
```python
json_data = '{"app":"com.tencent.miniapp","desc":"ErisPulse測試","view":"notification","ver":"0.0.1","prompt":"[ErisPulse JSON訊息]","appID":"","sourceName":"ErisPulse","actionData":"{\"type\":\"jump\",\"url\":\"https://github.com\"}","content":"[\\"ErisPulse測試JSON訊息\\"]","sourceUrl":"","meta":{"notification":{"appInfo.icon":10001,"appInfo.name":"ErisPulse","data":[{"title":"JSON訊息測試","value":"這是一條JSON格式的訊息"}],"title":"ErisPulse通知","button":[{"name":"查看詳情"}],"emphasis_keyword":""}},"text":"","extra":""}'
await onebot.Send.To("user", 123456).Json(json_data)
```

#### 戳一戳
```python
await onebot.Send.To("user", 123456).Poke("poke", 789012)
```

#### 發送原生 CQ 訊息
```python
await onebot.Send.To("user", 123456).Raw([
    {"type": "text", "data": {"text": "你好"}},
    {"type": "image", "data": {"file": "http://example.com/image.png"}}
])
```

#### 撤回訊息
```python
await onebot.Send.To("group", 123456).Recall(123456789)
```

#### 編輯訊息
```python
await onebot.Send.To("user", 123456).Edit(123456789, "修改後的內容")
```

#### 批量發送
```python
await onebot.Send.To("user", [123456, 789012, 345678]).Batch(["123456", "789012", "345678"], "批量訊息")
```

#### 群組管理：踢人
```python
await onebot.Send.To("group", 123456).Kick(789012)
```

#### 群組管理：禁言
```python
await onebot.Send.To("group", 123456).Ban(789012, duration=1800)  # 禁言30分鐘
await onebot.Send.To("group", 123456).Ban(789012, duration=0)     # 解除禁言
```

#### 群組管理：全體禁言
```python
await onebot.Send.To("group", 123456).WholeBan(enable=True)
```

#### 群組管理：設置管理員
```python
await onebot.Send.To("group", 123456).SetAdmin(789012, enable=True)
```

#### 群組管理：設置群名片
```python
await onebot.Send.To("group", 123456).SetCard(789012, "新名片")
```

#### 群組管理：設置群名稱
```python
await onebot.Send.To("group", 123456).SetGroupName("新群名")
```

#### 群組管理：退群
```python
await onebot.Send.To("group", 123456).Leave()
```

#### 群組管理：設置頭銜
```python
await onebot.Send.To("group", 123456).SetTitle(789012, "專屬頭銜")
```

#### 群組管理：設置群頭像
```python
await onebot.Send.To("group", 123456).SetPortrait("http://example.com/avatar.jpg")
```

#### 獲取訊息
```python
await onebot.Send.GetMsg(123456789)
```

#### 獲取登錄訊息
```python
await onebot.Send.GetLoginInfo()
```

#### 獲取好友列表
```python
await onebot.Send.GetFriendList()
```

#### 獲取群訊息
```python
await onebot.Send.To("group", 123456).GetGroupInfo()
```

#### 獲取群列表
```python
await onebot.Send.GetGroupList()
```

#### 獲取群成員訊息
```python
await onebot.Send.To("group", 123456).GetGroupMemberInfo(789012)
```

#### 獲取群成員列表
```python
await onebot.Send.To("group", 123456).GetGroupMemberList()
```

#### 發送文件
```python
await onebot.Send.To("user", 123456).File("http://example.com/file.pdf")
```

#### 點讚
```python
await onebot.Send.To("user", 123456).Like(789012, times=10)
```

---

## 請求處理

好友請求與群請求（加群申請/邀請）會轉換為標準 `request` 事件：`detail_type` 為 `friend` / `group`，群請求帶 `sub_type`（`add` 加群申請 / `invite` 群邀請），`request_id` 即 OB11 的 `flag`。用 Request DSL 同意或拒絕：

```python
from ErisPulse.Core.Event import request

@request.on_request()
async def handle_request(event):
    if event.get_platform() == "onebot11":
        await onebot.Request(event.get("request_id")).accept()  # 或 .reject()
```

適配器在收到請求事件時留存 `request_id → {請求類型, 子類型, 群號, 帳戶}` 上下文（TTL 1 小時，容量上限 512 條，操作成功後清理），受理時據此自動路由端點：群請求走 `set_group_add_request`，好友請求走 `set_friend_add_request`。多帳戶下未顯式 `Using()` 時按事件到達帳戶受理；上下文過期丟失時回退好友端點並輸出 WARNING，也可顯式傳參覆蓋：

```python
await onebot.Request(flag).accept(request_type="group", sub_type="invite", group_id=123456)
```

---

## 支持的訊息類型及對應方法

| 方法名   | 參數說明 | 用途 |
|----------|----------|------|
| `.Text(text: str)` | 發送純文字訊息 | 基礎訊息類型 |
| `.Image(file: str/bytes)` | 發送圖片訊息（URL 或 Base64 或 bytes） | 支持 CQ 格式 |
| `.Voice(file: str/bytes)` | 發送語音訊息 | 支持 CQ 格式 |
| `.Video(file: str/bytes)` | 發送視頻訊息 | 支持 CQ 格式 |
| `.Face(id: Union[str, int])` | 發送表情 | CQ碼錶情 |
| `.At(user_id: Union[str, int], name: str = None)` | 發送@訊息 | 群聊@功能 |
| `.Rps()` | 發送猜拳魔法表情 | 互動表情 |
| `.Dice()` | 發送擲骰子魔法表情 | 互動表情 |
| `.Shake()` | 發送窗口抖動（戳一戳） | 互動功能 |
| `.Location(lat: float, lon: float, title: str = "", content: str = "")` | 發送位置 | 位置分享 |
| `.Music(type: str, ...)` | 發送音樂分享 | 音樂分享 |
| `.Reply(message_id: Union[str, int])` | 發送回覆訊息 | 訊息回覆 |
| `.Xml(data: str)` | 發送XML訊息 | 富媒體訊息 |
| `.Json(data: str)` | 發送JSON訊息 | 富媒體訊息 |
| `.Poke(type: str, id: Union[str, int] = None, name: str = None)` | 發送戳一戳 | 互動功能 |
| `.Raw(message_list: List[Dict])` | 發送原始 OneBot 訊息結構 | 自定義訊息內容 |
| `.Recall(message_id: Union[str, int])` | 撤回指定訊息 | 訊息管理 |
| `.Edit(message_id: Union[str, int], new_text: str)` | 編輯訊息（撤回+重發） | 訊息管理 |
| `.Batch(target_ids: List[str], text: str)` | 批量發送訊息 | 群發功能 |
| `.File(file: Union[str, bytes], filename: str = "file.dat")` | 發送文件 | 文件傳輸 |
| `.Like(user_id: Union[str, int], times: int = 1)` | 發送好友贊 | 互動功能 |
| `.Kick(user_id: Union[str, int], reject_add_request: bool = False)` | 移除群成員 | 群組管理 |
| `.Ban(user_id: Union[str, int], duration: int = 1800)` | 群組禁言 | 群組管理 |
| `.WholeBan(enable: bool = True)` | 全體禁言 | 群組管理 |
| `.SetAdmin(user_id: Union[str, int], enable: bool = True)` | 設置管理員 | 群組管理 |
| `.SetCard(user_id: Union[str, int], card: str = "")` | 設置群名片 | 群組管理 |
| `.SetGroupName(name: str)` | 設置群名稱 | 群組管理 |
| `.Leave(is_dismiss: bool = False)` | 退群/解散群 | 群組管理 |
| `.SetTitle(user_id: Union[str, int], title: str = "")` | 設置群頭銜 | 群組管理 |
| `.SetPortrait(file: Union[str, bytes])` | 設置群頭像 | 群組管理 |
| `.GetMsg(message_id: Union[str, int])` | 獲取訊息內容 | API |
| `.GetForwardMsg(id: Union[str, int])` | 獲取合併轉發訊息 | API |
| `.GetLoginInfo()` | 獲取登錄號訊息 | API |
| `.GetFriendList()` | 獲取好友列表 | API |
| `.GetGroupInfo()` | 獲取群訊息（需To） | API |
| `.GetGroupList()` | 獲取群列表 | API |
| `.GetGroupMemberInfo(user_id: Union[str, int])` | 獲取群成員訊息（需To） | API |
| `.GetGroupMemberList()` | 獲取群成員列表（需To） | API |

---

## 配置說明

### 多帳戶配置

OneBot11適配器支持多帳戶配置，每個 Bot 獨立配置：

```toml
# 主帳戶（Server 模式，被動接收連線）
[OneBotAdapter.bots.main]
bot_id = "123456789"           # 機器人QQ號（必填）
mode = "server"                # server 或 client
server_path = "/onebot"        # WebSocket 路徑
token = "your_token_here"      # 認證Token
enabled = true

# 備用帳戶（Client 模式，主動連線）
[OneBotAdapter.bots.backup]
bot_id = "987654321"
mode = "client"
url = "ws://127.0.0.1:3002"   # 主動連線的WS地址
token = "backup_token_here"
enabled = true

# 測試帳戶（禁用狀態）
[OneBotAdapter.bots.test]
bot_id = "111111111"
mode = "client"
url = "ws://127.0.0.1:3003"
enabled = false
```

### 配置項說明

每個帳戶獨立配置以下選項：

| 配置項 | 類型 | 必填 | 說明 |
|--------|------|------|------|
| `bot_id` | string | 是 | 機器人QQ號 |
| `mode` | string | 否 | 運行模式："server"(被動) 或 "client"(主動)，預設 "server" |
| `token` | string | 否 | 認證Token（Server模式驗證客戶端 / Client模式發送認證頭） |
| `server_path` | string | 否 | Server模式下WebSocket路徑，預設 "/" |
| `url` | string | 否 | Client模式下要連線的WebSocket地址，預設 "ws://127.0.0.1:3001" |
| `enabled` | bool | 否 | 是否啟用該帳戶，預設 true |

---

## API 調用方式

### 多帳戶訊息發送

```python
from ErisPulse.Core import adapter
onebot = adapter.get("onebot11")

# 使用帳戶名指定 Bot
await onebot.Send.Using("main").To("group", 123456).Text("來自主帳戶的訊息")

# 使用 bot_id 指定 Bot
await onebot.Send.Using("987654321").To("group", 123456).Text("來自備用Bot的訊息")

# 不指定時使用第一個啟用的帳戶
await onebot.Send.To("group", 123456).Text("來自預設帳戶的訊息")
```

---

## 事件處理

推薦使用標準 Event 模塊裝飾器監聽事件：

```python
from ErisPulse.Core.Event import message, notice, request

@message.on_message()
async def handle_message(event):
    if event.get_platform() == "onebot11":
        await event.reply(f"收到訊息: {event.get_text()}")

@notice.on_notice()
async def handle_notice(event):
    if event.get_platform() == "onebot11":
        if event.get("detail_type") == "group_member_increase":
            await event.reply(f"歡迎新成員!")

@request.on_friend_request()
async def handle_friend_request(event):
    await event.reply("好友請求已收到")
```

支持的事件類型：`message`、`notice`、`request`、`meta_event`。

---

## 運行模式說明

### 多帳戶運行模式

OneBot11適配器支持同時運行多個帳戶，每個帳戶可以獨立配置為 Server 或 Client 模式：

```python
from ErisPulse.Core import adapter
onebot = adapter.get("onebot11")

# 查看所有帳戶
for name, account in onebot.accounts.items():
    print(f"{name}: bot_id={account.bot_id}, mode={account.mode}, enabled={account.enabled}")
```

### Server 模式（作為服務端監聽連線）

- 啟動一個 WebSocket 伺服器等待 OneBot 客戶端連線。
- 適用於部署多個 bot 客戶端連線至同一服務端的場景。
- 每個Server帳戶會註冊獨立的WebSocket路由路徑。

### Client 模式（主動連線 OneBot）

- 主動連線到任意 OneBot V11 協議服務端。
- 更適合單個 bot 實例直接連線的情況。
- 支持自動重連機制。

---

## 注意事項

1. 生產環境建議啟用 Token 認證以保證安全性
2. 二進位內容（圖片、語音等）支持 `str`(URL/路徑) 和 `bytes` 傳入
3. Server 模式下無需公網IP，Client 模式需 OneBot 服務端可被連線
4. 每個 Server 模式帳戶會註冊獨立的 WebSocket 路由路徑

---

## 參考連結

- [ErisPulse 主庫](https://github.com/ErisPulse/ErisPulse/)
- [OneBot V11 協議文件](https://github.com/botuniverse/onebot-11)
- [模塊開發指南](https://github.com/ErisPulse/ErisPulse/tree/main/docs/DEVELOPMENT.md)
