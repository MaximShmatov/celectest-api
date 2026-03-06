# Отчёт по отладке приложения

**ФИО:** Шматов Максим Николаевич

## 1. Анализ и запуск

* **Что сделал:** Запустил проект через `docker-compose`.
* **Проблема:** Контейнер `app` упал с ошибкой:
* ![img.png](assets/img.png)
* **Причина:** В коде обнаружена опечатка в `validation_alias`, из-за которой переменная `DATABASE_URL` из `.env` не
  читалась.
* **Файл:** `app/core/config.py`
* **Код до:**

```python
class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )
    database_url: str = Field(
        "postgresql+asyncpg://postgres:postgres@db:5432/postgres_typo",
        validation_alias="DATABSE_URL",
    )
    log_level: str = "INFO"
    parse_schedule_minutes: int = 5
```

* **Код после:**

```python
class Settings(BaseSettings):
    database_url: str = "postgresql+asyncpg://postgres:postgres@db:5432/postgres"
    log_level: str = "INFO"
    parse_schedule_minutes: int = 5

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )
```

## 2. Защита от отсутствия city в ответе API

* **Проблема:** Контейнер `app` запустился, но в логах выявились ошибка.
* ![img_1.png](assets/img_1.png)
* **Причина:** Парсер падал с `AttributeError`, когда в ответе API не было поля `city`.
* **Файл:** `app/services/parser.py`
* **Код до:**

```python
"city_name": item.city.name.strip()
```

* **Код после:**

```python
"city_name": item.city.name.strip() if item.city else None
```

## 3. Исправление планировщика

* **Проблема:** Контейнер `app` запустился, в логах нет ошибок, но планировщик выполняет парсинг каждые 5 секунд.
* **Причина:** Неправильно задан параметр `seconds=settings.parse_schedule_minutes,`
* **Файл:** `app/services/scheduler.py`
* **Код до:**

```python
    scheduler.add_job(
    job,
    trigger="interval",
    seconds=settings.parse_schedule_minutes,
    coalesce=True,
    max_instances=1,
)
```

* **Код после:**

```python
    scheduler.add_job(
    job,
    trigger="interval",
    minutes=settings.parse_schedule_minutes,
    coalesce=True,
    max_instances=1,
)
```

## 4. Исправление ошибок версионирования

* **Что сделал:** Обратил внимание на ошибки в файле зависимостей.
* **Проблема:** Версии зависимостей указанны ненадлежащим образом.
* **Файл:** `requirements.txt`
* **Код до:**

```yaml
fastapi
uvicorn[standard]
sqlalchemy>=2.0
asyncpg
alembic
pydantic
pydantic-settings
httpx
apscheduler
fastapi==999.0.0; python_version < "3.8"
```

* **Код после:**

```yaml
fastapi>=0.135.0,<0.136.0
uvicorn[standard]>=0.41.0,<0.42.0
sqlalchemy>=2.0.0,<2.2.0
asyncpg>=0.31.0,<0.32.0
alembic>=1.18.0,<1.19.0
pydantic>=2.12.5,<3.0.0
pydantic-settings>=2.12.5,<3.0.0
httpx>=0.28.0,<0.29.0
apscheduler>=3.11.0,<4.0.0
```

## 5. Рефакторинг главного файла приложения

* **Что сделал:** Обратил внимание на "deprecated" предупреждение, логирование и на планировщика в главном файле.
* ![img_2.png](assets/img_2.png)
* **Проблема 1:** Вызывается `setup_logging()` после старта приложения.
* **Проблема 2:** В актуальной версии FastAPI фреймворка не рекомендуется использовать `@app.on_event(...)`.
* **Файл:** `app/main.py`
* **Код до:**

```python
logger = logging.getLogger(__name__)
app = FastAPI(title="Selectel Vacancies API")
app.include_router(api_router)
setup_logging()
_scheduler = None


async def _run_parse_job() -> None:
    try:
        async with async_session_maker() as session:
            await parse_and_store(session)
    except Exception as exc:
        logger.exception("Ошибка фонового парсинга: %s", exc)


@app.on_event("startup")
async def on_startup() -> None:
    logger.info("Запуск приложения")
    await _run_parse_job()
    global _scheduler
    _scheduler = create_scheduler(_run_parse_job)
    _scheduler.start()


@app.on_event("shutdown")
async def on_shutdown() -> None:
    logger.info("Остановка приложения")
    if _scheduler:
        _scheduler.shutdown(wait=False)
```

* **Код после:**

```python
logger = logging.getLogger(__name__)


async def _run_parse_job() -> None:
    try:
        async with async_session_maker() as session:
            await parse_and_store(session)
    except Exception as exc:
        logger.exception("Ошибка фонового парсинга: %s", exc)


@asynccontextmanager
async def app_lifespan(application: FastAPI):
    await _run_parse_job()

    scheduler = create_scheduler(_run_parse_job)
    scheduler.start()

    application.state.scheduler = scheduler
    yield
    scheduler = getattr(application.state, "scheduler", None)
    if scheduler:
        scheduler.shutdown(wait=False)


setup_logging()
app = FastAPI(
    title="Selectel Vacancies API",
    lifespan=app_lifespan
)
app.include_router(api_router)
```

