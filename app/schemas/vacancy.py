from datetime import datetime

from pydantic import BaseModel, ConfigDict


class VacancyBase(BaseModel):
    title: str
    timetable_mode_name: str
    tag_name: str
    city_name: str | None = None
    published_at: datetime
    is_remote_available: bool
    is_hot: bool


class VacancyCreate(VacancyBase):
    external_id: int
    pass


class VacancyUpdate(VacancyBase):
    title: str | None = None
    timetable_mode_name: str | None = None
    tag_name: str | None = None
    city_name: str | None = None
    published_at: datetime | None = None
    is_remote_available: bool | None = None
    is_hot: bool | None = None


class VacancyRead(VacancyBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime
    external_id: int | None = None
