# Kis-Kis Backend

Бэкенд для приложения «Kis-Kis» — образовательный чат-помощник с анимированным аватаром для детей.

## 📋 Требования

- Python 3.12+
- Docker и Docker Compose
- uv (менеджер пакетов)

## 🚀 Быстрый старт

### 1. Клонирование и установка зависимостей

```bash
# Клонируйте репозиторий
git clone <your-repo-url>
cd kis-kis_backend_v1

# Установите uv (если не установлен)
pip install uv

# Установите зависимости
uv sync
```

### 2. Настройка переменных окружения

```bash
# Скопируйте шаблон и заполните своими значениями
cp .env.example .env

Отредактируйте .env, указав:

 - DB_USER, DB_PASSWORD, DB_NAME — для PostgreSQL

 - GIGACHAT_CLIENT_ID, GIGACHAT_CLIENT_SECRET — из Сбер Developer Studio

 - GIGACHAT_SCOPE, GIGACHAT_VERIFY_SSL_CERTS - настройки GigaChat API

 - FIREBASE_PROJECT_ID, FIREBASE_PRIVATE_KEY и др. - данные сервисного аккаунта Firebase

 - CHILD_TOKEN_SECRET — секрет для JWT-сессий ребёнка (минимум 32 символа)

 - CHILD_TOKEN_TTL_SECONDS, CHAT_RATE_LIMIT, FALLBACK_CACHE_TTL, FALLBACK_CACHE_MAX_SIZE
```

### 3. Запуск приложения

#### Перед запуском, чтобы все работало корректно, необходимо указать реальные crendentials для Gigachat, а также настроить Firebase Admin:
  - Cоздать новый Firebase project, 
  - Настроить Authentication:

      В разделе Authentication -> Get started. Включить "Email/Password" как провайдера для входа.
  - Зайти в Project settings -> Service accounts. Выбрать Python и нажать Generate new private key. В этом JSONе находятся crendentials для Firebase, которые необходимо внести в .env. 

```bash
# Запустить все сервисы
docker compose up -d

# Остановить все сервисы
docker compose down

# Остановить и удалить данные БД
docker compose down -v

# Посмотреть логи
docker compose logs -f

# Пересобрать и запустить
docker compose up -d --build
```

#### После того, как все контейнеры подняты, можно переходить к работе с сервисом (я пока руками тестировал все через Swagger). Для проверки функционала через Swagger необходимо:
  - На вкладке Authentication в Firebase Console создать нового пользователя (для примера пара email/pass: test@example.com / test123456)
  - На вкладке Project Overviev добавить новое web приложение, после его создания, во вкладке созданного приложения появится окно с конфигурацией, в этой конфигурации понадобится поле apiKey

После этого можем отправить запрос, куда вместо YOUR_API_KEY подставляем свой apiKey:
```bash
curl -X POST 'https://identitytoolkit.googleapis.com/v1/accounts:signInWithPassword?key=YOUR_API_KEY' \
  -H 'Content-Type: application/json' \
  -d '{
    "email": "test@example.com",
    "password": "test123456",
    "returnSecureToken": true
  }'
```

#### Полученный токен всталяем в поле авторизации Swagger. После этого необходимо дернуть ручку GET /api/v1/auth/me для добавления пользователя в базу данных.

#### Последним шагом создаем ребенка POST /api/v1/parents/children:
```json
{
  "name": "Анна",
  "grade": 5,
  "avatar_type": "fox"
}
```

#### Для общения с Gigachat используй send_message (send_message_stream пока не нужен, это на будущее), в поля запроса установи id ребенка, созданного ранее, а также установи session_id в null

### 4. Проверка работоспособности

```bash
# Быстрая проверка через curl
curl http://localhost:8000/health

# Ожидаемый ответ
{"status":"ok"}

# Открыть Swagger документацию
http://localhost:8000/docs
```

# 🔌 API Эндпоинты

## Аутентификация (`/api/v1/auth`)

