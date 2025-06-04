[English](README.md) | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-TW.md) | [日本語](README.ja.md) | [Русский](README.ru.md)

<div align="center">

<img src="https://raw.githubusercontent.com/ErisPulse/ErisPulse/main/.github/assets/ErisPulseLogo.png" width="180" alt="ErisPulse-OneBot11Adapter" />

# ErisPulse-OneBot11Adapter

**Адаптер ErisPulse OneBot 11 — совместим с любой реализацией протокола V11**

<p>
  <a href="https://github.com/ErisPulse/ErisPulse/blob/main/LICENSE"><img src="https://img.shields.io/badge/License-MIT-blue?style=for-the-badge" alt="License"></a>
  <img src="https://raw.githubusercontent.com/ErisPulse/.github/main/assets/badges/adapter.svg" alt="ErisPulse">
</p>

</div>

---

## Обзор
OneBotAdapter — **модуль адаптера протокола OneBot V11**, построенный на архитектуре [ErisPulse](https://github.com/ErisPulse/ErisPulse/). Предоставляет единую обработку событий, управление соединениями и поддерживает режимы работы Server и Connect.

---

### Примеры отправки сообщений (цепочечный стиль DSL)

#### Текстовое сообщение
```python
await onebot.Send.To("group", 123456).Text("Hello World!")
```

#### Сообщение-изображение
```python
await onebot.Send.To("user", 123456).Image("http://example.com/image.jpg")
```

#### Голосовое сообщение
```python
await onebot.Send.To("user", 123456).Voice("http://example.com/audio.mp3")
```

#### Видео-сообщение
```python
await onebot.Send.To("group", 123456).Video("http://example.com/video.mp4")
```

#### Сообщение-эмодзи
```python
await onebot.Send.To("user", 123456).Face(1)  # Отправить эмодзи с ID 1
```

#### @ сообщение
```python
await onebot.Send.To("group", 123456).At(789012, "Имя пользователя")
```

#### Сообщение «камень-ножницы-бумага»
```python
await onebot.Send.To("user", 123456).Rps()
```

#### Сообщение с кубиком
```python
await onebot.Send.To("user", 123456).Dice()
```

#### Сообщение-местоположение
```python
await onebot.Send.To("group", 123456).Location(39.9042, 116.4074, "Пекин", "Столица Китайской Народной Республики")
```

#### Поделиться музыкой
```python
await onebot.Send.To("user", 123456).Music(
    type="custom",
    url="https://music.163.com/#/song?id=123456",
    audio="https://music.163.com/song/media/outer/url?id=123456.mp3",
    title="Тестовая музыка",
    content="Тест ErisPulse",
    image="https://http.cat/200"
)
```

#### XML-сообщение
```python
xml_data = '''<?xml version='1.0' encoding='UTF-8' standalone='yes' ?>
<msg serviceID="1" templateID="1" action="web" brief="Тест XML" 
     sourceName="ErisPulse" url="https://github.com">
    <item layout="2">
        <picture cover="https://http.cat/200"/>
        <title>Тест XML-сообщения</title>
        <summary>Это сообщение в формате XML</summary>
    </item>
</msg>'''
await onebot.Send.To("user", 123456).Xml(xml_data)
```

#### JSON-сообщение
```python
json_data = '{"app":"com.tencent.miniapp","desc":"Тест ErisPulse","view":"notification","ver":"0.0.1","prompt":"[ErisPulse JSON-сообщение]","appID":"","sourceName":"ErisPulse","actionData":"{\"type\":\"jump\",\"url\":\"https://github.com\"}","content":"[\\"Тестовое JSON-сообщение ErisPulse\\"]","sourceUrl":"","meta":{"notification":{"appInfo.icon":10001,"appInfo.name":"ErisPulse","data":[{"title":"Тест JSON-сообщения","value":"Это сообщение в формате JSON"}],"title":"Уведомление ErisPulse","button":[{"name":"Подробнее"}],"emphasis_keyword":""}},"text":"","extra":""}'
await onebot.Send.To("user", 123456).Json(json_data)
```

#### Тычок (Poke)
```python
await onebot.Send.To("user", 123456).Poke("poke", 789012)
```

#### Отправка нативного CQ-сообщения
```python
await onebot.Send.To("user", 123456).Raw([
    {"type": "text", "data": {"text": "Привет"}},
    {"type": "image", "data": {"file": "http://example.com/image.png"}}
])
```

#### Отзыв сообщения
```python
await onebot.Send.To("group", 123456).Recall(123456789)
```

#### Редактирование сообщения
```python
await onebot.Send.To("user", 123456).Edit(123456789, "Отредактированное содержимое")
```

#### Пакетная отправка
```python
await onebot.Send.To("user", [123456, 789012, 345678]).Batch(["123456", "789012", "345678"], "Пакетное сообщение")
```

#### Управление группой: кик
```python
await onebot.Send.To("group", 123456).Kick(789012)
```

#### Управление группой: мут
```python
await onebot.Send.To("group", 123456).Ban(789012, duration=1800)  # Мут на 30 минут
await onebot.Send.To("group", 123456).Ban(789012, duration=0)     # Снять мут
```

#### Управление группой: мут всей группы
```python
await onebot.Send.To("group", 123456).WholeBan(enable=True)
```

#### Управление группой: назначить админа
```python
await onebot.Send.To("group", 123456).SetAdmin(789012, enable=True)
```

#### Управление группой: карточка участника
```python
await onebot.Send.To("group", 123456).SetCard(789012, "Новая карточка")
```

#### Управление группой: название группы
```python
await onebot.Send.To("group", 123456).SetGroupName("Новое название группы")
```

#### Управление группой: выход из группы
```python
await onebot.Send.To("group", 123456).Leave()
```

#### Управление группой: титул
```python
await onebot.Send.To("group", 123456).SetTitle(789012, "Эксклюзивный титул")
```

#### Управление группой: аватар группы
```python
await onebot.Send.To("group", 123456).SetPortrait("http://example.com/avatar.jpg")
```

#### Получить сообщение
```python
await onebot.Send.GetMsg(123456789)
```

#### Получить данные входа
```python
await onebot.Send.GetLoginInfo()
```

#### Получить список друзей
```python
await onebot.Send.GetFriendList()
```

#### Получить информацию о группе
```python
await onebot.Send.To("group", 123456).GetGroupInfo()
```

#### Получить список групп
```python
await onebot.Send.GetGroupList()
```

#### Получить информацию об участнике
```python
await onebot.Send.To("group", 123456).GetGroupMemberInfo(789012)
```

#### Получить список участников
```python
await onebot.Send.To("group", 123456).GetGroupMemberList()
```

#### Отправить файл
```python
await onebot.Send.To("user", 123456).File("http://example.com/file.pdf")
```

#### Лайк
```python
await onebot.Send.To("user", 123456).Like(789012, times=10)
```

---

## Обработка запросов

Запросы дружбы и групповые запросы (заявка/приглашение) преобразуются в стандартные события `request`: `detail_type` — `friend` / `group`, групповые запросы несут `sub_type` (`add` заявка / `invite` приглашение), а `request_id` — это `flag` OB11. Одобрение или отклонение через Request DSL:

```python
from ErisPulse.Core.Event import request

@request.on_request()
async def handle_request(event):
    if event.get_platform() == "onebot11":
        await onebot.Request(event.get("request_id")).accept()  # или .reject()
```

При получении события запроса адаптер сохраняет контекст `request_id → {тип запроса, подтип, номер группы, аккаунт}` (TTL 1 час, лимит 512 записей, очистка после успешной операции) и автоматически маршрутизирует эндпоинт: групповые запросы через `set_group_add_request`, запросы дружбы через `set_friend_add_request`. В мультиаккаунтном режиме без явного `Using()` запрос обрабатывается аккаунтом, на который пришло событие; при истёкшем/утерянном контексте откат к эндпоинту дружбы с выводом WARNING, либо можно переопределить явными параметрами:

```python
await onebot.Request(flag).accept(request_type="group", sub_type="invite", group_id=123456)
```

---

## Поддерживаемые типы сообщений и методы

| Метод | Параметры | Назначение |
|----------|----------|------|
| `.Text(text: str)` | Отправить текстовое сообщение | Базовый тип сообщения |
| `.Image(file: str/bytes)` | Отправить изображение (URL, Base64 или bytes) | Поддержка формата CQ |
| `.Voice(file: str/bytes)` | Отправить голосовое сообщение | Поддержка формата CQ |
| `.Video(file: str/bytes)` | Отправить видео-сообщение | Поддержка формата CQ |
| `.Face(id: Union[str, int])` | Отправить эмодзи | Эмодзи CQ-кода |
| `.At(user_id: Union[str, int], name: str = None)` | Отправить @ сообщение | Функция @ в группе |
| `.Rps()` | Отправить магический эмодзи «камень-ножницы-бумага» | Интерактивный эмодзи |
| `.Dice()` | Отправить магический эмодзи кубика | Интерактивный эмодзи |
| `.Shake()` | Отправить встряску окна (тычок) | Интерактивная функция |
| `.Location(lat: float, lon: float, title: str = "", content: str = "")` | Отправить местоположение | Поделиться местоположением |
| `.Music(type: str, ...)` | Отправить музыкальную ссылку | Поделиться музыкой |
| `.Reply(message_id: Union[str, int])` | Отправить ответ | Ответ на сообщение |
| `.Xml(data: str)` | Отправить XML-сообщение | Rich media сообщение |
| `.Json(data: str)` | Отправить JSON-сообщение | Rich media сообщение |
| `.Poke(type: str, id: Union[str, int] = None, name: str = None)` | Отправить тычок | Интерактивная функция |
| `.Raw(message_list: List[Dict])` | Отправить сырую структуру сообщения OneBot | Пользовательское содержимое |
| `.Recall(message_id: Union[str, int])` | Отозвать указанное сообщение | Управление сообщениями |
| `.Edit(message_id: Union[str, int], new_text: str)` | Редактировать сообщение (отзыв + повторная отправка) | Управление сообщениями |
| `.Batch(target_ids: List[str], text: str)` | Пакетная отправка сообщений | Массовая рассылка |
| `.File(file: Union[str, bytes], filename: str = "file.dat")` | Отправить файл | Передача файлов |
| `.Like(user_id: Union[str, int], times: int = 1)` | Отправить лайк другу | Интерактивная функция |
| `.Kick(user_id: Union[str, int], reject_add_request: bool = False)` | Удалить участника группы | Управление группой |
| `.Ban(user_id: Union[str, int], duration: int = 1800)` | Мут в группе | Управление группой |
| `.WholeBan(enable: bool = True)` | Мут всей группы | Управление группой |
| `.SetAdmin(user_id: Union[str, int], enable: bool = True)` | Назначить админа | Управление группой |
| `.SetCard(user_id: Union[str, int], card: str = "")` | Задать карточку участника | Управление группой |
| `.SetGroupName(name: str)` | Задать название группы | Управление группой |
| `.Leave(is_dismiss: bool = False)` | Выйти / распустить группу | Управление группой |
| `.SetTitle(user_id: Union[str, int], title: str = "")` | Задать титул в группе | Управление группой |
| `.SetPortrait(file: Union[str, bytes])` | Задать аватар группы | Управление группой |
| `.GetMsg(message_id: Union[str, int])` | Получить содержимое сообщения | API |
| `.GetForwardMsg(id: Union[str, int])` | Получить сообщение сводной пересылки | API |
| `.GetLoginInfo()` | Получить информацию об аккаунте входа | API |
| `.GetFriendList()` | Получить список друзей | API |
| `.GetGroupInfo()` | Получить информацию о группе (нужен To) | API |
| `.GetGroupList()` | Получить список групп | API |
| `.GetGroupMemberInfo(user_id: Union[str, int])` | Получить информацию об участнике (нужен To) | API |
| `.GetGroupMemberList()` | Получить список участников (нужен To) | API |

---

## Конфигурация

### Мультиаккаунтная конфигурация

Адаптер OneBot11 поддерживает мультиаккаунтную конфигурацию; каждый бот настраивается независимо:

```toml
# Основной аккаунт (режим Server, пассивно принимает соединения)
[OneBotAdapter.bots.main]
bot_id = "123456789"           # Номер QQ бота (обязательно)
mode = "server"                # server или client
server_path = "/onebot"        # Путь WebSocket
token = "your_token_here"      # Token аутентификации
enabled = true

# Резервный аккаунт (режим Client, активно подключается)
[OneBotAdapter.bots.backup]
bot_id = "987654321"
mode = "client"
url = "ws://127.0.0.1:3002"   # WS-адрес для активного подключения
token = "backup_token_here"
enabled = true

# Тестовый аккаунт (отключён)
[OneBotAdapter.bots.test]
bot_id = "111111111"
mode = "client"
url = "ws://127.0.0.1:3003"
enabled = false
```

### Описание параметров

Каждый аккаунт независимо настраивает следующие параметры:

| Параметр | Тип | Обязательно | Описание |
|--------|------|------|------|
| `bot_id` | string | Да | Номер QQ бота |
| `mode` | string | Нет | Режим: "server" (пассивный) или "client" (активный), по умолчанию "server" |
| `token` | string | Нет | Token аутентификации (Server проверяет клиентов / Client отправляет заголовок auth) |
| `server_path` | string | Нет | Путь WebSocket в режиме Server, по умолчанию "/" |
| `url` | string | Нет | Адрес WebSocket для подключения в режиме Client, по умолчанию "ws://127.0.0.1:3001" |
| `enabled` | bool | Нет | Включён ли аккаунт, по умолчанию true |

---

## Формы вызова API

### Мультиаккаунтная отправка сообщений

```python
from ErisPulse.Core import adapter
onebot = adapter.get("onebot11")

# Указание бота по имени аккаунта
await onebot.Send.Using("main").To("group", 123456).Text("Сообщение с основного аккаунта")

# Указание бота по bot_id
await onebot.Send.Using("987654321").To("group", 123456).Text("Сообщение от резервного бота")

# Без указания используется первый включённый аккаунт
await onebot.Send.To("group", 123456).Text("Сообщение с аккаунта по умолчанию")
```

---

## Обработка событий

Рекомендуется прослушивание через декораторы стандартного модуля Event:

```python
from ErisPulse.Core.Event import message, notice, request

@message.on_message()
async def handle_message(event):
    if event.get_platform() == "onebot11":
        await event.reply(f"Сообщение получено: {event.get_text()}")

@notice.on_notice()
async def handle_notice(event):
    if event.get_platform() == "onebot11":
        if event.get("detail_type") == "group_member_increase":
            await event.reply(f"Добро пожаловать, новый участник!")

@request.on_friend_request()
async def handle_friend_request(event):
    await event.reply("Запрос дружбы получен")
```

Поддерживаемые типы событий: `message`, `notice`, `request`, `meta_event`.

---

## Режимы работы

### Мультиаккаунтные режимы работы

Адаптер OneBot11 поддерживает одновременную работу нескольких аккаунтов; каждый можно независимо настроить как Server или Client:

```python
from ErisPulse.Core import adapter
onebot = adapter.get("onebot11")

# Просмотр всех аккаунтов
for name, account in onebot.accounts.items():
    print(f"{name}: bot_id={account.bot_id}, mode={account.mode}, enabled={account.enabled}")
```

### Режим Server (прослушивание соединений как сервер)

- Запускает WebSocket-сервер, ожидающий подключения клиентов OneBot.
- Подходит для развёртывания нескольких bot-клиентов, подключающихся к одному серверу.
- Каждый Server-аккаунт регистрирует независимый путь маршрута WebSocket.

### Режим Client (активное подключение к OneBot)

- Активно подключается к любому серверу протокола OneBot V11.
- Лучше подходит для прямого подключения одного экземпляра бота.
- Поддерживает автоматическое переподключение.

---

## Примечания

1. В production включайте Token-аутентификацию для безопасности
2. Бинарное содержимое (изображения, голос и т.д.) принимает `str` (URL/путь) и `bytes`
3. Режим Server не требует публичного IP; режим Client требует доступности сервера OneBot
4. Каждый аккаунт режима Server регистрирует независимый путь маршрута WebSocket

---

## Ссылки

- [Основной репозиторий ErisPulse](https://github.com/ErisPulse/ErisPulse/)
- [Документация протокола OneBot V11](https://github.com/botuniverse/onebot-11)
- [Руководство разработчика модулей](https://github.com/ErisPulse/ErisPulse/tree/main/docs/DEVELOPMENT.md)
