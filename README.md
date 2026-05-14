# Furnix

Python 3.12 / FastAPI / PostgreSQL + pgvector / Redis / OpenAI

## Запуск

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env

uvicorn app.main:app --reload

# воркер рендеров — отдельный процесс
python -m app.workers.render_worker
```

Без `OPENAI_API_KEY` поднимается в stub-режиме — все AI-вызовы возвращают детерминированные фикстуры, БД не нужна.

Документация: `http://localhost:8000/docs`

## Структура

```
app/
├── core/
│   ├── config.py       pydantic-settings, все env в одном месте
│   ├── database.py     async engine, session factory, Base
│   ├── events.py       domain event bus (локальный + Redis pub/sub)
│   ├── security.py     JWT, Principal, CurrentUser dependency
│   └── exceptions.py   типизированные HTTP-ошибки
│
├── domains/
│   ├── analysis/       vision pipeline (GPT-4o), модели детекции
│   ├── catalog/        товары, repository с pgvector, embedding search
│   ├── scene/          3D-сцены, WebSocket коллаборация
│   ├── render/         очередь рендеров через Redis
│   ├── assistant/      стриминговый чат (GPT-4o-mini)
│   └── analytics/      тренды стилей, воронка конверсии
│
├── workers/
│   └── render_worker.py   Redis BRPOP loop
│
├── api/v1.py           собирает все роутеры под /v1
└── main.py             app factory, lifespan, CORS
```

Каждый домен — `models.py` / `service.py` / `router.py`, иногда `repository.py` или `ws.py`. Зависимости только вниз: домены не импортируют друг друга, общаются через event bus.

## Переменные окружения

```
OPENAI_API_KEY                  без него stub-режим
DATABASE_URL                    postgresql+asyncpg://postgres:postgres@localhost:5432/furnix
REDIS_URL                       redis://localhost:6379
JWT_SECRET                      минимум 32 символа
ENVIRONMENT                     development | production
ANALYSIS_CONFIDENCE_THRESHOLD   0.72  — минимальный confidence для объектов в ответе
SCENE_MAX_ITEMS                 60    — лимит предметов в одной сцене
```

## Нетривиальные места

**pgvector search** (`catalog/repository.py`) — при добавлении товара генерируем embedding названия + описания + тегов, кладём в колонку `vector(1536)`. Поиск строит динамический SQL с фильтрами и сортирует по `<=>` (cosine distance). Фильтры по массивам через `&&` (пересечение тегов стиля).

**Event bus** (`core/events.py`) — два слоя: локальные хендлеры через `asyncio.create_task` и Redis pub/sub для межпроцессной доставки. Один `bus.publish()` — оба слоя сразу. Воркер рендеров слушает отдельно через BRPOP, не через pub/sub.

**WebSocket коллаборация** (`scene/ws.py`) — `SessionRegistry` держит `dict[scene_id → dict[user_id → WebSocket]]`. При дисконнекте чистит мёртвые соединения и рассылает presence-событие остальным. Relay фильтрует типы сообщений — cursor-события не персистируются, item-события должны.

**Stub-режим** — `VisionPipelineStub` и `DesignAssistantStub` наследуют реальные классы, переопределяют только метод с AI-вызовом. `config.stub_ai` выбирает нужный через DI в роутере.

**Render worker** — простой `BRPOP` loop с прогрессом по шагам. Реальный рендеринг подключается заменой одного метода `_process`, всё остальное (статусы, event bus, CDN URL) остаётся.