| Метод | Эндпоинт       | Описание                                             |
| ----- | -------------- | ---------------------------------------------------- |
| `GET` | `/auth/me`     | Получить или создать пользователя по Firebase токену |
| `GET` | `/auth/verify` | Проверить валидность Firebase токена                 |

---

## Родители (`/api/v1/parents`)

| Метод    | Эндпоинт                       | Описание                               |
| -------- | ------------------------------ | -------------------------------------- |
| `POST`   | `/parents/children`            | Создать профиль ребёнка                |
| `GET`    | `/parents/children`            | Получить список всех детей             |
| `GET`    | `/parents/children/{child_id}` | Получить данные конкретного ребёнка    |
| `PATCH`  | `/parents/children/{child_id}` | Обновить данные ребёнка                |
| `DELETE` | `/parents/children/{child_id}` | Удалить ребёнка и все связанные данные |
| `POST`   | `/parents/children/{child_id}/token` | Выдать JWT для детского приложения |
| `POST`   | `/parents/children/{child_id}/token/revoke` | Отозвать все ранее выданные JWT ребёнка |

---

## Детская сессия (child token)

Родитель с Firebase-токеном запрашивает короткоживущий JWT для конкретного `child_id`. Детское приложение использует его вместо родительского токена на эндпоинтах `/api/v1/chat/*`.

```bash
# Родитель выдаёт токен ребёнку
curl -X POST "http://localhost:8000/api/v1/parents/children/{child_id}/token" \
  -H "Authorization: Bearer PARENT_FIREBASE_TOKEN"

# Родитель отзывает все ранее выданные токены ребёнка
curl -X POST "http://localhost:8000/api/v1/parents/children/{child_id}/token/revoke" \
  -H "Authorization: Bearer PARENT_FIREBASE_TOKEN"

# Ребёнок отправляет сообщение
curl -X POST "http://localhost:8000/api/v1/chat/messages" \
  -H "Authorization: Bearer CHILD_JWT" \
  -H "Content-Type: application/json" \
  -d '{"child_id": "uuid-ребёнка", "message": "Привет!"}'
```

---

## Чат (`/api/v1/chat`)

| Метод    | Эндпоинт                                          | Описание                                    |
| -------- | ------------------------------------------------- | ------------------------------------------- |
| `POST`   | `/chat/sessions?child_id={child_id}`              | Создать новую чат-сессию                    |
| `GET`    | `/chat/sessions/{child_id}?limit=&offset=`        | Список сессий (пагинация)                   |
| `DELETE` | `/chat/sessions/{session_id}?child_id={child_id}` | Удалить сессию                              |
| `POST`   | `/chat/messages`                                  | Отправить сообщение и получить ответ от LLM |
| `POST`   | `/chat/messages/stream`                           | То же, ответ потоком (SSE)                  |
| `GET`    | `/chat/messages/{session_id}/{child_id}`          | История сообщений (пагинация)               |

### Пагинация

**Сессии:** `limit` (1–100, по умолчанию 20), `offset` (по умолчанию 0). В ответе: `has_more`.

**Сообщения:** `limit` (1–100, по умолчанию 50), `before_id` (UUID) — загрузить более старые сообщения.  
Первая страница — последние `limit` сообщений в хронологическом порядке.  
Для следующей страницы передайте `next_before_id` из ответа как `before_id`.

```bash
GET /api/v1/chat/messages/{session_id}/{child_id}?limit=30
GET /api/v1/chat/messages/{session_id}/{child_id}?limit=30&before_id={next_before_id}
```

### Стриминг (SSE)

```bash
curl -N -X POST "http://localhost:8000/api/v1/chat/messages/stream" \
  -H "Authorization: Bearer CHILD_JWT" \
  -H "Content-Type: application/json" \
  -d '{"child_id": "uuid", "message": "Привет!"}'
```

События `text/event-stream`, каждая строка `data: {json}`:

- чанки: `{"content": "текст", "done": false, "session_id": "..."}`
- финал: `{"done": true, "session_id": "...", "model_used": "gigachat", "tokens_used": 0}`

