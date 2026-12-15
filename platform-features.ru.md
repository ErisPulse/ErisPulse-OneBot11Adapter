[English](platform-features.en.md) | [简体中文](platform-features.md) | [繁體中文](platform-features.zh-TW.md) | [日本語](platform-features.ja.md) | [Русский](platform-features.ru.md)

# Возможности платформы OneBot11

OneBot11Adapter — адаптер, построенный на протоколе OneBot V11.

---

## Информация о документе

- Версия модуля: 4.6.10
- Сопровождающий: ErisPulse
- Обновлено: 2026-12-15

## Общие сведения

- Платформа: OneBot — стандарт интерфейса чат-бот приложений
- Имя адаптера: OneBotAdapter
- Поддерживаемая версия протокола/API: OneBot V11
- Несколько аккаунтов: мультиаккаунтная архитектура по умолчанию; несколько аккаунтов OneBot можно настроить и запускать одновременно
- Ключ конфигурации: `OneBotAdapter`

## Обновления парадигмы v5 (с 4.3.0)

Адаптер завершил выравнивание по парадигме v5 (инкрементальное обновление, совместимость API):

- **Наследование BaseConverter**: общие поля конвертера (id/time/platform/self/raw) строятся фреймворковым build_base_event и переопределяются именами полей OB11 (echo/time/self_id)
- **Принадлежность задач spawn_background**: задача подключения режима Client теперь использует Runtime.spawn_background (атрибуция владельца, автоматическая очистка при shutdown)
- **Мягкая зависимость от фреймворка**: установка адаптера больше не объявляет жёсткую зависимость ErisPulse, избегая изменения версии фреймворка при разрешении pip; runtime проверяет ErisPulse>=2.7.1 и логирует подсказку при слишком старой версии
- **Лог версии при запуске**: при инициализации выводится OneBotAdapter vX.Y.Z загружен

Имеющиеся возможности (с 4.2.0): несколько аккаунтов, сопоставление стандартных действий Api DSL (get_self_info→get_login_info и т.д.), Request DSL (одобрение запросов дружбы/группы: event.approve() / event.reject()), EventMixin, i18n.

