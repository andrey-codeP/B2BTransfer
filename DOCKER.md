# Docker и запуск B2BTransfers

Документ описывает запуск приложения и тестовой PostgreSQL через Docker
Compose.

## Требования

-   Docker Engine или Docker Desktop
-   Docker Compose v2 (`docker compose`)
-   Git

## Структура Docker-конфигурации

-   `Dockerfile` --- собирает образ FastAPI-приложения на
    `python:3.14-slim`.
-   `compose.yml` --- запускает API, PostgreSQL и отдельный сервис
    Alembic-миграций.
-   `compose.test.yml` --- запускает отдельную PostgreSQL для тестов.
-   `.dockerignore` --- исключает локальные окружения, секреты и
    временные файлы из build context.

## Важные проверки перед первым запуском

Перед сборкой проверь следующие моменты:

1.  **Кодировка зависимостей.** `requirements.txt` должен быть сохранён
    в UTF-8. В текущем переданном файле обнаружена UTF-16-кодировка.
    Пересохрани его в UTF-8, иначе `pip install -r requirements.txt`
    может не прочитать список зависимостей.

2.  **`pywin32`.** В Linux-образе `python:3.14-slim` эта
    Windows-зависимость не нужна. Удали её, если проект от неё не
    зависит, либо укажи платформенный маркер:

    ``` text
    pywin32==312; sys_platform == "win32"
    ```

3.  **Миграция refresh-токенов.** В переданной начальной
    Alembic-миграции создаются таблицы `users`, `wallets`, `transfers` и
    `history_transfers`, но не `refresh_tokens`. Если в репозитории нет
    более новой миграции, создай её до запуска приложения:

    ``` bash
    alembic revision --autogenerate -m "add refresh tokens"
    alembic upgrade head
    ```

    Перед генерацией проверь, что модель `RefreshToken` импортируется в
    `alembic/env.py` и входит в `Base.metadata`. Сгенерированную
    миграцию обязательно проверь вручную.

## Настройка `.env`

Создай `.env` в корне проекта. Compose использует переменные
`POSTGRES_DB`, `POSTGRES_USER` и `POSTGRES_PASSWORD` для контейнера
PostgreSQL. Приложению также нужен `POSTGRES_URL`, который должен
обращаться к сервису `db` по имени внутри Docker-сети, а не к
`localhost`.

Пример базовых переменных:

``` dotenv
POSTGRES_DB=b2btransfers
POSTGRES_USER=postgres
POSTGRES_PASSWORD=change_this_password
POSTGRES_URL=postgresql+asyncpg://postgres:change_this_password@db:5432/b2btransfers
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

1.  Запустит PostgreSQL.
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

Тестовая конфигурация поднимает PostgreSQL 17 и публикует порт `5433` на
хост-машину. В `tests/conftest.py` указан адрес:

``` text
postgresql+asyncpg://test:test@127.0.0.1:5433/test
```

Сначала запусти тестовую БД:

``` bash
docker compose -f compose.test.yml up -d db-test
```

Убедись, что контейнер прошёл healthcheck:

``` bash
docker compose -f compose.test.yml ps
```

Установи зависимости в локальное виртуальное окружение и запусти тесты
из корня проекта:

``` bash
pytest
```

После завершения останови тестовую БД:

``` bash
docker compose -f compose.test.yml down
```

Чтобы также удалить данные тестовой БД:

``` bash
docker compose -f compose.test.yml down -v
```

Тесты подключаются к `127.0.0.1:5433`, поэтому приведённый способ
предполагает запуск `pytest` на хост-машине. Если запускать тесты из
другого контейнера, адрес БД нужно изменить на имя сервиса Docker-сети и
соответствующий внутренний порт `5432`.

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
-   Тестовая БД отделена от основной и использует другой порт и имя базы
    данных.
