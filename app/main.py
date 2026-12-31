"""Task API: a small CRUD API for managing tasks."""
import os
from datetime import date, datetime, timezone
from enum import Enum
from typing import Optional

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from sqlalchemy import Column, Date, DateTime, Integer, String, create_engine
from sqlalchemy.orm import Session, declarative_base, sessionmaker

# ---------- Database setup (SQLite file) ----------
# Tests set DATABASE_URL so they never touch your real tasks.db.
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./tasks.db")
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine, autoflush=False)
Base = declarative_base()


def now() -> datetime:
    """Current UTC time."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


class TaskDB(Base):
    """The tasks table."""
    __tablename__ = "tasks"
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(100), nullable=False)
    description = Column(String, nullable=True)
    due_date = Column(Date, nullable=True)
    status = Column(String, default="todo")
    priority = Column(String, default="medium")
    created_at = Column(DateTime, default=now)
    updated_at = Column(DateTime, default=now, onupdate=now)


Base.metadata.create_all(bind=engine)


def get_db():
    """Give each request its own database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ---------- Request and response schemas ----------
class Status(str, Enum):
    todo = "todo"
    in_progress = "in_progress"
    done = "done"


class Priority(str, Enum):
    low = "low"
    medium = "medium"
    high = "high"


class TaskIn(BaseModel):
    """What the client sends to create or update a task."""
    title: str = Field(..., min_length=1, max_length=100, examples=["Finish essay"])
    description: Optional[str] = None
    due_date: Optional[date] = Field(None, examples=["2027-01-15"])
    status: Status = Status.todo
    priority: Priority = Priority.medium


class TaskOut(TaskIn):
    """What the API returns."""
    id: int
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ErrorOut(BaseModel):
    """Shape of every error response."""
    error: str
    detail: str


# ---------- App ----------
app = FastAPI(
    title="Task API",
    version="1.0.0",
    description="Create, read, update and delete tasks.",
)


@app.exception_handler(RequestValidationError)
async def validation_handler(request: Request, exc: RequestValidationError):
    """Return 400 (not FastAPI's default 422) for invalid input."""
    return JSONResponse(
        status_code=400,
        content={"error": "Bad Request", "detail": str(exc.errors())},
    )


@app.exception_handler(HTTPException)
async def http_handler(request: Request, exc: HTTPException):
    """Use one consistent error format."""
    names = {400: "Bad Request", 404: "Not Found"}
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": names.get(exc.status_code, "Error"), "detail": exc.detail},
    )


def find_task(db: Session, task_id: int) -> TaskDB:
    """Fetch a task or raise 404."""
    task = db.get(TaskDB, task_id)
    if task is None:
        raise HTTPException(status_code=404, detail=f"Task {task_id} not found")
    return task


BAD_REQUEST = {400: {"model": ErrorOut}}
NOT_FOUND = {404: {"model": ErrorOut}}


@app.post("/api/v1/tasks", response_model=TaskOut, status_code=201,
          responses=BAD_REQUEST, tags=["tasks"])
def create_task(body: TaskIn, db: Session = Depends(get_db)):
    """Create a new task."""
    task = TaskDB(**body.model_dump())
    db.add(task)
    db.commit()
    db.refresh(task)
    return task


@app.get("/api/v1/tasks", response_model=list[TaskOut], tags=["tasks"])
def list_tasks(db: Session = Depends(get_db)):
    """List all tasks."""
    return db.query(TaskDB).order_by(TaskDB.id).all()


@app.get("/api/v1/tasks/{task_id}", response_model=TaskOut,
         responses={**BAD_REQUEST, **NOT_FOUND}, tags=["tasks"])
def read_task(task_id: int, db: Session = Depends(get_db)):
    """Get one task by id."""
    return find_task(db, task_id)


@app.put("/api/v1/tasks/{task_id}", response_model=TaskOut,
         responses={**BAD_REQUEST, **NOT_FOUND}, tags=["tasks"])
def update_task(task_id: int, body: TaskIn, db: Session = Depends(get_db)):
    """Replace a task's fields."""
    task = find_task(db, task_id)
    for field, value in body.model_dump().items():
        setattr(task, field, value)
    db.commit()
    db.refresh(task)
    return task


@app.delete("/api/v1/tasks/{task_id}", status_code=204,
            responses={**BAD_REQUEST, **NOT_FOUND}, tags=["tasks"])
def delete_task(task_id: int, db: Session = Depends(get_db)):
    """Delete a task."""
    db.delete(find_task(db, task_id))
    db.commit()