С 4.3.1 обработка событий запросов реализована по спецификации; см. раздел [Выравнивание по стандарту](#standardization-alignment) ниже.

---
## Стандартные Api-действия (Api DSL)

Адаптер автоматически сопоставляет стандартные имена действий OneBot12 с именами действий OB11, поэтому модули могут вызывать единообразно кроссплатформенно:

| Стандартное действие OB12 | Действие OB11 | Описание |
|--------------|-----------|------|
| get_self_info | get_login_info | Стандартизация полей user_id/user_name/user_displayname |
| get_user_info | get_stranger_info | Стандартизация полей |
| delete_message | delete_msg | Отзыв сообщения |
| leave_group | set_group_leave | Выход из группы |
| get_friend_list | get_friend_list | Имя действия совпадает, прозрачная передача по умолчанию |
| get_group_info | get_group_info | Имя действия совпадает, прозрачная передача по умолчанию |
| upload_file | upload_group_file / upload_private_file | Расширенные параметры group_id/user_id; форма параметра file откатывается по возможностям реализации (локальный путь → base64:// → временный файл) |
| get_file / upload_file_fragmented / get_file_fragmented | Одноимённые или расширенные действия бэкенда | Прозрачная передача по возможностям бэкенда OB11; при неподдержке возвращается исходный код ошибки бэкенда (10002 за него не отвечается) |

> **Различия реализаций загрузки файлов**: реализации OB11 по-разному поддерживают параметр `file` в `upload_group_file` / `upload_private_file` — go-cqhttp принимает только локальные пути, NapCat поддерживает `base64://`. Перед отправкой адаптер выбирает форму по источнику: локальные пути отправляются напрямую (при сбое откат к `base64://`); bytes/URL сначала `base64://`, при отказе бэкенда записывается временный файл и повторяется как локальный путь, запоминая отказ base64 для этого аккаунта (далее сразу временные файлы, удаляемые после использования). При сбое обеих попыток передаётся последний ответ бэкенда.

### Объявление действий (get_supported_actions)

`Api.get_supported_actions()` и `call_api("get_supported_actions")` отвечаются локально (независимо от подключения аккаунта); data — отсортированный массив имён действий, только стандартные действия с локальной реализацией/сопоставлением на стороне адаптера:

`delete_message` / `get_self_info` / `get_supported_actions` / `get_user_info` / `leave_group` / `upload_file`

Прозрачная семантика (не включается в объявление):

- Одноимённые действия OB11 (`get_friend_list` / `get_group_info` / `get_group_list` / `get_group_member_info` / `get_group_member_list` / `set_group_name` / `get_status`) передаются серверу как есть; стандартный сервер OB11 ожидаемо поддерживает их, data использует поля протокола OB11 (не нормализованные к стандартным полям OB12)
- Специфичные имена действий OB12 (12 канальных, `get_file`, 2 фрагментированных, `get_latest_events`, `get_version`) не имеют аналога в OB11; после передачи сервер возвращает свой исходный код ошибки (адаптер не отвечает 10002 за него)
- `send_message` отправляется через Send DSL (`send_msg`) и не входит в объявление действий call_api
- `upload_file` дополнительно требует `group_id` или `user_id` (загрузка OB11 привязывает цель)

### Базовое использование

```python
from ErisPulse import sdk
onebot = sdk.adapter.get("onebot11")

# Получить информацию о боте
result = await onebot.Api.get_self_info()
print(result["data"]["user_id"], result["data"]["user_name"])

# Отозвать сообщение
await onebot.Api.delete_message(message_id=123456)

# Загрузка файла группы (локальный путь напрямую; источники bytes/URL откатываются к base64/временному файлу по возможностям реализации)
result = await onebot.Api.upload_file(type="path", name="file.zip", path="/path/to/file.zip", group_id=123456)

# Указание аккаунта (мультиаккаунт)
result = await onebot.Api.Using("main").get_self_info()

# Несопоставленные действия OB11 вызываются через аварийный люк call() (общее для расширений NapCat/Lagrange)
result = await onebot.Api.call("send_poke", group_id=123, user_id=456)
```

### Расширения протокола OB11 (общие для NapCat/go-cqhttp/SnowLuma)

Часто используемые расширенные действия обёрнуты в типизированные методы (mixin `OB11ExtensionApi`), с поддержкой автодополнения IDE:

```python
await onebot.Api.send_poke(user_id=789, group_id=123456)
await onebot.Api.set_msg_emoji_like(message_id=123, emoji_id="76")
await onebot.Api.mark_msg_as_read(group_id=123456)
result = await onebot.Api.get_group_msg_history(group_id=123456, count=20)
await onebot.Api.set_essence_msg(message_id=123)
result = await onebot.Api.ocr_image(image="https://example.com/img.png")
```

> Расширенные действия используют имена действий OB11 напрямую, без префикса платформы. Немногие необёрнутые действия вызываются через `Api.call("action_name", ...)`.

### Методы запросов Send (устарели)

Следующие методы Send всё ещё работают, но помечены устаревшими; рекомендуется Api DSL:

| Метод Send (устарел) | Замена Api DSL |
|------------------|-------------|
| `Send.GetLoginInfo()` | `Api.get_self_info()` |
| `Send.GetFriendList()` | `Api.get_friend_list()` |
| `Send.GetGroupInfo()` | `Api.get_group_info(group_id)` |
| `Send.GetGroupList()` | `Api.get_group_list()` |
| `Send.GetGroupMemberInfo(uid)` | `Api.get_group_member_info(gid, uid)` |
| `Send.GetGroupMemberList()` | `Api.get_group_member_list(gid)` |
| `Send.GetMsg(mid)` | `Api.call("get_msg", message_id=mid)` |
| `Send.GetForwardMsg(id)` | `Api.call("get_forward_msg", id=id)` |

## Выравнивание по стандарту

Этот раздел описывает соответствие адаптера спецификациям стандартизации ErisPulse. Подробности см. в документах SDK «Спецификация операций запросов» (`docs/zh-CN/standards/request-action-spec.md`) и «Спецификация ответа API» (`docs/zh-CN/standards/api-response.md`).

### Обработка событий запросов (с 4.3.1)

Адаптер реализует приём и ответ на события запросов согласно спецификации операций запросов:

- **Сохранение контекста**: вход события сопоставляет `request_id` с `{request_type, sub_type, group_id, account, ts}` и кэширует (TTL 3600 с, лимит 512 записей, очистка после успешной обработки) для последующей маршрутизации `accept()`/`reject()`
- **Приоритет маршрутизации эндпоинта**: явные kwargs `accept()`/`reject()` (`request_type`/`sub_type`/`group_id` — зарезервированные имена) > сохранённый контекст события > откат к эндпоинту дружбы (`set_friend_add_request`) с выводом WARNING
- **Приглашение/заявка в группу**: при `request_type == "group"` корректно маршрутизируется в `set_group_add_request` (заявка `sub_type="add"`, приглашение `sub_type="invite"`)
- **Примечание об устаревании**: до 4.3.1 тип запроса задавался приватным параметром `_request_type`; это устарело и игнорируется при передаче

### Обработка ошибок call_api

- Когда аккаунт не подключён или соединение закрыто, `call_api` больше не выбрасывает `ConnectionError`, а возвращает стандартный ответ сбоя (`status="failed"`, `retcode=33001`)
- Таймауты вызова API также возвращают стандартный ответ сбоя (`retcode=33001`)

### Двойная совместимость поля аккаунта

- `call_api` принимает и стандартное поле `account_id`, и старое имя `_account_id` (приоритет стандартного); ApiDSL фреймворка адаптируется автоматически, в коде модулей рекомендуется `account_id`
- Все методы Send DSL читают `send_context`: в цепочке событий автоматически используется исходный аккаунт текущего события; аккаунт, явно заданный через `Using()`, приоритетнее

### Спецификация кодов ошибок

| retcode | Значение | Сценарий срабатывания |
|---------|------|----------|
| 0 | Успех | Действие выполнено успешно |
| 33001 | Сетевая ошибка | Аккаунт не подключён, соединение закрыто, таймаут вызова API |
| 10002 | Неподдерживаемое действие | Не генерируется самим адаптером; действие определяется бэкендом OB11, при нереализованности передаются его исходный код ошибки и ответ |
| 10003 | Ошибка параметра | Отсутствуют обязательные параметры |

> Сырые данные ответа платформы сохраняются в поле `onebot11_raw`.

---
## Поддерживаемые типы отправки сообщений

Все методы отправки используют цепочечный синтаксис, например:
```python
from ErisPulse.Core import adapter
onebot = adapter.get("onebot11")

# Отправка с аккаунта по умолчанию
await onebot.Send.To("group", group_id).Text("Hello World!")

# Отправка с указанного аккаунта
await onebot.Send.Using("main").To("group", group_id).Text("Сообщение с основного аккаунта")

# Цепочечные модификаторы: @пользователь + ответ
await onebot.Send.To("group", group_id).At(123456).Reply(msg_id).Text("Сообщение-ответ")

# @все
await onebot.Send.To("group", group_id).AtAll().Text("Сообщение-объявление")
```

### Базовые методы отправки

- `.Text(text: str)`: отправить текстовое сообщение.
- `.Image(file: Union[str, bytes], filename: str = "image.png")`: отправить изображение (поддерживаются URL, Base64 или bytes).
- `.Voice(file: Union[str, bytes], filename: str = "voice.amr")`: отправить голосовое сообщение.
- `.Video(file: Union[str, bytes], filename: str = "video.mp4")`: отправить видео-сообщение.
- `.Face(id: Union[str, int])`: отправить эмодзи QQ.
- `.File(file: Union[str, bytes], filename: str = None)`: отправить файл в текущую сессию (через `upload_group_file` / `upload_private_file`; локальные пути напрямую, bytes/base64:///data:/URL откатываются к base64/временному файлу по возможностям реализации).
- `.Raw_ob12(message: List[Dict], **kwargs)`: отправить сообщение формата OneBot12 (автопреобразование в OB11).
- `.Recall(message_id: Union[str, int])`: отозвать сообщение.

### Методы операций с группой

Следующие методы требуют указания целевой группы через `To("group", group_id)` и выполняются в контексте группы:

- `.Kick(user_id, reject_add_request=False)`: кикнуть участника группы.
- `.Ban(user_id, duration=1800)`: мут участника группы (секунды); 0 снимает мут.
- `.WholeBan(enable=True)`: включить/выключить мут всей группы.
- `.SetAdmin(user_id, enable=True)`: назначить/снять админа группы.
- `.SetCard(user_id, card="")`: задать карточку участника.
- `.SetGroupName(name)`: изменить название группы.
- `.Leave(is_dismiss=False)`: выйти из группы (владелец может распустить).
- `.SetTitle(user_id, title="")`: задать титул в группе.
- `.SetPortrait(file)`: задать аватар группы.

### Методы запросов

- `.GetMsg(message_id)`: получить содержимое сообщения.
- `.GetForwardMsg(id)`: получить сообщение сводной пересылки.
- `.GetLoginInfo()`: получить информацию о текущем аккаунте входа.
- `.GetFriendList()`: получить список друзей.
- `.GetGroupInfo()`: получить информацию о группе (нужен `To("group", group_id)`).
- `.GetGroupList()`: получить список групп.
- `.GetGroupMemberInfo(user_id)`: получить информацию об участнике (нужен `To("group", group_id)`).
- `.GetGroupMemberList()`: получить список участников (нужен `To("group", group_id)`).

### Методы операций с друзьями

- `.Like(user_id, times=1)`: отправить лайк другу (до 10 раз).

### Цепочечные методы-модификаторы (комбинируются)

Цепочечные методы-модификаторы возвращают `self`, поддерживают цепочки и должны вызываться до финального метода отправки:

- `.At(user_id: Union[str, int], name: str = None)`: @ указанного пользователя (можно многократно).
- `.AtAll()`: @ всех.
- `.Reply(message_id: Union[str, int])`: ответ на указанное сообщение.

### Примеры цепочечных вызовов

```python
# Базовая отправка
await onebot.Send.To("group", 123456).Text("Привет")

# @ одного пользователя
await onebot.Send.To("group", 123456).At(789012).Text("Привет")

# @ нескольких пользователей
await onebot.Send.To("group", 123456).At(111).At(222).At(333).Text("Всем привет")

# Отправка сообщения формата OneBot12
ob12_msg = [{"type": "text", "data": {"text": "Hello"}}]
await onebot.Send.To("group", 123456).Raw_ob12(ob12_msg)

# Лайк
await onebot.Send.Like(123456, times=10)

# Мут участника группы
await onebot.Send.To("group", 123456).Ban(789012, duration=3600)

# Снять мут
await onebot.Send.To("group", 123456).Ban(789012, duration=0)

# Кик
await onebot.Send.To("group", 123456).Kick(789012)

# Назначить админа группы
await onebot.Send.To("group", 123456).SetAdmin(789012)

# Изменить название группы
await onebot.Send.To("group", 123456).SetGroupName("Новое название группы")

# Получить информацию о группе
result = await onebot.Send.To("group", 123456).GetGroupInfo()

# Операция с указанным аккаунтом
await onebot.Send.Using("main").To("group", 123456).Ban(789012)
```

### Обработка неподдерживаемых типов

При вызове неопределённого метода отправки адаптер возвращает текстовую подсказку:
```python
# Вызов несуществующего метода
await onebot.Send.To("group", 123456).SomeUnsupportedMethod(arg1, arg2)
# Фактически отправлено: "[Неподдерживаемый тип отправки] метод: SomeUnsupportedMethod, аргументы: [...]"
```

## Операции запросов (Request DSL)

Адаптер предоставляет DSL операций запросов для одобрения/отклонения запросов дружбы и групповых запросов (вступление/приглашение).

### Быстрые методы Event

События запросов поддерживают быстрые методы `event.approve()` и `event.reject()`, внутренне вызывающие Request DSL:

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

### Ручной вызов Request DSL

```python
# Одобрить запрос
await onebot.Request("flag_string").accept()

# Отклонить запрос
await onebot.Request("flag_string").reject()

# Операция с указанным аккаунтом
await onebot.Request("flag_string").Using("main").accept()
```

### Полный пример

```python
from ErisPulse.Core.Event import request

@request.on_friend_request()
async def handle_friend_request(event):
    comment = event.get("comment", "")

    # Вариант 1: быстрый метод Event
    if comment == "passphrase":
        await event.approve()
    else:
        await event.reject()

    # Вариант 2: Request DSL
    flag = event.get("flag")
    if comment == "passphrase":
        await onebot.Request(flag).accept()
    else:
        await onebot.Request(flag).reject()
```

### Возвращаемое значение операции запроса

```python
{
    "status": "ok",
    "retcode": 0,
    "data": {...},
    "message_id": "",
    "message": ""
}
```

## Сопоставление типов событий

### Стандартное сопоставление OB12

| Исходный тип OB11 | detail_type после преобразования | Описание |
|--------------|-------------------|------|
| message_type: private | `private` | Личное сообщение |
| message_type: group | `group` | Групповое сообщение |
| request_type: friend | `friend` | Запрос дружбы |
| request_type: group | `group` | Групповой запрос |
| meta_event_type: heartbeat | `heartbeat` | Сердцебиение |
| notice_type: group_upload | `group_file_upload` | Загрузка файла группы |
| notice_type: group_admin | `group_admin_change` | Изменение админа группы |
| notice_type: group_increase | `group_member_increase` | Добавление участника группы |
| notice_type: group_decrease | `group_member_decrease` | Удаление участника группы |
| notice_type: group_ban | `group_ban` | Мут группы |
| notice_type: friend_add | `friend_increase` | Друг добавлен |
| notice_type: friend_delete | `friend_decrease` | Друг удалён |
| notice_type: group_recall / friend_recall | `message_recall` | Отзыв сообщения |

### Специфичные события платформы (префикс onebot11_)

| Исходный тип OB11 | detail_type после преобразования | Описание |
|--------------|-------------------|------|
| meta_event_type: lifecycle | `onebot11_lifecycle` | Жизненный цикл реализации OneBot |
| notify + sub_type: honor | `onebot11_honor` | Изменение почёта группы |
| notify + sub_type: poke | `onebot11_poke` | Тычок |
| notify + sub_type: lucky_king | `onebot11_lucky_king` | Счастливчик красного конверта группы |
| Неизвестный тип CQ-кода | Сегмент `onebot11_{type}` | Нераспознанный CQ-код |

### Примеры событий

```json
// Запрос дружбы
{
  "type": "request",
  "detail_type": "friend",
  "user_id": "789012",
  "comment": "Добавьте меня в друзья",
  "request_id": "flag_abc123",
  "flag": "flag_abc123"
}

// Сердцебиение
{
  "type": "meta_event",
  "detail_type": "heartbeat",
  "interval": 5000,
  "status": {...}
}

// Жизненный цикл (специфично для платформы)
{
  "type": "meta_event",
  "detail_type": "onebot11_lifecycle",
  "sub_type": "enable"
}

// Тычок (специфично для платформы)
{
  "type": "notice",
  "detail_type": "onebot11_poke",
  "group_id": "123456",
  "user_id": "789012",
  "target_id": "345678"
}

// Счастливчик красного конверта группы (специфично для платформы)
{
  "type": "notice",
  "detail_type": "onebot11_lucky_king",
  "group_id": "123456",
  "user_id": "789012",
  "target_id": "345678"
}

// Изменение почёта (специфично для платформы)
{
  "type": "notice",
  "detail_type": "onebot11_honor",
  "group_id": "123456",
  "user_id": "789012",
  "honor_type": "talkative"
}

// Расширенный сегмент CQ-кода
{
  "type": "message",
  "message": [
    {"type": "onebot11_shake", "data": {}}
  ]
}
```

### Поля расширения

- Все специфичные поля помечены префиксом `onebot11_`
- Исходные данные события сохраняются в поле `onebot11_raw`
- Исходный тип события сохраняется в поле `onebot11_raw_type`
- CQ-коды в содержимом сообщения преобразуются в соответствующие сегменты (стандартные типы без префикса; неизвестные получают префикс `onebot11_`)
- Сообщения-ответы добавляют сегмент типа `reply`
- @ сообщения добавляют сегмент типа `mention`

## Методы расширения событий

Адаптер OneBot11 регистрирует на объектах событий следующие специфичные для платформы методы, вызываемые напрямую в обработчиках:

```python
from ErisPulse.Core.Event import message

@message.on_message()
async def handle_message(event):
    raw_event = event.get_raw_event()
    raw_self_id = event.get_raw_self_id()
    sender_info = event.get_sender_info()
    sender_role = event.get_sender_role()
```

### Список методов

| Метод | Тип возврата | Описание |
|------|----------|------|
| `get_raw_event()` | `dict` | Получить полные исходные данные события OneBot11 |
| `get_raw_self_id()` | `str` | Получить исходный self_id (номер QQ бота) |
| `get_sender_info()` | `dict` | Получить полную информацию об отправителе (nickname, role, level и т.д.) |
| `get_sender_role()` | `str` | Получить роль отправителя в группе (owner/admin/member) |
| `get_sender_level()` | `int` | Получить уровень отправителя |
| `get_sender_title()` | `str` | Получить титул отправителя в группе |
| `is_system_message()` | `bool` | Является ли системным сообщением (sub_type == "system") |

### Пример использования

```python
from ErisPulse.Core.Event import message, command

@message.on_group_message()
async def handle_group(event):
    role = event.get_sender_role()
    if role == "admin" or role == "owner":
        await event.reply("Привет, админ!")

    title = event.get_sender_title()
    if title:
        await event.reply(f"Ваш титул: {title}")

@command("whoami")
async def whoami(event):
    info = event.get_sender_info()
    nickname = info.get("nickname", "Неизвестно")
    level = event.get_sender_level()
    await event.reply(f"Ник: {nickname}, уровень: {level}")
```

## Параметры конфигурации

Адаптер OneBot11 использует мультиаккаунтную архитектуру; каждый аккаунт настраивается независимо. Ключ конфигурации — `OneBotAdapter`.

### Поля конфигурации аккаунта

| Поле | Тип | Обязательно | По умолчанию | Описание |
|------|------|------|--------|------|
| `bot_id` | `str` | Да | `""` | Номер QQ бота, идентифицирует аккаунт |
| `mode` | `str` | Нет | `"server"` | Режим: `"server"` (пассивное прослушивание) или `"client"` (активное подключение) |
| `url` | `str` | Нет | `"ws://127.0.0.1:3001"` | Адрес WebSocket для режима Client |
| `token` | `str` | Нет | `""` | Token аутентификации (Token подключения Client / Token проверки Server) |
| `server_path` | `str` | Нет | `"/"` | Путь WebSocket для режима Server |
| `enabled` | `bool` | Нет | `true` | Включён ли этот аккаунт |
| `name` | `str` | Нет | `""` | Примечание-имя аккаунта |

### Встроенные значения по умолчанию

- Интервал переподключения: 30 секунд
- Таймаут вызова API: 30 секунд

### Пример конфигурации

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

### Конфигурация по умолчанию

Если ни один аккаунт не настроен, адаптер создаёт его автоматически:
```toml
[OneBotAdapter.accounts.default]
bot_id = ""
mode = "server"
server_path = "/"
enabled = true
```

## Возвращаемые значения методов отправки

Все методы отправки возвращают объект Task, который можно напрямую await для получения результата. Результаты следуют стандартизованной спецификации возврата адаптеров ErisPulse:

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

### Синтаксис мультиаккаунтной отправки

```python
# Методы выбора аккаунта
await onebot.Send.Using("main").To("group", 123456).Text("Сообщение основного аккаунта")
await onebot.Send.Using("backup").To("group", 123456).Image("http://example.com/image.jpg")

# Выбор аккаунта по bot_id
await onebot.Send.Using("123456789").To("group", 123456).Text("Выбрано по номеру QQ")

# Форма вызова API
await onebot.call_api("send_msg", account_id="main", group_id=123456, message="Hello")
```

### Приоритет разрешения аккаунта

Приоритет разрешения параметра `account_id` в `call_api` и `Using()`:
1. Точное совпадение имени аккаунта
2. Совпадение поля `bot_id`
3. Совпадение любого поля типа `str` аккаунта
4. Откат к первому включённому аккаунту

## Механизм асинхронной обработки

Адаптер OneBot11 использует асинхронный неблокирующий дизайн, обеспечивая:
1. Отправка сообщений не блокирует цикл обработки событий
2. Несколько параллельных операций отправки могут выполняться одновременно
3. Ответы API обрабатываются своевременно
4. WebSocket-соединение остаётся активным
5. Мультиаккаунтная параллельная обработка; каждый аккаунт работает независимо

## Обработка ошибок

Адаптер предоставляет полный механизм обработки ошибок:
1. Автоматическое переподключение при сетевых сбоях (независимое по аккаунтам, интервал 30 секунд)
2. Обработка таймаутов вызова API (фиксированный таймаут 30 секунд; таймаут возвращает стандартный ответ сбоя `retcode=33001`)
3. Когда аккаунт не подключён / соединение закрыто, `call_api` возвращает стандартный ответ сбоя `retcode=33001` вместо выброса `ConnectionError`
4. Автоматические повторы по интервалу при сбое соединения

## Улучшения обработки событий

В мультиаккаунтном режиме информация об аккаунте автоматически добавляется ко всем событиям:
```python
{
    "type": "message",
    "detail_type": "private",
    "self": {"user_id": "123456789", "platform": "onebot11"},
    "platform": "onebot11",
    // ... прочие поля события
}
```

Адаптер автоматически поддерживает сопоставление `self_id → account_name`; `event.reply()` корректно маршрутизируется к исходному аккаунту без ручного указания.

## Интерфейс управления

```python
# Получение информации обо всех аккаунтах
accounts = onebot.accounts

# Проверка статуса подключения аккаунта
connection_status = {
    account_id: connection is not None and not connection.closed
    for account_id, connection in onebot.connections.items()
}

# Динамическое включение/отключение аккаунта (требует перезапуска адаптера)
onebot.accounts["test"].enabled = False
```

## Автоматическое сопоставление self_id

Адаптер автоматически строит сопоставление OneBot `self_id` (номер QQ) → `account_name` для обратной маршрутизации событий:

```python
# Выполняется автоматически внутри адаптера
# При получении события поле self.user_id заполняется bot_id
# Адаптер автоматически записывает: self_id("123456789") → account_name("main")

# Поэтому event.reply() автоматически находит правильный аккаунт для отправки
@message.on_message()
async def handler(event):
    await event.reply("Автоматически маршрутизировано к правильному аккаунту")
```
