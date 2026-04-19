# LogiTrack Backend

Production-ready backend для логистического маркетплейса **LogiTrack (Uzbekistan)** на стеке:
- Django + Django REST Framework
- Django Channels (WebSocket)
- PostgreSQL
- Redis (channel layer)
- JWT (SimpleJWT)

---

## Возможности

- Ролевая модель пользователей: `supplier`, `buyer`, `driver`, `admin`
- Кастомный `User` + `Profile`
- Грузовая биржа (`Cargo`) с фильтрами и поиском
- Заказы (`Order`) с жизненным циклом:
  - `pending -> accepted -> in_transit -> delivered -> cancelled`
- Трекинг водителя (GPS), история и буфер оффлайн-точек
- Реалтайм WebSocket:
  - `order_tracking_{order_id}` для GPS
  - `order_chat_{order_id}` для чата
- Чат по заказу (`ChatRoom`, `Message`)
- Уведомления по событиям заказа и сообщениям
- Escrow-логика с комиссией платформы
- QR-код на заказ
- Генерация waybill PDF
- Двусторонний рейтинг (`Rating`)
- Автоподбор водителя (базовый)
- Smart pricing (маршрут + вес)
- Geofence-алерт при приближении к точке доставки
- Multi-stop маршрут (`OrderStop`)
- B2B API key auth
- Структура для мультиязычности `uz/ru/en`
- ONE ID OAuth2-ready архитектура (stubs)
- Админ API: пользователи, апрув водителей, мониторинг заказов, live tracking, analytics

---

## Структура проекта

```text
logisticks/
  apps/
    core/
    users/
    cargo/
    orders/
    tracking/
    chat/
    notifications/
    payments/
    documents/
  config/
    settings/
      base.py
      development.py
      production.py
  manage.py
  requirements.txt
```

---

## Установка

### 1) Подготовка окружения

```powershell
cd C:\Users\User\Desktop\logisticks
python -m venv venv
.\venv\Scripts\activate
pip install -r requirements.txt
```

### 2) Миграции

```powershell
py manage.py migrate
```

### 3) Создать суперпользователя

```powershell
py manage.py createsuperuser
```

### 4) Запуск (dev)

```powershell
py manage.py runserver
```

API будет доступен на `http://127.0.0.1:8000/api/`.

---

## Конфигурация окружения

### Development (по умолчанию)

`manage.py` использует `config.settings.development`.

В dev-режиме по умолчанию используется **SQLite**, чтобы локально запускаться без PostgreSQL.

Переменные:
- `USE_POSTGRES=1` — использовать PostgreSQL в dev
- `USE_SQLITE=1` — принудительно использовать SQLite
- `CHANNEL_LAYER_INMEMORY=1` — in-memory channel layer (без Redis)

### Production

Для production используйте `config.settings.production`.

Минимальные переменные:
- `DJANGO_SETTINGS_MODULE=config.settings.production`
- `DJANGO_SECRET_KEY=...`
- `DJANGO_ALLOWED_HOSTS=api.example.com,example.com`
- `CORS_ALLOWED_ORIGINS=https://app.example.com`
- `POSTGRES_DB=logitrack`
- `POSTGRES_USER=logitrack`
- `POSTGRES_PASSWORD=...`
- `POSTGRES_HOST=...`
- `POSTGRES_PORT=5432`
- `REDIS_URL=redis://127.0.0.1:6379/0`

Дополнительные бизнес-параметры:
- `LOGITRACK_COMMISSION_PERCENT=10`
- `LOGITRACK_GEOFENCE_KM=2`
- `LOGITRACK_PRICING_BASE=50000`
- `LOGITRACK_PRICING_PER_KM=8000`
- `LOGITRACK_PRICING_PER_KG=500`

ONE ID placeholders:
- `ONE_ID_AUTH_URL`
- `ONE_ID_TOKEN_URL`
- `ONE_ID_CLIENT_ID`
- `ONE_ID_CLIENT_SECRET`
- `ONE_ID_REDIRECT_URI`

---

## Аутентификация

### JWT

1. Получить токен:
```http
POST /api/login/
```

2. Передавать:
```http
Authorization: Bearer <access_token>
```

3. Обновить токен:
```http
POST /api/token/refresh/
```

### B2B API Key

Поддерживается:
- `Authorization: Api-Key <secret>`
- `X-Api-Key: <secret>`

API key хранится в хеше (`ApiKey.key_hash`), сырой ключ показывается только при генерации.

---

## Роли и доступ

- `supplier`:
  - создаёт грузы (`POST /api/cargo/`)
  - участвует в заказах как поставщик
- `buyer`:
  - создаёт заказы (`POST /api/order/`)
- `driver`:
  - создаёт/управляет своими грузовиками (`/api/truck/`)
  - принимает заказ (`/api/order/accept/`)
  - отправляет GPS (`/api/location/update/`)
  - переводит заказ в `in_transit` и `delivered`
- `admin`:
  - админ-эндпоинты (`/api/admin/...`)

Ограничения:
- водитель может обновлять геопозицию только для своего назначенного заказа
- пользователь получает доступ только к своим заказам (buyer/supplier/driver/admin)

---

## REST API

Базовый префикс: `/api/`

### Auth / Profile

- `POST /api/register/`
- `POST /api/login/`
- `POST /api/token/refresh/`
- `GET /api/profile/`
- `PATCH /api/profile/`

### Cargo

- `GET /api/cargo/`
- `POST /api/cargo/`
- `GET /api/cargo/{id}/`

