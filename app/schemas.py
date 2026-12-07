from enum import Enum

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class Status(str, Enum):
    todo = "todo"
    in_progress = "in_progress"
    done = "done"


class Priority(str, Enum):
    low = "low"
    medium = "medium"
    high = "high"


class UserCreate(BaseModel):
    email: EmailStr
    username: str = Field(min_length=3, max_length=50, pattern=r"^[A-Za-z0-9_]+$")
    first_name: str = Field(min_length=1, max_length=80)
    last_name: str = Field(min_length=1, max_length=80)
    password: str = Field(min_length=8, max_length=128)


class UserRead(BaseModel):
    id: int
    email: EmailStr
    username: str
    first_name: str
    last_name: str
    is_active: bool
    is_admin: bool
    company_id: int | None

    model_config = ConfigDict(from_attributes=True)


class UserCompanyUpdate(BaseModel):
    company_id: int | None


class CompanyCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    description: str | None = None
    mode: str | None = Field(default=None, max_length=40)
    rating: int | None = Field(default=None, ge=1, le=5)


class CompanyRead(CompanyCreate):
    id: int

    model_config = ConfigDict(from_attributes=True)


class TaskCreate(BaseModel):
    summary: str = Field(min_length=1, max_length=200)
    description: str | None = None
    status: Status = Status.todo
    priority: Priority = Priority.medium


class TaskUpdate(BaseModel):
    summary: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = None
    status: Status | None = None
    priority: Priority | None = None


class TaskRead(TaskCreate):
    id: int
    user_id: int

    model_config = ConfigDict(from_attributes=True)


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
