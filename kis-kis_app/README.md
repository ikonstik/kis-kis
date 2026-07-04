# Kis-Kis App

Flutter-приложение для iOS, Android и Web — клиент к [kis-kis_backend_v1](../kis-kis_backend_v1).

## Возможности

- **Родитель:** регистрация/вход через Firebase, управление профилями детей, выдача JWT-токена для входа ребёнка, просмотр истории чатов
- **Ребёнок:** вход по токену от родителя, чат с LLM (GigaChat через бэкенд), анимированный аватар (Rive + fallback-эмодзи)
- **Стриминг ответов** через SSE (`/chat/messages/stream`)

## Быстрый старт

### 1. Запустите бэкенд

```bash
cd ../kis-kis_backend_v1
docker compose up -d
```

API: `http://localhost:8000`, Swagger: `http://localhost:8000/docs`

### 2. Настройте Firebase

1. Создайте проект в [Firebase Console](https://console.firebase.google.com/)
2. Включите **Authentication → Email/Password**
3. Добавьте приложения (Web, Android, iOS)
4. Выполните FlutterFire CLI:

```bash
cd kis-kis_app
dart pub global activate flutterfire_cli
flutterfire configure
```

Это заменит `lib/config/firebase_options.dart` реальными ключами.

### 3. Установите зависимости и запустите

```bash
flutter pub get
flutter run
```

Для указания URL бэкенда (например, на реальном устройстве в локальной сети):

```bash
flutter run --dart-define=API_BASE_URL=http://192.168.1.10:8000
```

По умолчанию:
- **Web / iOS:** `http://localhost:8000`
- **Android-эмулятор:** `http://10.0.2.2:8000`

### 4. Rive-аватар (опционально)

Положите файл анимации в `assets/rive/cat_avatar.riv` со state machine `State Machine 1` и триггерами `think`, `talk`, `happy`. Без файла приложение показывает анимированный emoji-аватар.

## Сценарий использования

1. Родитель регистрируется → добавляет ребёнка (имя, класс, тип аватара)
2. На экране ребёнка родитель нажимает **«Выдать токен для входа»** и передаёт токен ребёнку
3. Ребёнок на своём устройстве: **«Я ребёнок»** → вставляет токен → общается с помощником
4. Родитель может открыть **«История сообщений»** и просмотреть переписку

## Структура проекта

```
lib/
├── config/          # API URL, Firebase options
├── models/          # DTO
├── services/        # HTTP-клиент, auth, chat, parent
├── providers/       # Riverpod state
├── screens/         # UI: auth, parent, child
├── widgets/         # CatAvatar, ChatBubble
├── router/          # GoRouter + redirect по роли
└── theme/
```

## Стек

- Flutter 3.44+, Dart 3.12+
- `firebase_auth`, `flutter_riverpod`, `go_router`, `http`, `rive`, `flutter_secure_storage`

## Тесты

```bash
flutter test
```
