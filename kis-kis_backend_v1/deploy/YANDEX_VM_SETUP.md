# Создание ВМ в Yandex Cloud (5–10 минут)

## 1. SSH-ключ (на вашем ПК, один раз)

PowerShell:

```powershell
ssh-keygen -t ed25519 -C "kis-kis-deploy"
# Enter → путь по умолчанию, passphrase по желанию

Get-Content $env:USERPROFILE\.ssh\id_ed25519.pub
```

Скопируйте **всю строку** `ssh-ed25519 AAAA...` — понадобится в шаге 4.

---

## 2. Консоль Yandex Cloud

1. Откройте [console.cloud.yandex.ru](https://console.cloud.yandex.ru)
2. Выберите **каталог** (folder) или создайте новый
3. **Compute Cloud** → **Виртуальные машины** → **Создать ВМ**

---

## 3. Параметры ВМ

| Параметр | Значение |
|----------|----------|
| Имя | `kis-kis-api` |
| Зона | `ru-central1-a` (любая ru-central1) |
| Образ | **Ubuntu 22.04 LTS** |
| Платформа | Intel Ice Lake |
| vCPU | **2** |
| RAM | **4 ГБ** |
| Диск | **20 ГБ**, SSD |
| Публичный IP | **Автоматически** |

---

## 4. Доступ

- **Логин**: `ubuntu`
- **SSH-ключ**: вставьте публичный ключ из шага 1
- **Группа безопасности** → создайте или отредактируйте:

| Направление | Порт | Источник | Зачем |
|-------------|------|----------|-------|
| Входящий | **22** | Ваш IP / `0.0.0.0/0` | SSH |
| Входящий | **8000** | `0.0.0.0/0` | API (HTTP MVP) |
| Исходящий | Все | `0.0.0.0/0` | GigaChat, Firebase |

> Для MVP без домена открываем **8000**. Позже добавите 80/443 для HTTPS.

---

## 5. Создать ВМ

Нажмите **Создать**. Подождите 1–2 минуты.

Скопируйте **публичный IPv4** (например `158.160.xx.xx`).

---

## 6. Проверка SSH

```powershell
ssh ubuntu@<PUBLIC_IP>
```

Должны попасть в shell Ubuntu. `exit` для выхода.

---

## 7. Деплой backend с вашего ПК

```powershell
cd c:\Users\Konstantin\Desktop\projects\kis-kis\kis-kis_backend_v1
.\deploy\deploy.ps1 -ServerIp "51.250.13.103"
```

Скрипт:
- установит Docker на ВМ
- загрузит backend + ваш `.env`
- запустит `docker compose`

---

## 8. Проверка API

```powershell
curl http://<PUBLIC_IP>:8000/health
curl http://<PUBLIC_IP>:8000/health/ready
```

Swagger: `http://<PUBLIC_IP>:8000/docs`

---

## 9. Сборка APK

```powershell
cd ..\kis-kis_app
.\scripts\build_demo_apk.ps1 -ApiUrl "http://51.250.13.103:8000"
```

Файл: `build\kis-kis-demo.apk` — отправьте тестировщикам.

---

## Troubleshooting

| Проблема | Решение |
|----------|---------|
| SSH timeout | Порт 22 в security group, верный IP |
| curl timeout на :8000 | Порт 8000 в security group |
| deploy.ps1 fails on tar | Установите Git for Windows (включает tar) |
| Firebase 401 | `.env` на сервере = тот же Firebase проект |
| GigaChat error | Проверьте credentials, на сервере нужен исходящий интернет |
