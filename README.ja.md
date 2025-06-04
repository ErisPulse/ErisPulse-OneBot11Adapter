[English](README.md) | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-TW.md) | [日本語](README.ja.md) | [Русский](README.ru.md)

<div align="center">

<img src="https://raw.githubusercontent.com/ErisPulse/ErisPulse/main/.github/assets/ErisPulseLogo.png" width="180" alt="ErisPulse-OneBot11Adapter" />

# ErisPulse-OneBot11Adapter

**ErisPulse OneBot 11 アダプター — 任意の V11 プロトコル実装に対応**

<p>
  <a href="https://github.com/ErisPulse/ErisPulse/blob/main/LICENSE"><img src="https://img.shields.io/badge/License-MIT-blue?style=for-the-badge" alt="License"></a>
  <img src="https://raw.githubusercontent.com/ErisPulse/.github/main/assets/badges/adapter.svg" alt="ErisPulse">
</p>

</div>

---

## 概要
OneBotAdapter は [ErisPulse](https://github.com/ErisPulse/ErisPulse/) アーキテクチャ上に開発された **OneBot V11 プロトコルアダプターモジュール**です。統一されたイベント処理機構と接続管理機能を提供し、Server と Connect の 2 つの動作モードに対応します。

---

### メッセージ送信例（DSL チェーンスタイル）

#### テキストメッセージ
```python
await onebot.Send.To("group", 123456).Text("Hello World!")
```

#### 画像メッセージ
```python
await onebot.Send.To("user", 123456).Image("http://example.com/image.jpg")
```

#### 音声メッセージ
```python
await onebot.Send.To("user", 123456).Voice("http://example.com/audio.mp3")
```

#### 動画メッセージ
```python
await onebot.Send.To("group", 123456).Video("http://example.com/video.mp4")
```

#### 表情メッセージ
```python
await onebot.Send.To("user", 123456).Face(1)  # ID 1 の表情を送信
```

#### @メッセージ
```python
await onebot.Send.To("group", 123456).At(789012, "ユーザー名")
```

#### じゃんけんメッセージ
```python
await onebot.Send.To("user", 123456).Rps()
```

#### サイコロメッセージ
```python
await onebot.Send.To("user", 123456).Dice()
```

#### 位置メッセージ
```python
await onebot.Send.To("group", 123456).Location(39.9042, 116.4074, "北京市", "中華人民共和国の首都")
```

#### 音楽シェア
```python
await onebot.Send.To("user", 123456).Music(
    type="custom",
    url="https://music.163.com/#/song?id=123456",
    audio="https://music.163.com/song/media/outer/url?id=123456.mp3",
    title="テスト音楽",
    content="ErisPulse テスト",
    image="https://http.cat/200"
)
```

#### XML メッセージ
```python
xml_data = '''<?xml version='1.0' encoding='UTF-8' standalone='yes' ?>
<msg serviceID="1" templateID="1" action="web" brief="テスト XML" 
     sourceName="ErisPulse" url="https://github.com">
    <item layout="2">
        <picture cover="https://http.cat/200"/>
        <title>XML メッセージテスト</title>
        <summary>これは XML 形式のメッセージです</summary>
    </item>
</msg>'''
await onebot.Send.To("user", 123456).Xml(xml_data)
```

#### JSON メッセージ
```python
json_data = '{"app":"com.tencent.miniapp","desc":"ErisPulse テスト","view":"notification","ver":"0.0.1","prompt":"[ErisPulse JSON メッセージ]","appID":"","sourceName":"ErisPulse","actionData":"{\"type\":\"jump\",\"url\":\"https://github.com\"}","content":"[\\"ErisPulse テスト JSON メッセージ\\"]","sourceUrl":"","meta":{"notification":{"appInfo.icon":10001,"appInfo.name":"ErisPulse","data":[{"title":"JSON メッセージテスト","value":"これは JSON 形式のメッセージです"}],"title":"ErisPulse 通知","button":[{"name":"詳細を見る"}],"emphasis_keyword":""}},"text":"","extra":""}'
await onebot.Send.To("user", 123456).Json(json_data)
```

#### つつき（Poke）
```python
await onebot.Send.To("user", 123456).Poke("poke", 789012)
```

#### ネイティブ CQ メッセージ送信
```python
await onebot.Send.To("user", 123456).Raw([
    {"type": "text", "data": {"text": "こんにちは"}},
    {"type": "image", "data": {"file": "http://example.com/image.png"}}
])
```

#### メッセージ撤回
```python
await onebot.Send.To("group", 123456).Recall(123456789)
```

#### メッセージ編集
```python
await onebot.Send.To("user", 123456).Edit(123456789, "編集後の内容")
```

#### 一括送信
```python
await onebot.Send.To("user", [123456, 789012, 345678]).Batch(["123456", "789012", "345678"], "一括メッセージ")
```

#### グループ管理：キック
```python
await onebot.Send.To("group", 123456).Kick(789012)
```

#### グループ管理：ミュート
```python
await onebot.Send.To("group", 123456).Ban(789012, duration=1800)  # 30 分間ミュート
await onebot.Send.To("group", 123456).Ban(789012, duration=0)     # ミュート解除
```

#### グループ管理：全体ミュート
```python
await onebot.Send.To("group", 123456).WholeBan(enable=True)
```

#### グループ管理：管理者設定
```python
await onebot.Send.To("group", 123456).SetAdmin(789012, enable=True)
```

#### グループ管理：グループ名刺設定
```python
await onebot.Send.To("group", 123456).SetCard(789012, "新しい名刺")
```

#### グループ管理：グループ名設定
```python
await onebot.Send.To("group", 123456).SetGroupName("新しいグループ名")
```

#### グループ管理：退群
```python
await onebot.Send.To("group", 123456).Leave()
```

#### グループ管理：称号設定
```python
await onebot.Send.To("group", 123456).SetTitle(789012, "専用称号")
```

#### グループ管理：グループアバター設定
```python
await onebot.Send.To("group", 123456).SetPortrait("http://example.com/avatar.jpg")
```

#### メッセージ取得
```python
await onebot.Send.GetMsg(123456789)
```

#### ログイン情報取得
```python
await onebot.Send.GetLoginInfo()
```

#### 友達リスト取得
```python
await onebot.Send.GetFriendList()
```

#### グループ情報取得
```python
await onebot.Send.To("group", 123456).GetGroupInfo()
```

#### グループリスト取得
```python
await onebot.Send.GetGroupList()
```

#### グループメンバー情報取得
```python
await onebot.Send.To("group", 123456).GetGroupMemberInfo(789012)
```

#### グループメンバーリスト取得
```python
await onebot.Send.To("group", 123456).GetGroupMemberList()
```

#### ファイル送信
```python
await onebot.Send.To("user", 123456).File("http://example.com/file.pdf")
```

#### いいね
```python
await onebot.Send.To("user", 123456).Like(789012, times=10)
```

---

## リクエスト処理

友達リクエストとグループリクエスト（入群申請/招待）は標準 `request` イベントに変換されます：`detail_type` は `friend` / `group`、グループリクエストは `sub_type`（`add` 入群申請 / `invite` グループ招待）を持ち、`request_id` は OB11 の `flag` です。Request DSL で承認または拒否：

```python
from ErisPulse.Core.Event import request

@request.on_request()
async def handle_request(event):
    if event.get_platform() == "onebot11":
        await onebot.Request(event.get("request_id")).accept()  # または .reject()
```

リクエストイベント受信時、アダプターは `request_id → {リクエストタイプ, サブタイプ, グループ番号, アカウント}` コンテキストを保持（TTL 1 時間、上限 512 件、操作成功後に削除）し、受理時にこれに基づきエンドポイントを自動ルーティング：グループリクエストは `set_group_add_request`、友達リクエストは `set_friend_add_request`。マルチアカウントで `Using()` 明示指定がない場合はイベント到着アカウントで受理；コンテキスト期限切れ/喪失時は友達エンドポイントにフォールバックし WARNING を出力、明示引数で上書きも可能：

```python
await onebot.Request(flag).accept(request_type="group", sub_type="invite", group_id=123456)
```

---

## 対応メッセージタイプとメソッド

| メソッド名 | パラメータ説明 | 用途 |
|----------|----------|------|
| `.Text(text: str)` | プレーンテキストメッセージ送信 | 基本メッセージタイプ |
| `.Image(file: str/bytes)` | 画像メッセージ送信（URL または Base64 または bytes） | CQ 形式対応 |
| `.Voice(file: str/bytes)` | 音声メッセージ送信 | CQ 形式対応 |
| `.Video(file: str/bytes)` | 動画メッセージ送信 | CQ 形式対応 |
| `.Face(id: Union[str, int])` | 表情送信 | CQ コード表情 |
| `.At(user_id: Union[str, int], name: str = None)` | @メッセージ送信 | グループ @機能 |
| `.Rps()` | じゃんけんマジック表情送信 | インタラクティブ表情 |
| `.Dice()` | サイコロマジック表情送信 | インタラクティブ表情 |
| `.Shake()` | ウィンドウ振動（つつき）送信 | インタラクティブ機能 |
| `.Location(lat: float, lon: float, title: str = "", content: str = "")` | 位置送信 | 位置シェア |
| `.Music(type: str, ...)` | 音楽シェア送信 | 音楽シェア |
| `.Reply(message_id: Union[str, int])` | 返信メッセージ送信 | メッセージ返信 |
| `.Xml(data: str)` | XML メッセージ送信 | リッチメディアメッセージ |
| `.Json(data: str)` | JSON メッセージ送信 | リッチメディアメッセージ |
| `.Poke(type: str, id: Union[str, int] = None, name: str = None)` | つつき送信 | インタラクティブ機能 |
| `.Raw(message_list: List[Dict])` | 生 OneBot メッセージ構造送信 | カスタムメッセージ内容 |
| `.Recall(message_id: Union[str, int])` | 指定メッセージ撤回 | メッセージ管理 |
| `.Edit(message_id: Union[str, int], new_text: str)` | メッセージ編集（撤回+再送信） | メッセージ管理 |
| `.Batch(target_ids: List[str], text: str)` | メッセージ一括送信 | 一斉送信機能 |
| `.File(file: Union[str, bytes], filename: str = "file.dat")` | ファイル送信 | ファイル転送 |
| `.Like(user_id: Union[str, int], times: int = 1)` | 友達いいね送信 | インタラクティブ機能 |
| `.Kick(user_id: Union[str, int], reject_add_request: bool = False)` | グループメンバー削除 | グループ管理 |
| `.Ban(user_id: Union[str, int], duration: int = 1800)` | グループミュート | グループ管理 |
| `.WholeBan(enable: bool = True)` | 全体ミュート | グループ管理 |
| `.SetAdmin(user_id: Union[str, int], enable: bool = True)` | 管理者設定 | グループ管理 |
| `.SetCard(user_id: Union[str, int], card: str = "")` | グループ名刺設定 | グループ管理 |
| `.SetGroupName(name: str)` | グループ名設定 | グループ管理 |
| `.Leave(is_dismiss: bool = False)` | 退群/グループ解散 | グループ管理 |
| `.SetTitle(user_id: Union[str, int], title: str = "")` | グループ称号設定 | グループ管理 |
| `.SetPortrait(file: Union[str, bytes])` | グループアバター設定 | グループ管理 |
| `.GetMsg(message_id: Union[str, int])` | メッセージ内容取得 | API |
| `.GetForwardMsg(id: Union[str, int])` | まとめ転送メッセージ取得 | API |
| `.GetLoginInfo()` | ログインアカウント情報取得 | API |
| `.GetFriendList()` | 友達リスト取得 | API |
| `.GetGroupInfo()` | グループ情報取得（To 必要） | API |
| `.GetGroupList()` | グループリスト取得 | API |
| `.GetGroupMemberInfo(user_id: Union[str, int])` | グループメンバー情報取得（To 必要） | API |
| `.GetGroupMemberList()` | グループメンバーリスト取得（To 必要） | API |

---

## 設定説明

### マルチアカウント設定

OneBot11 アダプターはマルチアカウント設定に対応し、各 Bot は独立して設定：

```toml
# メインアカウント（Server モード、受動的に接続受付）
[OneBotAdapter.bots.main]
bot_id = "123456789"           # ボット QQ 番号（必須）
mode = "server"                # server または client
server_path = "/onebot"        # WebSocket パス
token = "your_token_here"      # 認証 Token
enabled = true

# 予備アカウント（Client モード、能動的に接続）
[OneBotAdapter.bots.backup]
bot_id = "987654321"
mode = "client"
url = "ws://127.0.0.1:3002"   # 能動的に接続する WS アドレス
token = "backup_token_here"
enabled = true

# テストアカウント（無効状態）
[OneBotAdapter.bots.test]
bot_id = "111111111"
mode = "client"
url = "ws://127.0.0.1:3003"
enabled = false
```

### 設定項目説明

各アカウントは以下のオプションを独立して設定：

| 設定項目 | 型 | 必須 | 説明 |
|--------|------|------|------|
| `bot_id` | string | はい | ボット QQ 番号 |
| `mode` | string | いいえ | 動作モード："server"（受動）または "client"（能動）、デフォルト "server" |
| `token` | string | いいえ | 認証 Token（Server モードはクライアント検証 / Client モードは認証ヘッダー送信） |
| `server_path` | string | いいえ | Server モードの WebSocket パス、デフォルト "/" |
| `url` | string | いいえ | Client モードで接続する WebSocket アドレス、デフォルト "ws://127.0.0.1:3001" |
| `enabled` | bool | いいえ | このアカウントを有効にするか、デフォルト true |

---

## API 呼び出し方式

### マルチアカウントメッセージ送信

```python
from ErisPulse.Core import adapter
onebot = adapter.get("onebot11")

# アカウント名で Bot 指定
await onebot.Send.Using("main").To("group", 123456).Text("メインアカウントからのメッセージ")

# bot_id で Bot 指定
await onebot.Send.Using("987654321").To("group", 123456).Text("予備 Bot からのメッセージ")

# 未指定時は最初の有効アカウントを使用
await onebot.Send.To("group", 123456).Text("デフォルトアカウントからのメッセージ")
```

---

## イベント処理

標準 Event モジュールデコレーターでのイベントリスニングを推奨：

```python
from ErisPulse.Core.Event import message, notice, request

@message.on_message()
async def handle_message(event):
    if event.get_platform() == "onebot11":
        await event.reply(f"メッセージ受信: {event.get_text()}")

@notice.on_notice()
async def handle_notice(event):
    if event.get_platform() == "onebot11":
        if event.get("detail_type") == "group_member_increase":
            await event.reply(f"新メンバーようこそ！")

@request.on_friend_request()
async def handle_friend_request(event):
    await event.reply("友達リクエストを受信しました")
```

対応イベントタイプ：`message`、`notice`、`request`、`meta_event`。

---

## 動作モード説明

### マルチアカウント動作モード

OneBot11 アダプターは複数アカウントの同時実行に対応し、各アカウントは Server または Client モードに独立設定可能：

```python
from ErisPulse.Core import adapter
onebot = adapter.get("onebot11")

# 全アカウント表示
for name, account in onebot.accounts.items():
    print(f"{name}: bot_id={account.bot_id}, mode={account.mode}, enabled={account.enabled}")
```

### Server モード（サーバーとして接続をリッスン）

- WebSocket サーバーを起動し OneBot クライアントの接続を待つ。
- 複数の bot クライアントが同一サーバーに接続するデプロイに適する。
- 各 Server アカウントは独立した WebSocket ルートパスを登録。

### Client モード（OneBot へ能動的に接続）

- 任意の OneBot V11 プロトコルサーバーへ能動的に接続。
- 単一 bot インスタンスの直接接続により適する。
- 自動再接続機構に対応。

---

## 注意事項

1. 本番環境ではセキュリティ確保のため Token 認証の有効化を推奨
2. バイナリ内容（画像・音声など）は `str`（URL/パス）と `bytes` の入力に対応
3. Server モードはグローバル IP 不要；Client モードは OneBot サーバーが接続可能である必要
4. 各 Server モードアカウントは独立した WebSocket ルートパスを登録

---

## 参考リンク

- [ErisPulse メインリポジトリ](https://github.com/ErisPulse/ErisPulse/)
- [OneBot V11 プロトコルドキュメント](https://github.com/botuniverse/onebot-11)
- [モジュール開発ガイド](https://github.com/ErisPulse/ErisPulse/tree/main/docs/DEVELOPMENT.md)