## 6. Исправление утечки ресурсов HTTP-клиента

* **Проблема:** HTTP-клиент в парсере не закрывается, что приводит к утечке памяти так как `parse_and_store(session)`
  регулярно вызывается.
* **Файл:** `app/services/parser.py`
* **Код до:**

```python
client = httpx.AsyncClient(timeout=timeout)
while True:
    payload = await fetch_page(client, page)
```

* **Код после:**

```python
async with httpx.AsyncClient(timeout=timeout) as client:
    while True:
        payload = await fetch_page(client, page)
```

## 7. Исправление возвращаемого типа сессии функцией

* **Что сделал:** Обратил внимание на подчеркивание в IDE.
* ![img_3.png](assets/img_3.png)
* **Проблема:** Функция `get_session()` возвращает генератор
* **Файл:** `app/api/v1/parse.py`
* **Код до:**

```python
async def get_session() -> AsyncSession:
    async with async_session_maker() as session:
        yield session
```

* **Код после:**

```python
async def get_session() -> AsyncGenerator[AsyncSession, None]:
    async with async_session_maker() as session:
        yield session
```

## 8. Рефакторинг функции upsert

* **Проблема:** Функция `upsert_external_vacancies()` делала отдельный запрос к БД для каждой вакансии (N+1 проблема).
* **Файл:** `app/crud/vacancy.py`
* **Код до:**

```python
async def upsert_external_vacancies(session: AsyncSession, payloads: Iterable[dict]) -> int:
    external_ids = [payload["external_id"] for payload in payloads if payload["external_id"]]
    if external_ids:
        existing_result = await session.execute(
            select(Vacancy.external_id).where(Vacancy.external_id.in_(external_ids)))
        existing_ids = set(existing_result.scalars().all())
    else:
        existing_ids = {}

    created_count = 0
    for payload in payloads:
        ext_id = payload["external_id"]
        if ext_id and ext_id in existing_ids:
            result = await session.execute(
                select(Vacancy).where(Vacancy.external_id == ext_id)
            )
            vacancy = result.scalar_one()
            for field, value in payload.items():
                setattr(vacancy, field, value)
        else:
            session.add(Vacancy(**payload))
            created_count += 1

    await session.commit()
    return created_count
```

* **Код после:**

```python
async def upsert_external_vacancies(session: AsyncSession, payloads: List[Dict]) -> int:
    if not payloads:
        return 0

    external_ids = [p["external_id"] for p in payloads if p["external_id"]]
    existing_result = await session.execute(select(Vacancy).where(Vacancy.external_id.in_(external_ids)))
    existing_vacancies = {v.external_id: v for v in existing_result.scalars().all()}

    new_vacancies = []
    update_count = 0

    for payload in payloads:
        ext_id = payload["external_id"]
        if ext_id in existing_vacancies:
            vacancy = existing_vacancies[ext_id]
            for field, value in payload.items():
                setattr(vacancy, field, value)
            update_count += 1
        else:
            new_vacancies.append(Vacancy(**payload))

    if new_vacancies:
        session.add_all(new_vacancies)

    await session.commit()
    return len(new_vacancies)
```

## 9. Исправление HTTP-статуса при дублировании external_id

* **Проблема:** При создании вакансии с существующим `external_id` API возвращал неверный http-статус (200 OK).
* **Файл:** `app/api/v1/vacancies.py`
* **Код до:**

```python
@router.post("/", response_model=VacancyRead, status_code=status.HTTP_201_CREATED)
async def create_vacancy_endpoint(payload: VacancyCreate, session: AsyncSession = Depends(get_session)) -> VacancyRead:
    if payload.external_id is not None:
        existing = await get_vacancy_by_external_id(session, payload.external_id)
        if existing:
            return JSONResponse(status_code=status.HTTP_200_OK,
                                content={"detail": "Vacancy with external_id already exists"})
    return await create_vacancy(session, payload)
```

* **Код после:**

```python
@router.post("/", response_model=VacancyRead, status_code=status.HTTP_201_CREATED)
async def create_vacancy_endpoint(payload: VacancyCreate, session: AsyncSession = Depends(get_session)) -> VacancyRead:
    if payload.external_id is not None:
        existing = await get_vacancy_by_external_id(session, payload.external_id)
        if existing:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Vacancy with this id already exists")
    return await create_vacancy(session, payload)
```

## Итог

* ✅ Исправлены 9 выявленных проблем.
* ✅ Приложение успешно собирается и запускается.
* ✅ Парсер корректно обрабатывает все edge-кейсы.
* ✅ Устранены утечки ресурсов.
* ✅ API соответствует REST-стандартам.
* ✅ Alembic миграции работают.