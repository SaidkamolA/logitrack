# LogiTrack API Reference

Единый файл со всеми API backend-сервиса LogiTrack.

Base URL:
- `http://127.0.0.1:8000`

API prefix:
- `/api/`

---

## 1) Authentication

### 1.1 Register
- **Method:** `POST`
- **URL:** `/api/register/`
- **Auth:** Public
- **Body:**
```json
{
  "email": "user@example.com",
  "username": "user1",
  "password": "StrongPass123",
  "phone": "+998901112233",
  "role": "buyer",
  "preferred_language": "uz",
  "profile": {
    "company_name": "ACME LLC",
    "tax_id": "123456789",
    "address": "Tashkent",
    "city": "Tashkent",
    "region": "Tashkent",
    "country": "UZ"
  }
}
```
- **Roles allowed in register:** `supplier`, `buyer`, `driver` (`admin` запрещен через public API)

### 1.2 Login (JWT)
- **Method:** `POST`
- **URL:** `/api/login/`
- **Auth:** Public
- **Body:**
```json
{
  "email": "user@example.com",
  "password": "StrongPass123"
}
```
- **Response:** `access`, `refresh`

### 1.3 Refresh token
- **Method:** `POST`
- **URL:** `/api/token/refresh/`
- **Auth:** Public
- **Body:**
```json
{
  "refresh": "<refresh_token>"
}
```

### 1.4 Profile
- **GET** `/api/profile/` — получить профиль текущего пользователя
- **PATCH** `/api/profile/` — обновить поля профиля
- **Auth:** `Bearer <access_token>`
- **Body (PATCH):**
```json
{
  "phone": "+998900000000",
  "preferred_language": "ru",
  "profile": {
    "company_name": "New Name",
    "city": "Samarkand"
  }
}
```

---

## 2) Cargo Marketplace

### 2.1 Cargo list / create
- **GET** `/api/cargo/` — список грузов
- **POST** `/api/cargo/` — создать груз (**role: supplier**)

**Auth:**
- GET: public
- POST: `Bearer`, роль `supplier`

**Body (POST):**
```json
{
  "title": "Textile shipment",
  "description": "From Tashkent to Bukhara",
  "cargo_type": "general",
  "weight_kg": "1200.00",
  "volume_m3": "10.5",
  "price_uzs": 1500000,
  "pickup_address": "Tashkent",
  "pickup_lat": "41.311100",
  "pickup_lng": "69.279700",
  "delivery_address": "Bukhara",
  "delivery_lat": "39.767000",
  "delivery_lng": "64.423000",
  "pickup_window_start": "2026-04-20T08:00:00Z",
  "pickup_window_end": "2026-04-20T18:00:00Z",
  "status": "open"
}
```

### 2.2 Cargo detail
- **Method:** `GET`
- **URL:** `/api/cargo/{id}/`
- **Auth:** Public

### 2.3 Cargo filters/query params
- `search=<text>`
- `cargo_type=<general|refrigerated|bulk|hazardous|oversized>`
- `status=<draft|open|assigned|closed>`
- `min_price`, `max_price`
- `min_weight`, `max_weight`
- `pickup_lat_min`, `pickup_lat_max`
- `pickup_lng_min`, `pickup_lng_max`
- `ordering=created_at|price_uzs|weight_kg` (добавить `-` для DESC)

---

## 3) Orders

### 3.1 Order list / create
- **GET** `/api/order/` — мои заказы (или все для admin; для driver + доступные pending)
- **POST** `/api/order/` — создать заказ (**role: buyer**)
- **Auth:** `Bearer`

**Body (POST):**
```json
{
  "cargo_id": 1,
  "notes": "Handle with care",
  "agreed_price_uzs": 1700000,
  "stops": [
    {
      "sequence": 0,
      "address": "Tashkent warehouse",
      "lat": "41.320000",
      "lng": "69.250000"
    },
    {
      "sequence": 1,
      "address": "Jizzakh point",
      "lat": "40.110000",
      "lng": "67.830000"
    },
    {
      "sequence": 2,
      "address": "Bukhara destination",
      "lat": "39.767000",
      "lng": "64.423000"
    }
  ]
}
```

