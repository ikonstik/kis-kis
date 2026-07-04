# Деплой Kis-Kis Backend на Yandex Cloud

Инструкция для MVP-демо: VM + Docker + nginx + HTTPS.

## Архитектура

```
Интернет → nginx (443) → Docker app (127.0.0.1:8000) → PostgreSQL (внутренняя сеть)
```

APK приложения подключается к `https://api.ваш-домен.ru`.

---

## 1. Создайте VM в Yandex Cloud

1. [console.cloud.yandex.ru](https://console.cloud.yandex.ru) → **Compute Cloud** → **Виртуальные машины**
2. **Создать ВМ**:
   - Ubuntu 22.04 LTS
   - 2 vCPU, 4 GB RAM (минимум для MVP)
   - Диск 20 GB
   - Публичный IP
3. Security Group / firewall:
   - **22** (SSH) — только ваш IP
   - **80**, **443** — для всех (HTTP/HTTPS)

---

## 2. Подключитесь и установите Docker

```bash
ssh ubuntu@<PUBLIC_IP>

sudo apt update && sudo apt install -y git curl
curl -fsSL https://get.docker.com | sudo sh
sudo usermod -aG docker $USER
# перелогиньтесь
```

---

## 3. Загрузите проект на сервер

```bash
git clone <your-repo-url> kis-kis
cd kis-kis/kis-kis_backend_v1
```

Или скопируйте папку через `scp`.

---

## 4. Настройте `.env`

```bash
cp .env.example .env
nano .env
```

**Обязательно измените:**

```env
APP_ENV=production
DB_USER=kisuser
DB_PASSWORD=<сильный-пароль>
DB_NAME=kisdb

CHILD_TOKEN_SECRET=<случайная-строка-64-символа>

GIGACHAT_CLIENT_ID=...
GIGACHAT_CLIENT_SECRET=...
GIGACHAT_VERIFY_SSL_CERTS=True

FIREBASE_PROJECT_ID=...
FIREBASE_PRIVATE_KEY_ID=...
FIREBASE_PRIVATE_KEY="-----BEGIN PRIVATE KEY-----\n...\n-----END PRIVATE KEY-----\n"
FIREBASE_CLIENT_EMAIL=...
FIREBASE_CLIENT_ID=...
FIREBASE_STORAGE_BUCKET=...

ENABLE_API_DOCS=false
UVICORN_WORKERS=2
CORS_ORIGINS=*
```

Сгенерировать секрет:

```bash
openssl rand -hex 32
```

---

## 5. Запустите backend

```bash
docker compose -f docker-compose.prod.yml up -d --build
docker compose -f docker-compose.prod.yml logs -f
```

Проверка:

```bash
curl http://127.0.0.1:8000/health/ready
# {"status":"ok","database":"up"}
```

---

## 6. HTTPS с nginx + Let's Encrypt

```bash
sudo apt install -y nginx certbot python3-certbot-nginx
```

Скопируйте и отредактируйте `deploy/nginx.conf.example`:

```bash
sudo nano /etc/nginx/sites-available/kis-kis
# замените api.example.com на ваш домен
sudo ln -s /etc/nginx/sites-available/kis-kis /etc/nginx/sites-enabled/
sudo nginx -t
```

Получите сертификат:

```bash
sudo certbot --nginx -d api.ваш-домен.ru
```

Проверка снаружи:

```bash
curl https://api.ваш-домен.ru/health
```

---

## 7. DNS

В Yandex Cloud DNS или у регистратора:

```
api.ваш-домен.ru  A  <PUBLIC_IP_VM>
```

---

## 8. Managed PostgreSQL (опционально)

Вместо контейнера `db` можно использовать **Yandex Managed PostgreSQL**:

1. Создайте кластер PostgreSQL 16
2. В `.env` укажите хост кластера:

```env
DB_HOST=rc1a-xxxxx.mdb.yandexcloud.net
DB_PORT=6432
DB_USER=...
DB_PASSWORD=...
DB_NAME=kisdb
```

3. В `docker-compose.prod.yml` удалите сервис `db` и зависимость `depends_on`
4. Запускайте только `kis-kis_back`

---

## 9. Обновление

```bash
cd kis-kis/kis-kis_backend_v1
git pull
docker compose -f docker-compose.prod.yml up -d --build
```

---

## 10. Сборка APK с этим API

На вашем ПК (Windows):

```powershell
cd kis-kis_app
.\scripts\build_demo_apk.ps1 -ApiUrl "https://api.ваш-домен.ru"
```

APK: `build\app\outputs\flutter-apk\app-release.apk`

Отправьте тестировщикам через Telegram / email. На Android нужно разрешить установку из неизвестных источников.

---

## Чеклист перед демо

- [ ] `curl https://api.../health/ready` → database up
- [ ] Firebase credentials в `.env` совпадают с проектом приложения
- [ ] GigaChat credentials рабочие
- [ ] APK собран с правильным `API_BASE_URL`
- [ ] Родитель может зарегистрироваться и создать ребёнка
- [ ] Токен передаётся на второе устройство
- [ ] Ребёнок может чатить

---

## Troubleshooting

| Проблема | Решение |
|----------|---------|
| 502 от nginx | `docker compose -f docker-compose.prod.yml ps` — контейнер запущен? |
| Firebase 401 | Проверьте service account в `.env` |
| GigaChat ошибки | `GIGACHAT_VERIFY_SSL_CERTS=True`, проверьте credentials |
| APK не подключается | URL должен быть `https://`, не `http://` (без cleartext) |
| Миграции падают | `docker compose -f docker-compose.prod.yml logs kis-kis_back` |