Фильтры `GET /api/cargo/`:
- `cargo_type`, `status`
- `min_price`, `max_price`
- `min_weight`, `max_weight`
- `pickup_lat_min`, `pickup_lat_max`
- `pickup_lng_min`, `pickup_lng_max`
- `search=<text>`
- `ordering=created_at|price_uzs|weight_kg` (с `-` для DESC)

### Orders

- `GET /api/order/`
- `POST /api/order/`
- `GET /api/order/{id}/`
- `PATCH /api/order/{id}/`
- `POST /api/order/accept/`
- `POST /api/order/reject/`
- `POST /api/order/start/`
- `POST /api/order/deliver/`

### Trucks / Tracking

- `GET /api/truck/`
- `POST /api/truck/`
- `POST /api/location/update/`
- `GET /api/location/{order_id}/`

### Chat

- `POST /api/chat/send/`
- `GET /api/chat/{order_id}/`

### Notifications / Ratings / Escrow

- `GET /api/notifications/`
- `POST /api/notifications/{id}/read/`
- `POST /api/ratings/`
- `GET /api/escrow/{order_id}/`

### Admin API

- `GET /api/admin/users/`
- `POST /api/admin/drivers/{id}/approve/`
- `GET /api/admin/orders/`
- `GET /api/admin/tracking/live/`
- `GET /api/admin/analytics/`

### ONE ID OAuth2 (готовые точки интеграции)

- `GET /api/oauth/oneid/start/`
- `GET /api/oauth/oneid/callback/`

---

## WebSocket API

JWT передаётся query-параметром `token`:

```text
ws://127.0.0.1:8000/ws/track/<order_id>/?token=<access_jwt>
ws://127.0.0.1:8000/ws/chat/<order_id>/?token=<access_jwt>
```

### Tracking channel

- room/group: `order_tracking_<order_id>`
- новые GPS-точки транслируются из `POST /api/location/update/`
- добавлен throttle (около 7 сек между ws broadcast для order)

Сообщение:
```json
{
  "type": "gps",
  "lat": 41.3111,
  "lng": 69.2797,
  "ts": "2026-04-19T12:34:56.000000+00:00"
}
```

### Chat channel

- room/group: `order_chat_<order_id>`
- после подключения отдаётся `history`
- клиент может отправить:
```json
{"type":"message","body":"Assalomu alaykum"}
```

---

## Бизнес-логика

### Smart pricing

`apps/orders/services/pricing.py`:
- формула: `base + distance_km * per_km + weight_kg * per_kg`
- distance: haversine

### Auto-driver matching

`apps/orders/services/matching.py`:
- выбирает approved driver с активным truck и достаточной грузоподъёмностью
- при наличии трекинга учитывает близость к pickup

### Escrow

`apps/payments/services.py`:
- при подтверждении заказа создаётся escrow (`held`)
- при `delivered` escrow переводится в `released`
- комиссия платформы и net для supplier считаются автоматически

### Документы и QR

- QR заказа: `apps/documents/services/qr.py`
- Waybill PDF: `apps/documents/services/waybill.py`

### Notifications

Триггеры:
- order created
- order accepted
- driver assigned
- shipment started
- delivered
- new message
- geofence alert

---

## Примеры запросов

### Регистрация

```bash
curl -X POST http://127.0.0.1:8000/api/register/ \
  -H "Content-Type: application/json" \
  -d '{
    "email":"buyer@example.com",
    "username":"buyer1",
    "password":"StrongPass123",
    "role":"buyer",
    "phone":"+998901112233"
  }'
```

### Логин

```bash
curl -X POST http://127.0.0.1:8000/api/login/ \
  -H "Content-Type: application/json" \
  -d '{"email":"buyer@example.com","password":"StrongPass123"}'
```

### Создать cargo (supplier)

```bash
curl -X POST http://127.0.0.1:8000/api/cargo/ \
  -H "Authorization: Bearer <TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{
    "title":"Textile shipment",
    "description":"From Tashkent to Samarkand",
    "cargo_type":"general",
    "weight_kg":"1200.00",
    "volume_m3":"10.5",
    "price_uzs":1500000,
    "pickup_address":"Tashkent",
    "pickup_lat":"41.311100",
    "pickup_lng":"69.279700",
    "delivery_address":"Samarkand",
    "delivery_lat":"39.654200",
    "delivery_lng":"66.959700",
    "status":"open"
  }'
```

### Обновить GPS (driver)

```bash
curl -X POST http://127.0.0.1:8000/api/location/update/ \
  -H "Authorization: Bearer <TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{
    "order_id": 1,
    "lat": 40.1234,
    "lng": 67.5678
  }'
```

---

## Запуск через ASGI (WebSocket + HTTP)

```powershell
daphne -b 0.0.0.0 -p 8000 config.asgi:application
```

---

## Проверки и качество

```powershell
py manage.py check
py manage.py makemigrations
py manage.py migrate
```

---

## Частые проблемы

### `UnicodeDecodeError` при PostgreSQL (Windows)

Причина: невалидная кодировка в env-переменных DB (особенно `POSTGRES_PASSWORD`).

Решения:
1. Для локальной разработки используйте SQLite (по умолчанию уже включено в `development.py`).
2. Если нужен Postgres: задайте переменные в корректной UTF-8 кодировке.
3. Убедитесь, что `USE_POSTGRES=1` включается только когда Postgres реально доступен.

---

## Roadmap / TODO

- Подключить реальный ONE ID flow (token exchange + profile link)
- Добавить Celery для асинхронных задач (уведомления, документы, аналитика)
- OpenAPI/Swagger схема
- Unit/integration tests
- CI/CD pipeline и docker-compose для prod-like окружения

---

## License

Internal / Proprietary (уточнить при публикации).
