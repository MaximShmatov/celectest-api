from typing import List, Optional

from sqlalchemy import Select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.vacancy import Vacancy
from app.schemas.vacancy import VacancyCreate, VacancyUpdate, VacancyRead


async def get_vacancy(session: AsyncSession, vacancy_id: int) -> Optional[VacancyRead]:
    result = await session.execute(select(Vacancy).where(Vacancy.id == vacancy_id))
    return result.scalar_one_or_none()


async def get_vacancy_by_external_id(
        session: AsyncSession, external_id: int
) -> Optional[VacancyRead]:
    result = await session.execute(
        select(Vacancy).where(Vacancy.external_id == external_id)
    )
    return result.scalar_one_or_none()


async def list_vacancies(
        session: AsyncSession,
        timetable_mode_name: Optional[str],
        city_name: Optional[str],
) -> List[VacancyRead]:
    stmt: Select = select(Vacancy)
    if timetable_mode_name:
        stmt = stmt.where(Vacancy.timetable_mode_name.ilike(f"%{timetable_mode_name}%"))
    if city_name:
        stmt = stmt.where(Vacancy.city_name.ilike(f"%{city_name}%"))
    stmt = stmt.order_by(Vacancy.published_at.desc())
    result = await session.execute(stmt)
    return list(result.scalars().all())


async def create_vacancy(session: AsyncSession, data: VacancyCreate) -> VacancyRead:
    vacancy = Vacancy(**data.model_dump())
    session.add(vacancy)
    await session.commit()
    await session.refresh(vacancy)
    return VacancyRead.model_validate(vacancy)


async def update_vacancy(session: AsyncSession, vacancy: VacancyRead, data: VacancyUpdate) -> VacancyRead:
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(vacancy, field, value)
    await session.commit()
    await session.refresh(vacancy)
    return vacancy


async def delete_vacancy(session: AsyncSession, vacancy: VacancyRead) -> None:
    await session.delete(vacancy)
    await session.commit()


from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List, Dict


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