### 3.2 Order detail / update
- **GET** `/api/order/{id}/`
- **PATCH** `/api/order/{id}/`
- **Auth:** `Bearer`, только участники заказа (buyer/supplier/driver/admin)

**Body (PATCH) пример:**
```json
{
  "notes": "Updated instructions",
  "status": "cancelled"
}
```

### 3.3 Accept order (driver)
- **Method:** `POST`
- **URL:** `/api/order/accept/`
- **Auth:** `Bearer`, роль `driver`, водитель должен быть approved
- **Body:**
```json
{
  "order_id": 10,
  "truck_id": 5
}
```

### 3.4 Reject/cancel order
- **Method:** `POST`
- **URL:** `/api/order/reject/`
- **Auth:** `Bearer`
- **Body:**
```json
{
  "order_id": 10
}
```
- **Поведение:** buyer/supplier/admin переводят заказ в `cancelled`

### 3.5 Start shipment
- **Method:** `POST`
- **URL:** `/api/order/start/`
- **Auth:** `Bearer`, роль `driver`, только назначенный водитель
- **Body:**
```json
{
  "order_id": 10
}
```
- **Эффект:** `status -> in_transit`, генерация waybill (PDF)

### 3.6 Deliver shipment
- **Method:** `POST`
- **URL:** `/api/order/deliver/`
- **Auth:** `Bearer`, роль `driver`, только назначенный водитель
- **Body:**
```json
{
  "order_id": 10
}
```
- **Эффект:** `status -> delivered`, release escrow

### 3.7 Order lifecycle
- `pending -> accepted -> in_transit -> delivered`
- `pending/accepted/in_transit -> cancelled` (по правилам доступа)

---

## 4) Trucks & Tracking

### 4.1 Truck list / create
- **GET** `/api/truck/` — мои trucks
- **POST** `/api/truck/` — создать truck
- **Auth:** `Bearer`, роль `driver`

**Body (POST):**
```json
{
  "plate_number": "01A123BC",
  "capacity_kg": "5000.00",
  "truck_type": "tent",
  "is_active": true
}
```

### 4.2 Update location (live/offline)
- **Method:** `POST`
- **URL:** `/api/location/update/`
- **Auth:** `Bearer`, роль `driver`, только для своего назначенного заказа

**Live point body:**
```json
{
  "order_id": 10,
  "lat": 40.1234,
  "lng": 67.5678,
  "accuracy_m": 5.2,
  "heading": 180.0,
  "speed_mps": 12.3,
  "recorded_at": "2026-04-19T12:34:56Z"
}
```

**Offline buffered body:**
```json
{
  "order_id": 10,
  "points": [
    { "lat": 40.1111, "lng": 67.5001, "recorded_at": "2026-04-19T12:20:00Z" },
    { "lat": 40.1212, "lng": 67.5101, "recorded_at": "2026-04-19T12:25:00Z" }
  ]
}
```

### 4.3 Location history
- **Method:** `GET`
- **URL:** `/api/location/{order_id}/`
- **Auth:** `Bearer`, только участники заказа

---

## 5) Chat

### 5.1 Send message (REST)
- **Method:** `POST`
- **URL:** `/api/chat/send/`
- **Auth:** `Bearer`, только участники заказа
- **Body:**
```json
{
  "order_id": 10,
  "body": "Driver reached checkpoint"
}
```

### 5.2 Get chat history (REST)
- **Method:** `GET`
- **URL:** `/api/chat/{order_id}/`
- **Auth:** `Bearer`, только участники заказа

---

## 6) Notifications

### 6.1 List notifications
- **Method:** `GET`
- **URL:** `/api/notifications/`
- **Auth:** `Bearer`

### 6.2 Mark notification read
- **Method:** `POST`
- **URL:** `/api/notifications/{id}/read/`
- **Auth:** `Bearer`

