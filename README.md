# Auto Parts API (Lab 5)

REST API для управления автозапчастями с системой аутентификации и авторизации на стеке **FastAPI + PostgreSQL + SQLAlchemy + Alembic**.

Реализовано в рамках лабораторных работ №3 и №5:
- JWT аутентификация (Access + Refresh токены)
- OAuth 2.0 вход через Yandex ID
- HttpOnly cookies для безопасной передачи токенов
- Хеширование паролей с уникальной солью (bcrypt)
- Защита эндпоинтов через Middleware
- Проверка владения ресурсами
- Redis кеширование списков/элементов и профиля пользователя
- Хранение JTI Access токена в Redis (мгновенный logout)

---

## 📋 Требования

- Python 3.10+
- PostgreSQL 16+
- Redis 7+ (с паролем)
- Docker и Docker Compose

---

## 🚀 Быстрый старт

### 1. Настройка переменных окружения

Скопируйте `.env.example` в `.env`:

```bash
cp .env.example .env
```

Для работы OAuth через Yandex ID необходимо зарегистрировать приложение в [консоли разработчика Yandex](https://oauth.yandex.ru/) и получить `CLIENT_ID` и `CLIENT_SECRET`.

### 2. Запуск через Docker

```bash
docker-compose up -d --build
```

API будет доступно на: **http://localhost:4205**

### Изоляция от других лабораторных

- В `.env` задан `COMPOSE_PROJECT_NAME=auto_parts_lab5`, поэтому у ЛР5 свои контейнеры/сети/тома.
- Для ЛР5 используются отдельные host-порты:
  - `HOST_APP_PORT=4205`
  - `HOST_DB_PORT=5435`
  - `HOST_REDIS_PORT=6385`
- Это позволяет запускать ЛР3 и ЛР5 одновременно без конфликтов.

---

## 📖 API Endpoints

### Authentication

| Метод | Endpoint | Описание | Доступ |
|-------|----------|----------|--------|
| POST | `/auth/register` | Регистрация нового пользователя | Public |
| POST | `/auth/login` | Вход (установка cookies) | Public |
| POST | `/auth/refresh` | Обновление пары токенов | Public (требуется Refresh Cookie) |
| GET | `/auth/whoami` | Проверка статуса авторизации | Private |
| POST | `/auth/logout` | Завершение текущей сессии | Private |
| POST | `/auth/logout-all` | Завершение всех сессий | Private |
| GET | `/auth/oauth/yandex` | Инициация входа через Yandex | Public |
| GET | `/auth/oauth/yandex/callback` | Callback от Yandex | Public |

### Auto Parts (защищено авторизацией)

| Метод | Endpoint | Описание | Доступ |
|-------|----------|----------|--------|
| GET | `/api/v1/parts` | Получить список запчастей | Private |
| POST | `/api/v1/parts` | Создать запчасть | Private |
| GET | `/api/v1/parts/{id}` | Получить запчасть по ID | Private |
| PUT | `/api/v1/parts/{id}` | Полное обновление | Private (владелец) |
| PATCH | `/api/v1/parts/{id}` | Частичное обновление | Private (владелец) |
| DELETE | `/api/v1/parts/{id}` | Удалить (Soft Delete) | Private (владелец) |

---

## Redis и кеширование

- Ключи с префиксами:
  - `wp:parts:user:{userId}:list:page:{page}:limit:{limit}`
  - `wp:parts:user:{userId}:item:{partId}`
  - `wp:users:profile:{userId}`
  - `wp:auth:user:{userId}:access:{jti}`
- Для всех кеш-ключей используется TTL (`CACHE_TTL_DEFAULT`).
- При `POST/PUT/PATCH/DELETE /api/v1/parts` выполняется инвалидация кеша списка и элемента.
- При `POST /auth/logout` удаляется JTI Access токена из Redis и кеш профиля.
- Middleware после проверки подписи JWT дополнительно проверяет JTI в Redis.

### Переменные окружения Redis

```env
REDIS_HOST=redis
REDIS_PORT=6379
REDIS_PASSWORD=redis_secure_password_change_in_prod
REDIS_DB=0
CACHE_TTL_DEFAULT=300
```

### Проверка через Redis CLI

```bash
docker exec -it wp_labs_redis_lab5 redis-cli --pass $REDIS_PASSWORD
```

Полезные команды:

```bash
KEYS "wp:*"
GET "wp:parts:user:1:list:page:1:limit:10"
TTL "wp:parts:user:1:list:page:1:limit:10"
DEL "wp:users:profile:1"
UNLINK "wp:parts:user:1:list:*"
```

---

## 🧪 Тестирование

### Через Swagger UI

Откройте **http://localhost:4200/docs** для интерактивного тестирования API.

### Пример регистрации и входа

```bash
# Регистрация
curl -X POST http://localhost:4200/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "email": "test@example.com",
    "password": "SecurePass123",
    "phone": "+79991234567"
  }'

# Вход (токены устанавливаются в cookies)
curl -X POST http://localhost:4200/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "test@example.com",
    "password": "SecurePass123"
  }'

# Проверка статуса
curl http://localhost:4200/auth/whoami

# Создание запчасти (требуется авторизация)
curl -X POST http://localhost:4200/api/v1/parts \
  -H "Content-Type: application/json" \
  -H "Cookie: access_token=YOUR_TOKEN" \
  -d '{
    "name": "Тормозные колодки",
    "part_number": "BRK-001",
    "price": 1500,
    "description": "Передние"
  }'
```

---

## 🔐 Безопасность

### Пароли
- Хешируются с использованием bcrypt
- Уникальная соль для каждого пользователя
- Не хранятся в открытом виде

### Токены
- Access Token: 15 минут (короткое время жизни)
- Refresh Token: 7 дней (хранится в БД в хешированном виде)
- Передаются только через HttpOnly cookies
- Отзыв токенов через logout/logout-all

### OAuth 2.0
- Реализован поток Authorization Code Grant
- Проверка state параметра (защита от CSRF)
- Поддержка Yandex ID

---

## 📁 Структура проекта

```
auto_parts_api/
├── app/
│   ├── controllers/      # Контроллеры (роутеры)
│   │   ├── auth_controller.py
│   │   └── part_controller.py
│   ├── models/           # SQLAlchemy модели
│   │   ├── user.py
│   │   ├── refresh_token.py
│   │   └── part.py
│   ├── schemas/          # Pydantic схемы (DTO)
│   │   ├── auth.py
│   │   └── part.py
│   ├── services/         # Бизнес-логика
│   │   ├── auth_service.py
│   │   ├── oauth_service.py
│   │   └── part_service.py
│   ├── middleware/       # Middleware
│   │   └── auth.py
│   ├── utils/            # Утилиты
│   │   ├── security.py   # Хеширование
│   │   └── jwt.py        # JWT токены
│   ├── config.py         # Конфигурация
│   ├── database.py       # Подключение к БД
│   └── main.py           # Точка входа
├── alembic/              # Миграции БД
├── .env                  # Переменные окружения
├── .env.example          # Пример .env
├── docker-compose.yml    # Docker конфигурация
├── requirements.txt      # Зависимости
└── README.md
```

---

## 🐳 Docker

### Запуск
```bash
docker-compose up -d
```

### Остановка
```bash
docker-compose down
```

### Просмотр логов
```bash
docker-compose logs -f app
docker-compose logs -f postgres
```

### Пересборка
```bash
docker-compose up -d --build
```

---

## 📝 Особенности реализации

- **Модульная архитектура** — разделение на Controller, Service, Model, Cache
- **Soft Delete** — записи помечаются `deleted_at` вместо удаления
- **Пагинация** — поддержка `page` и `limit` параметров
- **Валидация** — Pydantic схемы для всех запросов
- **Миграции** — Alembic для управления схемой БД
- **Асинхронность** — asyncio + asyncpg
- **Проверка владения** — пользователи могут редактировать только свои запчасти

---

## 👤 Автор

Студент: Гридин Дмитрий
Группа: 090304-РПИб-023

---

## 📄 Лицензия

Учебный проект для лабораторной работы.
