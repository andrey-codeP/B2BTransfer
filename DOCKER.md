# Docker и запуск B2BTransfers

Документ описывает запуск приложения, PostgreSQL и Redis через Docker
Compose.

## Требования

-   Docker Engine или Docker Desktop
-   Docker Compose v2 (`docker compose`)
-   Git

## Структура Docker-конфигурации

-   `Dockerfile` --- собирает образ FastAPI-приложения на
    `python:3.14-slim`.
-   `compose.yml` --- запускает API, PostgreSQL, Redis и отдельный сервис
    Alembic-миграций.
-   `compose.test.yml` --- запускает отдельные PostgreSQL и Redis для
    тестов.
-   `.dockerignore` --- исключает локальные окружения, секреты и
    временные файлы из build context.

## Настройка `.env`

Создай `.env` в корне проекта. Compose использует переменные
`POSTGRES_DB`, `POSTGRES_USER` и `POSTGRES_PASSWORD` для контейнера
PostgreSQL. Приложению также нужен `REDIS_URL`, который должен
обращаться к сервису `redis` по имени внутри Docker-сети.

Пример базовых переменных:

``` dotenv
POSTGRES_DB=b2btransfers
POSTGRES_USER=postgres
POSTGRES_PASSWORD=change_this_password
REDIS_URL=redis://redis:6379/0
```

Добавь в `.env` секрет JWT, алгоритм и настройки времени жизни
access/refresh-токенов с **точными именами переменных из
`app/config.py`**. Не используй приведённый пароль в реальном окружении.
Не коммить `.env` в Git.

## Запуск приложения

Из корневой директории проекта выполни:

``` bash
docker compose up --build
```

Compose выполнит следующую последовательность:

1.  Запустит PostgreSQL и Redis.
2.  Дождётся успешного healthcheck базы данных.
3.  Запустит сервис `migrations` и выполнит `alembic upgrade head`.
4.  После успешного завершения миграций запустит `backend`.

API будет доступно по адресу:

-   `http://localhost:8000`
-   Swagger UI: `http://localhost:8000/docs`
-   ReDoc: `http://localhost:8000/redoc`

Остановить контейнеры:

``` bash
docker compose down
```

Остановить контейнеры и удалить volume базы данных:

``` bash
docker compose down -v
```

**Внимание:** `down -v` удаляет сохранённые данные PostgreSQL. Используй
эту команду только если данные больше не нужны.

## Запуск тестов

Тестовая конфигурация поднимает PostgreSQL 17 на порту `5433` и Redis на
порту `6380`. В `tests/conftest.py` указаны адреса:

``` text
postgresql+asyncpg://test:test@127.0.0.1:5433/test
redis://localhost:6380
```

Сначала запусти тестовые сервисы:

``` bash
docker compose -f compose.test.yml up -d db-test redis-test
```

Убедись, что контейнеры прошли healthcheck:

``` bash
docker compose -f compose.test.yml ps
```

Установи зависимости в локальное виртуальное окружение и запусти тесты
из корня проекта:

``` bash
pytest
```

После завершения останови тестовые сервисы:

``` bash
docker compose -f compose.test.yml down
```

Чтобы также удалить данные тестовой БД:

``` bash
docker compose -f compose.test.yml down -v
```

Тесты подключаются к `127.0.0.1:5433` и `localhost:6380`, поэтому
приведённый способ предполагает запуск `pytest` на хост-машине. Если
запускать тесты из другого контейнера, адреса нужно изменить на имена
сервисов Docker-сети и внутренние порты `5432` / `6379`.

## Полезные команды

Посмотреть состояние сервисов:

``` bash
docker compose ps
```

Посмотреть логи API:

``` bash
docker compose logs -f backend
```

Посмотреть логи миграций:

``` bash
docker compose logs migrations
```

Пересобрать образы:

``` bash
docker compose build --no-cache
```

## Примечания по текущей конфигурации

-   PostgreSQL основного окружения хранит данные в именованном volume
    `pg_data`.
-   API и сервис миграций используют один Dockerfile.
-   Исходный код монтируется в контейнер `backend` через `.:/app`,
    поэтому конфигурация ориентирована на локальную разработку.
-   `.env` передаётся контейнерам через `env_file`, а также используется
    Compose для подстановки переменных PostgreSQL.
-   Тестовая БД и Redis отделены от основной и используют другие порты и
    имена.