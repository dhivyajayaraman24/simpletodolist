"""Owner-scoped task API."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from pydantic import BaseModel, ConfigDict, field_validator
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from api.auth import enforce_same_origin, get_current_account
from api.db import Account, Task, get_db

router = APIRouter()
AuthenticatedAccount = Annotated[Account, Depends(get_current_account)]
DatabaseSession = Annotated[Session, Depends(get_db)]
TASK_NOT_FOUND_DETAIL = "Task not found."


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


@router.put(
    "/api/tasks/{task_id}/completion",
    response_model=TaskResponse,
    status_code=status.HTTP_200_OK,
)
def complete_task(
    task_id: str,
    request: Request,
    response: Response,
    account: AuthenticatedAccount,
    db: DatabaseSession,
) -> TaskResponse:
    enforce_same_origin(request)
    response.headers["Cache-Control"] = "no-store"
    updated = db.execute(
        update(Task)
        .where(Task.id == task_id)
        .where(Task.owner_account_id == account.id)
        .values(completed=True)
        .returning(Task.id, Task.title, Task.completed),
    ).one_or_none()

    if updated is None:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=TASK_NOT_FOUND_DETAIL,
        )

    db.commit()
    return TaskResponse(
        id=updated.id,
        title=updated.title,
        completed=updated.completed,
    )
