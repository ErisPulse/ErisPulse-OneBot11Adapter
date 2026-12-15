# 更新日志

所有版本更新遵循 [语义化版本控制](https://semver.org/lang/zh-CN/) 规范。

> **如何阅读本日志**
> 每个版本分为 "新增"/"变更"/"修复"/"移除"/"废弃" 等部分。建议开发者在升级前先阅读对应版本的 Breaking Change 和修复内容。

> **贡献日志**
> 如需为新版本添加日志，请在对应版本号下补充内容，并注明日期和主要贡献者。

---

## 规则

### 必须包含的信息
1. **贡献者信息**：每项变更必须标明贡献者，格式为 `@Github用户名`
2. **变更类型**：明确标识变更类型（新增/变更/修复/移除/废弃等）
3. **日期信息**：版本发布日期采用 `YYYY/MM/DD` 格式

### 示例格式

```markdown
## [version] - 2025/08/20
> 开发版本

### 新增

- By [贡献者](https://github.com/贡献者)
  - `模块名` 模块新增功能描述：
    - 具体功能点1
    - 具体功能点2
```

## [4.6.10] - 2026-12-15

### 修复

- 移除按业务帧接收空闲（90s）判定半开并重连的逻辑：底层 aiohttp 心跳 ping/pong 不可见于 `receive()`，安静连接会被周期性误判重连；半开检测改由 aiohttp 心跳（pong 超时以 ERROR 帧结束 `receive()`）负责。

## [4.6.9] - 2026-12-11

### 新增

- 声明 `min_sdk_version = "2.7.1"`：ErisPulse 低于该版本时加载期报错并跳过本适配器。

## [4.6.8] - 2026/12/11

### 新增

- 公共 `get_supported_actions`（Api DSL 与 call_api 本地应答）：返回适配器本地实现/映射的标准动作列表；OB11 同名动作透传服务端、支持性取决于服务端实现，语义见 platform-features.md。

## [4.6.7] - 2026/12/11

### 修复

- 异常路径不再静默吞掉：旧 WS 连接关闭失败/超时、disconnect 元事件发射失败、合并转发端点失败回退、上传文件读取/临时文件清理失败与框架版本检测失败均按级别留痕（清理/软降级 debug、坏帧 error 带账户上下文），重连与失败响应行为不变；坏 JSON 帧与 WS 文本日志不再打印原始帧内容（只留长度），避免泄露 token/敏感内容。

## [4.6.6] - 2026/12/11

### 修复

- 客户端 WS 重连改为指数退避+抖动+上限（1s 起、60s 封顶，连续失败 8 次后冷却 300s 再试探，不永久停止）；重连前显式关闭旧连接，启用 30s 心跳与 90s 接收空闲超时以发现半开连接，连接稳定存活 60s 后退避计数清零。

## [4.6.5] - 2026/12/11

### 修复

- 文件上传不再固定 `base64://`：OB11 实现对该形态支持不一（go-cqhttp 的 `upload_group_file`/`upload_private_file` 仅接受本地路径，NapCat 支持 base64）。`Api.upload_file` 与 `Send.File` 发送前按来源选择形态——本地路径直传（失败回退 base64），bytes/URL 先 base64、后端拒绝时写临时文件以本地路径重试并记忆账户能力（临时文件用后即删）；两次均失败透传最后一次后端响应。`Send.File` 改经 `upload_group_file`/`upload_private_file` 发送（原 `send_msg` file 段仅部分实现支持）。

## [4.6.4] - 2026/12/11

### 变更

- 明确标准文件动作信号口径：`upload_file` 原生映射 OB11 `upload_group_file` / `upload_private_file`；`get_file` 与分片传输动作按 OB11 后端能力透传，后端不支持时原样返回其后端错误码，适配器不代答 `10002`。

## [4.6.3] - 2026/11/10

### 修复
- By @wsu2059q
    - 多账户请求审批路由：审批账户优先经 `request_context`（`Using()` > 事件链自动绑定）取值，留存账户兜底；账户无法解析到具体实例时快速失败（错误码 34005），不再静默回退默认账户——回退会把操作打到错误连接（flag 会话级隔离，默认账户会话内不存在，平台报 invalid，表现为「只有第一个账户能操作」）
    - 请求上下文统一存储单键快照持久化（`start()` 加载 / 事件到达与处理后写透；存储不可用降级仅内存），重启后仍可审批未处理请求
    - 请求端点调用的账户参数改用标准名 `account_id`（框架 ≥2.12 自动适配旧名场景）

## [3.6.1] - 2026/02/11

### 变更
- By @wsu2059q
    - 新增方法名大小写不敏感支持：通过 `_METHOD_MAP` 映射表，支持任意大小写组合调用方法（如 `text()`/`TEXT()`/`TeXt()` 等）
    - 修复File()方法中发送为Text的问题

---

## [3.6.0] - 2026/02/11
> 重构消息发送架构，支持 OneBot12 格式兼容

### 新增
- By @wsu2059q
  - `Core.py` 消息发送 DSL 全面重构：
    - 支持链式调用（At/AtAll/Reply 等修饰符）
    - 新增 `Raw_ob12()` 方法支持 OneBot12 格式消息发送
    - 新增 `File()` 通用文件发送接口
    - 新增 `__getattr__` 处理不支持的消息类型
  - 消息数组格式支持（替代 CQ 码字符串拼接）
  - `_build_message_array()` 方法统一构建消息段
  - `_convert_ob12_to_ob11()` 方法实现 OB12 到 OB11 格式转换
  - 支持 `base64://` 协议发送媒体文件

### 变更
- By @wsu2059q
  - 消息发送从 CQ 码字符串改为 OneBot11 消息段数组格式
  - `Text()`/`Image()`/`Voice()`/`Video()`/`Face()` 等方法内部实现重构
  - 媒体文件发送优化：优先 base64，失败回退临时文件
  - 临时文件延迟清理机制（1秒后删除）
  - 移除 `Raw()` 方法（被 `Raw_ob12()` 替代）
  - 移除 `Edit()` 方法（撤回+重发逻辑移除）
  - 移除 `Batch()` 方法（批量发送逻辑简化）
  - 移除 `Rps()`/`Dice()`/`Shake()`/`Anonymous()`/`Contact()`/`Location()`/`Music()`/`Forward()`/`Node()`/`Xml()`/`Json()`/`Poke()`/`Gift()`/`MarketFace()` 等非常用方法

### 修复
- By @wsu2059q
  - 修复 `_send_bytes()` 中临时文件过早删除问题
  - 修复消息段数组构建时的链式修饰逻辑

---

## [3.5.1] - 2025/08/22
> 添加 bot_id 支持，改进多账户管理

### 新增
- By @wsu2059q
  - `OneBotAccountConfig` 新增 `bot_id` 必填字段
  - 支持通过 bot_id 查找账户
  - 所有日志输出增加 bot_id 标识

### 变更
- By @wsu2059q
  - `call_api()` 支持通过 bot_id 或账户名定位账户
  - 事件 `self.user_id` 使用 bot_id 而非账户名
  - 旧配置迁移提示优化

---

## [3.5.0] - 2025/08/22
> 支持多账户配置与管理

### 新增
- By @wsu2059q
  - 多账户架构：支持同时配置和运行多个 OneBot 账户
  - `OneBotAccountConfig` 数据类定义账户配置
  - `_load_account_configs()` 加载多账户配置
  - 每个账户独立的 WebSocket 连接管理
  - `accounts` / `connections` / `sessions` / `reconnect_tasks` 分账户存储
  - 支持混合运行模式（Server/Client 同时运行）
  - `Send` 类新增 `Account()` 方法指定发送账户
  - 事件自动添加 `account_id` 字段标识来源账户

### 变更
- By @wsu2059q
  - 配置结构改为 `OneBotv11_Adapter.accounts.{account_name}`
  - 完全兼容旧配置格式（自动迁移，不强制保存新配置）
  - `call_api()` 新增 `account_id` 参数
  - `connect()` / `_listen()` / `_handle_message()` 等改为按账户处理
  - 每个账户独立注册 WebSocket 路由

### 修复
- By @wsu2059q
  - 修复多账户下 API 响应 Future 冲突问题
  - 修复账户连接状态管理问题

---

## [3.4.0] - 2025/08/21

### 变更
- 向 `convert` 模块添加 `onebot11_raw_type` 字段
- 删除提交原始数据的接口（交由ErisPulse处理原生事件分发）