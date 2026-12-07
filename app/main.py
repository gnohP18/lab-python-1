from fastapi import Depends, FastAPI, HTTPException, Query, Response, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Company, Task, User
from app.schemas import (
    CompanyCreate, CompanyRead, Priority, Status, TaskCreate, TaskRead, TaskUpdate,
    Token, UserCompanyUpdate, UserCreate, UserRead,
)
from app.security import admin_user, current_user, hash_password, make_token, verify_password


app = FastAPI(title="To-dos Application", version="1.0.0")


def save(db: Session, record):
    try:
        db.add(record)
        db.commit()
        db.refresh(record)
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="That record conflicts with existing data.") from None
    return record


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/auth/register", response_model=UserRead, status_code=201)
def register(data: UserCreate, db: Session = Depends(get_db)):
    email = str(data.email).lower()
    if db.scalar(select(User.id).where(or_(User.email == email, User.username == data.username))):
        raise HTTPException(status_code=409, detail="Email or username is already taken.")
    user = User(
        email=email,
        username=data.username,
        first_name=data.first_name,
        last_name=data.last_name,
        hashed_password=hash_password(data.password),
    )
    return save(db, user)


@app.post("/auth/token", response_model=Token)
def login(form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.username == form.username))
    if user is None or not user.is_active or not verify_password(form.password, user.hashed_password):
        raise HTTPException(
            status_code=401,
            detail="Username or password is incorrect.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return Token(access_token=make_token(user.id))


@app.get("/users/me", response_model=UserRead)
def me(user: User = Depends(current_user)):
    return user


@app.get("/users", response_model=list[UserRead])
def list_users(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
    db: Session = Depends(get_db),
    _: User = Depends(admin_user),
):
    return db.scalars(select(User).order_by(User.id).offset(skip).limit(limit)).all()


@app.patch("/users/{user_id}/company", response_model=UserRead)
def assign_company(
    user_id: int, data: UserCompanyUpdate,
    db: Session = Depends(get_db), _: User = Depends(admin_user),
):
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User was not found.")
    if data.company_id is not None and db.get(Company, data.company_id) is None:
        raise HTTPException(status_code=404, detail="Company was not found.")
    user.company_id = data.company_id
    return save(db, user)


@app.post("/companies", response_model=CompanyRead, status_code=201)
def create_company(
    data: CompanyCreate, db: Session = Depends(get_db), _: User = Depends(admin_user)
):
    return save(db, Company(**data.model_dump()))


@app.get("/companies", response_model=list[CompanyRead])
def list_companies(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
    db: Session = Depends(get_db),
    _: User = Depends(current_user),
):
    return db.scalars(select(Company).order_by(Company.id).offset(skip).limit(limit)).all()


@app.get("/companies/{company_id}", response_model=CompanyRead)
def get_company(company_id: int, db: Session = Depends(get_db), _: User = Depends(current_user)):
    company = db.get(Company, company_id)
    if company is None:
        raise HTTPException(status_code=404, detail="Company was not found.")
    return company


@app.patch("/companies/{company_id}", response_model=CompanyRead)
def update_company(
    company_id: int, data: CompanyCreate,
    db: Session = Depends(get_db), _: User = Depends(admin_user),
):
    company = db.get(Company, company_id)
    if company is None:
        raise HTTPException(status_code=404, detail="Company was not found.")
    for field, value in data.model_dump().items():
        setattr(company, field, value)
    return save(db, company)


@app.delete("/companies/{company_id}", status_code=204)
def delete_company(
    company_id: int, db: Session = Depends(get_db), _: User = Depends(admin_user),
):
    company = db.get(Company, company_id)
    if company is None:
        raise HTTPException(status_code=404, detail="Company was not found.")
    db.delete(company)
    db.commit()
    return Response(status_code=204)


@app.post("/tasks", response_model=TaskRead, status_code=201)
def create_task(
    data: TaskCreate, db: Session = Depends(get_db), user: User = Depends(current_user)
):
    return save(db, Task(**data.model_dump(mode="json"), user_id=user.id))


@app.get("/tasks", response_model=list[TaskRead])
def list_tasks(
    task_status: Status | None = Query(default=None, alias="status"),
    priority: Priority | None = None,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    query = select(Task).where(Task.user_id == user.id)
    if task_status is not None:
        query = query.where(Task.status == task_status.value)
    if priority is not None:
        query = query.where(Task.priority == priority.value)
    return db.scalars(query.order_by(Task.id).offset(skip).limit(limit)).all()


def own_task(task_id: int, user: User, db: Session) -> Task:
    task = db.scalar(select(Task).where(Task.id == task_id, Task.user_id == user.id))
    if task is None:
        raise HTTPException(status_code=404, detail="Task was not found.")
    return task


@app.get("/tasks/{task_id}", response_model=TaskRead)
def get_task(task_id: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    return own_task(task_id, user, db)


@app.patch("/tasks/{task_id}", response_model=TaskRead)
def update_task(
    task_id: int, data: TaskUpdate,
    db: Session = Depends(get_db), user: User = Depends(current_user),
):
    task = own_task(task_id, user, db)
    changes = data.model_dump(exclude_unset=True, mode="json")
    for field in ("summary", "status", "priority"):
        if field in changes and changes[field] is None:
            raise HTTPException(status_code=422, detail=f"{field} cannot be null.")
    for field, value in changes.items():
        setattr(task, field, value)
    return save(db, task)


@app.delete("/tasks/{task_id}", status_code=204)
def delete_task(
    task_id: int, db: Session = Depends(get_db), user: User = Depends(current_user),
):
    task = own_task(task_id, user, db)
    db.delete(task)
    db.commit()
    return Response(status_code=204)
