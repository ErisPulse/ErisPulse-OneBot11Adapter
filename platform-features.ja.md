[English](platform-features.en.md) | [简体中文](platform-features.md) | [繁體中文](platform-features.zh-TW.md) | [日本語](platform-features.ja.md) | [Русский](platform-features.ru.md)

# OneBot11 プラットフォーム特性ドキュメント

OneBot11Adapter は OneBot V11 プロトコル上に構築されたアダプターです。

---

## ドキュメント情報

- 対応モジュールバージョン: 4.6.10
- メンテナー: ErisPulse
- 最終更新: 2026-12-15

## 基本情報

- プラットフォーム概要：OneBot はチャットボットアプリケーションインターフェース標準
- アダプター名：OneBotAdapter
- 対応プロトコル/API バージョン：OneBot V11
- マルチアカウント対応：デフォルトでマルチアカウントアーキテクチャ；複数の OneBot アカウントを同時設定・実行可能
- 設定キー名：`OneBotAdapter`

## v5 パラダイム更新（4.3.0 以降）

本アダプターは v5 パラダイムアラインメントを完了（段階的アップグレード、API 互換）：

- **BaseConverter 継承**：コンバーター共通フィールド（id/time/platform/self/raw）はフレームワークの build_base_event が構築し、OB11 フィールド名（echo/time/self_id）で上書き
- **spawn_background タスク帰属**：Client モード接続タスクは Runtime.spawn_background を使用（owner 帰属、shutdown 時自動回収）
- **フレームワーク軟依存**：アダプターのインストールは ErisPulse ハード依存を宣言せず、pip 解決時のフレームワークバージョン調整を回避；実行時に ErisPulse>=2.7.1 を検出し、低すぎる場合はログで通知
- **起動バージョンログ**：初期化時に OneBotAdapter vX.Y.Z ロード済みと出力

既存能力（4.2.0 以降）：マルチアカウント、Api DSL 標準アクションマッピング（get_self_info→get_login_info など）、Request DSL（友達/グループリクエスト承認：event.approve() / event.reject()）、EventMixin、i18n。