---

# 💬 Пример запроса к чату

```bash
curl -X POST "http://localhost:8000/api/v1/chat/messages" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_FIREBASE_TOKEN" \
  -d '{
    "child_id": "uuid-ребёнка",
    "message": "Как решить уравнение 2x + 5 = 15?",
    "session_id": null,
    "session_title": "Математика"
  }'
```

---

# 📦 Пример ответа

```json
{
 "reply": "Привет! Давай решим уравнение вместе...",
 "model_used": "gigachat",
 "session_id": "uuid-сессии",
 "tokens_used": 150,
 "processing_time_ms": 1234
}
```

---

# 🧪 Тестирование

## Запуск юнит-тестов

```bash
# Запустить все юнит-тесты
uv run pytest tests/unit/ -v

# Запустить тесты с отчётом покрытия
uv run pytest tests/unit/ -v --cov=app --cov-report=term-missing

# Запустить конкретный файл
uv run pytest tests/unit/test_schemas.py -v
```

---

## Запуск интеграционных тестов

```bash
# API-тесты (с моками БД и LLM) — рекомендуется перед каждым коммитом
uv run pytest tests/ -m "not db" -v

# Тесты с реальной PostgreSQL
docker compose up -d db
# Linux/macOS:
TEST_DATABASE_URL=postgresql+asyncpg://${DB_USER}:${DB_PASSWORD}@localhost:5432/${DB_NAME} uv run pytest tests/integration/db/ -v -m db
# Windows PowerShell (если localhost не работает — попробуйте 127.0.0.1):
$env:TEST_DATABASE_URL="postgresql+asyncpg://youruser:yourpassword@127.0.0.1:5432/kisdb"; uv run pytest tests/integration/db/ -v -m db

# Полный прогон (API + unit + db)
docker compose up -d db
uv run pytest tests/ -v
```

CI (GitHub Actions) запускает `not db` и отдельный job с PostgreSQL для `-m db`.

---

# 📁 Структура тестов

```text
tests/
├── unit/                      # Юнит-тесты (изолированные)
│   ├── test_schemas.py        # Проверка Pydantic схем
│   ├── test_repositories.py   # Проверка репозиториев (с моками)
│   └── test_services.py       # Проверка сервисов (с моками)
│
├── integration/               # Интеграционные тесты
│   ├── test_auth_api.py       # API аутентификации
│   ├── test_parents_api.py    # API тесты родителей
│   ├── test_chat_api.py       # API тесты чата
│   └── db/                    # Тесты с реальной PostgreSQL
│
└── mocks/                     # Тестовые данные и моки
    └── mock_data.py
```

## Структура базы данных

```mermaid
erDiagram
    users {
        uuid id PK "первичный ключ"
        varchar email "уникальный, индекс"
        varchar firebase_uid "уникальный, индекс"
        timestamp created_at "дата создания"
    }

    children {
        uuid id PK "первичный ключ"
        uuid parent_id FK "внешний ключ → users"
        varchar name "имя ребёнка"
        varchar avatar_type "тип аватара (fox/bear/owl)"
        int grade "класс (1-11)"
        timestamp created_at "дата создания"
    }

    chat_sessions {
        uuid id PK "первичный ключ"
        uuid child_id FK "внешний ключ → children"
        varchar title "название чата"
        varchar subject "предмет (математика/русский)"
        timestamp created_at "дата создания"
        timestamp updated_at "дата обновления"
        boolean is_active "активный чат"
    }

    messages {
        uuid id PK "первичный ключ"
        uuid chat_session_id FK "внешний ключ → chat_sessions"
        varchar role "user / assistant"
        text content "текст сообщения"
        varchar model_used "gigachat / local"
        int tokens_used "количество токенов"
        timestamp created_at "дата создания"
    }

    users ||--o{ children : "имеет"
    children ||--o{ chat_sessions : "создаёт"
    chat_sessions ||--o{ messages : "содержит"
```
