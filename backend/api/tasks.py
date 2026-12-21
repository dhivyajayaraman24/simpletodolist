"""Owner-scoped task API."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status
from pydantic import BaseModel, ConfigDict, field_validator
from sqlalchemy import select
from sqlalchemy.orm import Session

from api.auth import enforce_same_origin, get_current_account
from api.db import Account, Task, get_db

router = APIRouter()
AuthenticatedAccount = Annotated[Account, Depends(get_current_account)]
DatabaseSession = Annotated[Session, Depends(get_db)]


class TaskCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str

    @field_validator("title")
    @classmethod
    def title_must_not_be_blank(cls, value: str) -> str:
        trimmed = value.strip()
        if not trimmed:
            raise ValueError("Task title is required.")
        return trimmed


class TaskResponse(BaseModel):
    id: str
    title: str
    completed: bool


def to_response(task: Task) -> TaskResponse:
    return TaskResponse(id=task.id, title=task.title, completed=task.completed)


def list_owner_tasks(db: Session, account: Account) -> list[Task]:
    return list(
        db.scalars(
            select(Task)
            .where(Task.owner_account_id == account.id)
            .order_by(Task.created_at.desc()),
        ),
    )


@router.get(
    "/api/tasks",
    response_model=list[TaskResponse],
    status_code=status.HTTP_200_OK,
)
def get_tasks(
    response: Response,
    account: AuthenticatedAccount,
    db: DatabaseSession,
) -> list[TaskResponse]:
    response.headers["X-Employee-Email"] = account.email
    response.headers["Cache-Control"] = "no-store"
    return [to_response(task) for task in list_owner_tasks(db, account)]


@router.post(
    "/api/tasks",
    response_model=TaskResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_task(
    payload: TaskCreateRequest,
    request: Request,
    account: AuthenticatedAccount,
    db: DatabaseSession,
) -> TaskResponse:
    enforce_same_origin(request)
    task = Task(
        owner_account_id=account.id,
        title=payload.title,
        completed=False,
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    return to_response(task)