4.3.1 以降リクエストイベント処理は規範に従って実装；詳細は下文の[標準化アラインメント](#standardization-alignment)節を参照。

---
## 標準 Api アクション（Api DSL）

アダプターは OneBot12 標準アクション名を OB11 アクション名へ自動マッピングし、モジュールはクロスプラットフォームで統一呼び出し可能：

| OB12 標準アクション | OB11 アクション | 説明 |
|--------------|-----------|------|
| get_self_info | get_login_info | フィールド標準化 user_id/user_name/user_displayname |
| get_user_info | get_stranger_info | フィールド標準化 |
| delete_message | delete_msg | メッセージ撤回 |
| leave_group | set_group_leave | グループ退出 |
| get_friend_list | get_friend_list | アクション名一致、デフォルト透過 |
| get_group_info | get_group_info | アクション名一致、デフォルト透過 |
| upload_file | upload_group_file / upload_private_file | group_id/user_id パラメータ拡張；file パラメータ形態は実装能力に応じてフォールバック（ローカルパス → base64:// → 一時ファイル） |
| get_file / upload_file_fragmented / get_file_fragmented | 同名またはバックエンド拡張アクション | OB11 バックエンド能力に応じて透過；非対応時はバックエンドの元エラーコードを返す（10002 を代答しない） |

> **ファイルアップロード実装差異**：OB11 各実装は `upload_group_file` / `upload_private_file` の `file` パラメータ対応が異なる——go-cqhttp はローカルパスのみ、NapCat は `base64://` 対応。送信前にアダプターはソースに応じて形態を選択：ローカルパスは直送（失敗時 `base64://` にフォールバック）；bytes/URL はまず `base64://`、バックエンド拒否時は一時ファイルを書いてローカルパスで再試行し、そのアカウントの base64 拒否を記憶（以降は直接一時ファイル、使用後即削除）。両方失敗時は最後のバックエンドレスポンスを透過。

### アクション宣言（get_supported_actions）

`Api.get_supported_actions()` と `call_api("get_supported_actions")` はローカル応答（アカウント接続に依存しない）；data はソート済みアクション名配列で、アダプター側にローカル実装/マッピングがある標準アクションのみ列挙：

`delete_message` / `get_self_info` / `get_supported_actions` / `get_user_info` / `leave_group` / `upload_file`

透過セマンティクス（宣言に列挙しない）：

- OB11 同名アクション（`get_friend_list` / `get_group_info` / `get_group_list` / `get_group_member_info` / `get_group_member_list` / `set_group_name` / `get_status`）はそのままサーバーへ透過；標準 OB11 サーバーは対応を期待でき、data は OB11 プロトコルフィールド（OB12 標準フィールドに正規化しない）
- OB12 固有アクション名（チャンネル 12 個、`get_file`、フラグメント 2 個、`get_latest_events`、`get_version`）は OB11 プロトコルに対応なし；透過後サーバーが元エラーコードを返す（アダプターは 10002 を代答しない）
- `send_message` は Send DSL（`send_msg`）経由で送信し、call_api アクション宣言には含まない
- `upload_file` は追加で `group_id` または `user_id` が必要（OB11 アップロードはターゲット紐付け）

### 基本使用法

```python
from ErisPulse import sdk
onebot = sdk.adapter.get("onebot11")

# ボット情報取得
result = await onebot.Api.get_self_info()
print(result["data"]["user_id"], result["data"]["user_name"])

# メッセージ撤回
await onebot.Api.delete_message(message_id=123456)

# グループファイルアップロード（ローカルパス直送；bytes/URL ソースは実装能力に応じて base64/一時ファイルにフォールバック）
result = await onebot.Api.upload_file(type="path", name="file.zip", path="/path/to/file.zip", group_id=123456)

# アカウント指定（マルチアカウント）
result = await onebot.Api.Using("main").get_self_info()

# 未マッピングの OB11 アクションは call() エスケープハッチで呼び出し（NapCat/Lagrange などの拡張に共通）
result = await onebot.Api.call("send_poke", group_id=123, user_id=456)
```

### OB11 プロトコル拡張（NapCat/go-cqhttp/SnowLuma 共通）

高頻度拡張アクションは型付きメソッド（`OB11ExtensionApi` mixin）としてラップ済み、IDE 補完対応：

```python
await onebot.Api.send_poke(user_id=789, group_id=123456)
await onebot.Api.set_msg_emoji_like(message_id=123, emoji_id="76")
await onebot.Api.mark_msg_as_read(group_id=123456)
result = await onebot.Api.get_group_msg_history(group_id=123456, count=20)
await onebot.Api.set_essence_msg(message_id=123)
result = await onebot.Api.ocr_image(image="https://example.com/img.png")
```

> 拡張アクションは OB11 アクション名を直接使用し、プラットフォーム接頭辞を付けない。少数の未ラップアクションは `Api.call("action_name", ...)` で呼び出す。

### Send クエリメソッド（廃止済み）

以下の Send メソッドは引き続き使用可能だが廃止マーク済み；Api DSL への置き換えを推奨：

| Send メソッド（廃止） | Api DSL 代替 |
|------------------|-------------|
| `Send.GetLoginInfo()` | `Api.get_self_info()` |
| `Send.GetFriendList()` | `Api.get_friend_list()` |
| `Send.GetGroupInfo()` | `Api.get_group_info(group_id)` |
| `Send.GetGroupList()` | `Api.get_group_list()` |
| `Send.GetGroupMemberInfo(uid)` | `Api.get_group_member_info(gid, uid)` |
| `Send.GetGroupMemberList()` | `Api.get_group_member_list(gid)` |
| `Send.GetMsg(mid)` | `Api.call("get_msg", message_id=mid)` |
| `Send.GetForwardMsg(id)` | `Api.call("get_forward_msg", id=id)` |

## 標準化アラインメント

本節はアダプターが ErisPulse 標準化規範に整合する動作を説明します。規範詳細は SDK ドキュメント《リクエスト操作規範》（`docs/zh-CN/standards/request-action-spec.md`）と《API レスポンス規範》（`docs/zh-CN/standards/api-response.md`）を参照。

### リクエストイベント処理（4.3.1 以降）

アダプターはリクエスト操作規範に従いリクエストイベントの受信と応答を実装：

- **コンテキスト保持**：イベント入口が `request_id` を `{request_type, sub_type, group_id, account, ts}` にマッピングしてキャッシュ（TTL 3600 秒、上限 512 件、処理成功後に削除）、後続の `accept()`/`reject()` ルーティングに使用
- **エンドポイントルーティング優先度**：`accept()`/`reject()` の kwargs 明示引数（`request_type`/`sub_type`/`group_id` は予約名）> イベント保持コンテキスト > 友達エンドポイント（`set_friend_add_request`）へのフォールバックと WARNING 出力
- **グループ招待/入群リクエスト**：`request_type == "group"` 時 `set_group_add_request` へ正しくルーティング（入群 `sub_type="add"`、招待 `sub_type="invite"`）
- **廃止説明**：4.3.1 以前はプライベートパラメータ `_request_type` でリクエストタイプを指定していた；これは廃止済みで渡しても無視される

### call_api エラー処理

- アカウント未接続または接続切断時、`call_api` は `ConnectionError` を送出せず標準失敗レスポンス（`status="failed"`、`retcode=33001`）を返す
- API 呼び出しタイムアウトも同様に標準失敗レスポンス（`retcode=33001`）を返す

### アカウントフィールド二重互換

- `call_api` は標準フィールド `account_id` と旧名 `_account_id` の両方を受け付ける（標準名優先）；フレームワーク ApiDSL が自動適応、モジュールコードは `account_id` 推奨
- Send DSL 全メソッドが `send_context` を読む：イベントチェーン内では現在のイベント送信元アカウントを自動使用；`Using()` 明示指定アカウントが優先

### エラーコード規範

| retcode | 意味 | トリガーシナリオ |
|---------|------|----------|
| 0 | 成功 | アクション実行成功 |
| 33001 | ネットワークエラー | アカウント未接続、接続切断、API 呼び出しタイムアウト |
| 10002 | 非対応アクション | アダプター自身は生成しない；アクションは OB11 バックエンドが決定し、未実装時はその元エラーコードとレスポンスを透過 |
| 10003 | パラメータエラー | 必須パラメータ欠落 |

> プラットフォームの生レスポンスデータは `onebot11_raw` フィールドに保持。

---
## 対応メッセージ送信タイプ

すべての送信メソッドはチェーン構文で実装、例：
```python
from ErisPulse.Core import adapter
onebot = adapter.get("onebot11")

# デフォルトアカウントで送信
await onebot.Send.To("group", group_id).Text("Hello World!")

# 特定アカウントで送信
await onebot.Send.Using("main").To("group", group_id).Text("メインアカウントからのメッセージ")

# チェーン修飾：@ユーザー + 返信
await onebot.Send.To("group", group_id).At(123456).Reply(msg_id).Text("返信メッセージ")

# @全員
await onebot.Send.To("group", group_id).AtAll().Text("公告メッセージ")
```

### 基本送信メソッド

- `.Text(text: str)`：プレーンテキストメッセージ送信。
- `.Image(file: Union[str, bytes], filename: str = "image.png")`：画像送信（URL・Base64・bytes 対応）。
- `.Voice(file: Union[str, bytes], filename: str = "voice.amr")`：音声メッセージ送信。
- `.Video(file: Union[str, bytes], filename: str = "video.mp4")`：動画メッセージ送信。
- `.Face(id: Union[str, int])`：QQ 表情送信。
- `.File(file: Union[str, bytes], filename: str = None)`：現在のセッションへファイル送信（`upload_group_file` / `upload_private_file` 経由；ローカルパス直送、bytes/base64:///data:/URL は実装能力に応じて base64/一時ファイルにフォールバック）。
- `.Raw_ob12(message: List[Dict], **kwargs)`：OneBot12 形式メッセージ送信（OB11 へ自動変換）。
- `.Recall(message_id: Union[str, int])`：メッセージ撤回。

### グループ操作メソッド

以下のメソッドは `To("group", group_id)` で対象グループを指定し、グループコンテキストで操作を実行：

- `.Kick(user_id, reject_add_request=False)`：グループメンバーをキック。
- `.Ban(user_id, duration=1800)`：グループメンバーをミュート（秒）、0 で解除。
- `.WholeBan(enable=True)`：全員ミュートの有効/無効。
- `.SetAdmin(user_id, enable=True)`：グループ管理者の設定/解除。
- `.SetCard(user_id, card="")`：グループ名刺設定。
- `.SetGroupName(name)`：グループ名変更。
- `.Leave(is_dismiss=False)`：退群（群主は解散可能）。
- `.SetTitle(user_id, title="")`：グループ称号設定。
- `.SetPortrait(file)`：グループアバター設定。

### クエリメソッド

- `.GetMsg(message_id)`：メッセージ内容取得。
- `.GetForwardMsg(id)`：まとめ転送メッセージ取得。
- `.GetLoginInfo()`：現在のログインアカウント情報取得。
- `.GetFriendList()`：友達リスト取得。
- `.GetGroupInfo()`：グループ情報取得（`To("group", group_id)` 必要）。
- `.GetGroupList()`：グループリスト取得。
- `.GetGroupMemberInfo(user_id)`：グループメンバー情報取得（`To("group", group_id)` 必要）。
- `.GetGroupMemberList()`：グループメンバーリスト取得（`To("group", group_id)` 必要）。

### 友達操作メソッド

- `.Like(user_id, times=1)`：友達いいね送信（最大 10 回）。

### チェーン修飾メソッド（組み合わせ可能）

チェーン修飾メソッドは `self` を返し、チェーン呼び出しに対応し、最終送信メソッドの前に呼ぶ必要がある：

- `.At(user_id: Union[str, int], name: str = None)`：指定ユーザーを @（複数回呼び出し可）。
- `.AtAll()`：@全員。
- `.Reply(message_id: Union[str, int])`：指定メッセージに返信。

### チェーン呼び出し例

```python
# 基本送信
await onebot.Send.To("group", 123456).Text("こんにちは")

# @単一ユーザー
await onebot.Send.To("group", 123456).At(789012).Text("こんにちは")

# @複数ユーザー
await onebot.Send.To("group", 123456).At(111).At(222).At(333).Text("皆さんこんにちは")

# OneBot12 形式メッセージ送信
ob12_msg = [{"type": "text", "data": {"text": "Hello"}}]
await onebot.Send.To("group", 123456).Raw_ob12(ob12_msg)

# いいね
await onebot.Send.Like(123456, times=10)

# グループメンバーをミュート
await onebot.Send.To("group", 123456).Ban(789012, duration=3600)

# ミュート解除
await onebot.Send.To("group", 123456).Ban(789012, duration=0)

# キック
await onebot.Send.To("group", 123456).Kick(789012)

# グループ管理者設定
await onebot.Send.To("group", 123456).SetAdmin(789012)

# グループ名変更
await onebot.Send.To("group", 123456).SetGroupName("新しいグループ名")

# グループ情報取得
result = await onebot.Send.To("group", 123456).GetGroupInfo()

# 指定アカウントで操作
await onebot.Send.Using("main").To("group", 123456).Ban(789012)
```

### 非対応タイプの処理

未定義の送信メソッドを呼び出すと、アダプターはテキスト提示を返す：
```python
# 存在しないメソッドを呼び出し
await onebot.Send.To("group", 123456).SomeUnsupportedMethod(arg1, arg2)
# 実際の送信: "[非対応送信タイプ] メソッド名: SomeUnsupportedMethod, 引数: [...]"
```

## リクエスト操作（Request DSL）

アダプターはリクエスト操作 DSL を提供し、友達リクエストとグループリクエスト（入群/招待）の承認/拒否を処理。

### Event ショートカットメソッド

リクエストイベントは `event.approve()` と `event.reject()` ショートカットに対応し、内部で Request DSL を自動呼び出し：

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

### Request DSL の手動呼び出し

```python
# リクエスト承認
await onebot.Request("flag_string").accept()

# リクエスト拒否
await onebot.Request("flag_string").reject()

# 指定アカウントで操作
await onebot.Request("flag_string").Using("main").accept()
```

### 完全な例

```python
from ErisPulse.Core.Event import request

@request.on_friend_request()
async def handle_friend_request(event):
    comment = event.get("comment", "")

    # 方式 1：Event ショートカットを使用
    if comment == "passphrase":
        await event.approve()
    else:
        await event.reject()

    # 方式 2：Request DSL を使用
    flag = event.get("flag")
    if comment == "passphrase":
        await onebot.Request(flag).accept()
    else:
        await onebot.Request(flag).reject()
```

### リクエスト操作の戻り値

```python
{
    "status": "ok",
    "retcode": 0,
    "data": {...},
    "message_id": "",
    "message": ""
}
```

## イベントタイプマッピング

### 標準 OB12 マッピング

| OB11 元タイプ | 変換後 detail_type | 説明 |
|--------------|-------------------|------|
| message_type: private | `private` | プライベートメッセージ |
| message_type: group | `group` | グループメッセージ |
| request_type: friend | `friend` | 友達リクエスト |
| request_type: group | `group` | グループリクエスト |
| meta_event_type: heartbeat | `heartbeat` | ハートビート |
| notice_type: group_upload | `group_file_upload` | グループファイルアップロード |
| notice_type: group_admin | `group_admin_change` | グループ管理者変動 |
| notice_type: group_increase | `group_member_increase` | グループメンバー増加 |
| notice_type: group_decrease | `group_member_decrease` | グループメンバー減少 |
| notice_type: group_ban | `group_ban` | グループミュート |
| notice_type: friend_add | `friend_increase` | 友達追加 |
| notice_type: friend_delete | `friend_decrease` | 友達削除 |
| notice_type: group_recall / friend_recall | `message_recall` | メッセージ撤回 |

### プラットフォーム固有イベント（onebot11_ 接頭辞）

| OB11 元タイプ | 変換後 detail_type | 説明 |
|--------------|-------------------|------|
| meta_event_type: lifecycle | `onebot11_lifecycle` | OneBot 実装ライフサイクル |
| notify + sub_type: honor | `onebot11_honor` | グループ名誉変更 |
| notify + sub_type: poke | `onebot11_poke` | つつき |
| notify + sub_type: lucky_king | `onebot11_lucky_king` | グループ紅包の幸運王 |
| CQ コード未知タイプ | セグメント `onebot11_{type}` | 未認識 CQ コード |

### イベント例

```json
// 友達リクエスト
{
  "type": "request",
  "detail_type": "friend",
  "user_id": "789012",
  "comment": "友達追加してください",
  "request_id": "flag_abc123",
  "flag": "flag_abc123"
}

// ハートビート
{
  "type": "meta_event",
  "detail_type": "heartbeat",
  "interval": 5000,
  "status": {...}
}

// ライフサイクル（プラットフォーム固有）
{
  "type": "meta_event",
  "detail_type": "onebot11_lifecycle",
  "sub_type": "enable"
}

// つつき（プラットフォーム固有）
{
  "type": "notice",
  "detail_type": "onebot11_poke",
  "group_id": "123456",
  "user_id": "789012",
  "target_id": "345678"
}

// グループ紅包の幸運王（プラットフォーム固有）
{
  "type": "notice",
  "detail_type": "onebot11_lucky_king",
  "group_id": "123456",
  "user_id": "789012",
  "target_id": "345678"
}

// 名誉変更（プラットフォーム固有）
{
  "type": "notice",
  "detail_type": "onebot11_honor",
  "group_id": "123456",
  "user_id": "789012",
  "honor_type": "talkative"
}

// CQ コード拡張セグメント
{
  "type": "message",
  "message": [
    {"type": "onebot11_shake", "data": {}}
  ]
}
```

### 拡張フィールド説明

- すべての固有フィールドは `onebot11_` 接頭辞で識別
- 元イベントデータは `onebot11_raw` フィールドに保持
- 元イベントタイプは `onebot11_raw_type` フィールドに保持
- メッセージ内容の CQ コードは対応するセグメントに変換（標準タイプは接頭辞なし、未知タイプは `onebot11_` 接頭辞を付与）
- 返信メッセージは `reply` タイプのセグメントを追加
- @メッセージは `mention` タイプのセグメントを追加

## イベント拡張メソッド

OneBot11 アダプターはイベントオブジェクトに以下のプラットフォーム固有メソッドを登録し、イベントハンドラー内で直接呼び出し可能：

```python
from ErisPulse.Core.Event import message

@message.on_message()
async def handle_message(event):
    raw_event = event.get_raw_event()
    raw_self_id = event.get_raw_self_id()
    sender_info = event.get_sender_info()
    sender_role = event.get_sender_role()
```

### メソッド一覧

| メソッド | 戻り値型 | 説明 |
|------|----------|------|
| `get_raw_event()` | `dict` | OneBot11 完全な元イベントデータ取得 |
| `get_raw_self_id()` | `str` | 元 self_id（Bot の QQ 番号）取得 |
| `get_sender_info()` | `dict` | 完全な送信者情報取得（nickname・role・level など含む） |
| `get_sender_role()` | `str` | グループ内の送信者ロール取得（owner/admin/member） |
| `get_sender_level()` | `int` | 送信者レベル取得 |
| `get_sender_title()` | `str` | 送信者グループ称号取得 |
| `is_system_message()` | `bool` | システムメッセージか判定（sub_type == "system"） |

### 使用例

```python
from ErisPulse.Core.Event import message, command

@message.on_group_message()
async def handle_group(event):
    role = event.get_sender_role()
    if role == "admin" or role == "owner":
        await event.reply("管理者こんにちは！")

    title = event.get_sender_title()
    if title:
        await event.reply(f"あなたの称号は: {title}")

@command("whoami")
async def whoami(event):
    info = event.get_sender_info()
    nickname = info.get("nickname", "不明")
    level = event.get_sender_level()
    await event.reply(f"ニックネーム: {nickname}, レベル: {level}")
```

## 設定オプション

OneBot11 アダプターはマルチアカウントアーキテクチャを採用し、各アカウントは独立設定。設定キー名は `OneBotAdapter`。

### アカウント設定フィールド

| フィールド | 型 | 必須 | デフォルト値 | 説明 |
|------|------|------|--------|------|
| `bot_id` | `str` | はい | `""` | ボット QQ 番号、アカウント識別用 |
| `mode` | `str` | いいえ | `"server"` | 動作モード：`"server"`（受動リッスン）または `"client"`（能動接続） |
| `url` | `str` | いいえ | `"ws://127.0.0.1:3001"` | Client モードの WebSocket アドレス |
| `token` | `str` | いいえ | `""` | 認証 Token（Client モード接続 Token / Server モード検証 Token） |
| `server_path` | `str` | いいえ | `"/"` | Server モードの WebSocket パス |
| `enabled` | `bool` | いいえ | `true` | このアカウントを有効にするか |
| `name` | `str` | いいえ | `""` | アカウント備考名 |

### 組み込みデフォルト値

- 再接続間隔：30 秒
- API 呼び出しタイムアウト：30 秒

### 設定例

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

### デフォルト設定

アカウントが未設定の場合、アダプターが自動作成：
```toml
[OneBotAdapter.accounts.default]
bot_id = ""
mode = "server"
server_path = "/"
enabled = true
```

## 送信メソッドの戻り値

すべての送信メソッドは Task オブジェクトを返し、直接 await で送信結果を取得可能。戻り値は ErisPulse アダプター標準化戻り値規範に準拠：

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

### マルチアカウント送信構文

```python
# アカウント選択メソッド
await onebot.Send.Using("main").To("group", 123456).Text("メインアカウントメッセージ")
await onebot.Send.Using("backup").To("group", 123456).Image("http://example.com/image.jpg")

# bot_id でアカウント選択
await onebot.Send.Using("123456789").To("group", 123456).Text("QQ 番号で選択")

# API 呼び出し形式
await onebot.call_api("send_msg", account_id="main", group_id=123456, message="Hello")
```

### アカウント解決優先度

`call_api` と `Using()` における `account_id` パラメータの解決優先度：
1. アカウント名の完全一致
2. `bot_id` フィールド一致
3. アカウントの任意の `str` 型フィールド一致
4. 最初の有効アカウントにフォールバック

## 非同期処理機構

OneBot11 アダプターは非同期ノンブロッキング設計を採用し、以下を保証：
1. メッセージ送信はイベント処理ループをブロックしない
2. 複数の並行送信操作を同時実行可能
3. API レスポンスを適時処理
4. WebSocket 接続はアクティブ状態を維持
5. マルチアカウント並行処理、各アカウントは独立実行

## エラー処理

アダプターは完全なエラー処理機構を提供：
1. ネットワーク異常時の自動再接続（アカウントごと独立再接続、30 秒間隔）
2. API 呼び出しタイムアウト処理（固定 30 秒タイムアウト；タイムアウトは `retcode=33001` 標準失敗レスポンスを返す）
3. アカウント未接続/接続切断時、`call_api` は `ConnectionError` を送出せず `retcode=33001` 標準失敗レスポンスを返す
4. 接続失敗時は間隔に従い自動再試行

## イベント処理強化

マルチアカウントモードでは全イベントにアカウント情報を自動付与：
```python
{
    "type": "message",
    "detail_type": "private",
    "self": {"user_id": "123456789", "platform": "onebot11"},
    "platform": "onebot11",
    // ... その他イベントフィールド
}
```

アダプターは `self_id → account_name` マッピングを自動維持；`event.reply()` はアカウントを手動指定せず送信元アカウントへ正しくルーティング。

## 管理インターフェース

```python
# 全アカウント情報取得
accounts = onebot.accounts

# アカウント接続状態確認
connection_status = {
    account_id: connection is not None and not connection.closed
    for account_id, connection in onebot.connections.items()
}

# アカウントの動的有効/無効化（アダプター再起動が必要）
onebot.accounts["test"].enabled = False
```

## self_id 自動マッピング

アダプターは OneBot `self_id`（QQ 番号）から `account_name` へのマッピングを自動構築し、イベント回路由に使用：

```python
# アダプター内部で自動完了
# イベント受信時、self.user_id フィールドに bot_id を充填
# アダプターが自動記録: self_id("123456789") → account_name("main")

# そのため event.reply() は正しいアカウントを自動で見つけて送信できる
@message.on_message()
async def handler(event):
    await event.reply("正しいアカウントへ自動ルーティング")
```
