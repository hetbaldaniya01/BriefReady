from typing import Optional

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from .database import get_db
from .models import Project, Question, Requirement, User
from .security import decode_user_id

_bearer = HTTPBearer(auto_error=False)


def current_user(
    creds: Optional[HTTPAuthorizationCredentials] = Depends(_bearer),
    db: Session = Depends(get_db),
) -> User:
    user_id = decode_user_id(creds.credentials) if creds else None
    user = db.get(User, user_id) if user_id else None
    if user is None:
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED, "Please log in again.", headers={"WWW-Authenticate": "Bearer"}
        )
    return user


def owned_project(project_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)) -> Project:
    project = db.get(Project, project_id)
    if project is None or project.owner_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Project not found.")
    return project


def owned_requirement(requirement_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)) -> Requirement:
    row = db.get(Requirement, requirement_id)
    if row is None or row.project.owner_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Requirement not found.")
    return row


def owned_question(question_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)) -> Question:
    row = db.get(Question, question_id)
    if row is None or row.project.owner_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Question not found.")
    return row
