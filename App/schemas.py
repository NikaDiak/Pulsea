from datetime import date, datetime
from pydantic import BaseModel, ConfigDict, Field

class Model(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class ClientCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length= 50)
    phone: str = Field(pattern = r"^\+?[0-9]{10,15}$")

class ClientOut(Model):
    id: int
    name: str
    phone: str


class MembershipCreate(BaseModel):
    plan_id: int

class MembershipOut(Model):
    id: int
    client_id: int
    plan_id: int
    start_date: date
    end_date: date
    visits_left: int|None


class ClientDetail(ClientOut):
    active_membership: MembershipOut | None


class PlanOut(Model):
    id: int
    name: str
    visits: int|None
    days: int
    price: int


class VisitOut(Model):
    id: int 
    membership_id: int
    visited_at: datetime

class VisitCreated(VisitOut):
    visits_left: int|None






