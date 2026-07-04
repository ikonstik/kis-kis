# Сборка demo APK для тестирования

## Быстрый старт

1. Задеплойте backend (см. `../kis-kis_backend_v1/deploy/YANDEX_CLOUD.md`)
2. Соберите APK с URL вашего API:

```powershell
cd kis-kis_app
.\scripts\build_demo_apk.ps1 -ApiUrl "https://api.ваш-домен.ru"
```

3. Отправьте файл `build/kis-kis-demo.apk` тестировщикам

## Ручная сборка

```powershell
flutter build apk --release `
  --dart-define=APP_ENV=production `
  --dart-define=API_BASE_URL=https://api.ваш-домен.ru
```

APK: `build/app/outputs/flutter-apk/app-release.apk`

## Сценарий тестирования

1. **Родитель** — регистрация → добавить ребёнка → «Выдать токен» → скопировать токен
2. **Ребёнок** (второе устройство) — «Я ребёнок» → вставить токен → чат
3. **Родитель** — «История сообщений»

## HTTP без HTTPS (только для внутреннего теста)

1. Откройте `android/app/src/main/res/xml/network_security_config.xml`
2. Раскомментируйте `domain-config` и укажите IP сервера
3. Соберите APK с `http://IP:8000`

**Для демо рекомендуется HTTPS** (nginx + Let's Encrypt на Yandex Cloud).

## Установка APK на Android

Настройки → Безопасность → Установка из неизвестных источников (для файлового менеджера / Telegram).

## Версия на экране

В тестовых сборках (`APP_ENV=production` с `--dart-define`) на welcome-экране показывается URL API — удобно проверить, что APK подключён к правильному серверу.