---

## 7) Ratings

### 7.1 Create/update rating
- **Method:** `POST`
- **URL:** `/api/ratings/`
- **Auth:** `Bearer`
- **Rules:**
  - заказ должен быть `delivered`
  - нельзя оценить себя
  - можно оценить только участника этого заказа

**Body:**
```json
{
  "order_id": 10,
  "to_user_id": 7,
  "score": 5,
  "comment": "Great cooperation"
}
```

---

## 8) Escrow

### 8.1 Get escrow by order
- **Method:** `GET`
- **URL:** `/api/escrow/{order_id}/`
- **Auth:** `Bearer`, только участники заказа

---

## 9) ONE ID OAuth2-ready endpoints

### 9.1 Start OAuth
- **Method:** `GET`
- **URL:** `/api/oauth/oneid/start/`
- **Auth:** `Bearer`

### 9.2 Callback
- **Method:** `GET`
- **URL:** `/api/oauth/oneid/callback/`
- **Auth:** Public

---

## 10) Admin API

Требуется `role=admin`.

### 10.1 Users list
- **GET** `/api/admin/users/`

### 10.2 Approve driver
- **POST** `/api/admin/drivers/{id}/approve/`

### 10.3 Orders monitor
- **GET** `/api/admin/orders/`

### 10.4 Live tracking (all active shipments)
- **GET** `/api/admin/tracking/live/`

### 10.5 Analytics
- **GET** `/api/admin/analytics/`
- **Response fields:**
  - `total_orders`
  - `active_shipments`
  - `completed_deliveries`

---

## 11) WebSocket API

JWT передаётся query string параметром `token`:
- `ws://127.0.0.1:8000/ws/track/{order_id}/?token=<access_jwt>`
- `ws://127.0.0.1:8000/ws/chat/{order_id}/?token=<access_jwt>`

### 11.1 Tracking WS
- **Channel:** `order_tracking_{order_id}`
- **Назначение:** live GPS broadcasting (обычно раз в 5–10 сек с throttle)
- **Incoming to client:**
```json
{
  "type": "gps",
  "lat": 41.3111,
  "lng": 69.2797,
  "ts": "2026-04-19T12:34:56.000000+00:00"
}
```

### 11.2 Chat WS
- **Channel:** `order_chat_{order_id}`
- **On connect:**
```json
{
  "type": "history",
  "messages": [
    {
      "id": 1,
      "sender_id": 5,
      "body": "Hello",
      "created_at": "2026-04-19T12:00:00+00:00"
    }
  ]
}
```
- **Send from client:**
```json
{
  "type": "message",
  "body": "Current status?"
}
```
- **Broadcast to clients:**
```json
{
  "type": "message",
  "id": 33,
  "sender_id": 7,
  "body": "On the way",
  "created_at": "2026-04-19T12:35:00+00:00"
}
```

---

## 12) Headers summary

### JWT
```http
Authorization: Bearer <access_token>
```

### API Key (B2B)
```http
Authorization: Api-Key <secret>
```
или
```http
X-Api-Key: <secret>
```

---

## 13) Status codes (common)

- `200 OK`
- `201 Created`
- `400 Bad Request`
- `401 Unauthorized`
- `403 Forbidden`
- `404 Not Found`

---

## 14) Quick endpoint checklist

- [x] `POST /api/register/`
- [x] `POST /api/login/`
- [x] `GET /api/profile/`
- [x] `POST/GET /api/cargo/`
- [x] `GET /api/cargo/{id}/`
- [x] `POST/GET /api/order/`
- [x] `PATCH /api/order/{id}/`
- [x] `POST /api/truck/`
- [x] `POST /api/order/accept/`
- [x] `POST /api/order/reject/`
- [x] `POST /api/location/update/`
- [x] `GET /api/location/{order_id}/`
- [x] `POST /api/chat/send/`
- [x] `GET /api/chat/{order_id}/`

