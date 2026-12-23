from typing import Literal, Optional

from pydantic import BaseModel, Field

EMAIL_PATTERN = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"


class RegisterIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    email: str = Field(pattern=EMAIL_PATTERN, max_length=255)
    password: str = Field(min_length=8, max_length=72)


class LoginIn(BaseModel):
    email: str = Field(max_length=255)
    password: str = Field(max_length=200)


class ForgotIn(BaseModel):
    email: str = Field(max_length=255)


class ResetIn(BaseModel):
    token: str = Field(min_length=10, max_length=200)
    password: str = Field(min_length=8, max_length=72)


class ProjectIn(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    description: str = Field(default="", max_length=5000)
    client_name: str = Field(default="", max_length=200)
    category: str = Field(default="", max_length=100)
    deadline: str = Field(default="", max_length=100)
    original_request: str = Field(min_length=1, max_length=50000)


class ProjectUpdate(BaseModel):
    name: Optional[str] = Field(default=None, max_length=200)
    description: Optional[str] = Field(default=None, max_length=5000)
    client_name: Optional[str] = Field(default=None, max_length=200)
    category: Optional[str] = Field(default=None, max_length=100)
    deadline: Optional[str] = Field(default=None, max_length=100)


class RequirementIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str = Field(default="", max_length=2000)
    category: str
    classification: str = "confirmed"


class RequirementUpdate(BaseModel):
    title: Optional[str] = Field(default=None, max_length=200)
    description: Optional[str] = Field(default=None, max_length=2000)
    category: Optional[str] = None
    classification: Optional[str] = None
    confirm_classification_change: bool = False


class QuestionIn(BaseModel):
    text: str = Field(min_length=3, max_length=500)
    priority: str = "medium"
    category: str = "functional"


class QuestionUpdate(BaseModel):
    text: Optional[str] = Field(default=None, max_length=500)
    priority: Optional[str] = None
    status: Optional[str] = None


class AnswerIn(BaseModel):
    answer: str = Field(min_length=1, max_length=2000)


class BriefUpdate(BaseModel):
    sections: dict[str, str]


class ShareIn(BaseModel):
    days: int = Field(default=14, ge=1, le=90)


class ReplyIn(BaseModel):
    body: str = Field(min_length=1, max_length=2000)


class CommentIn(BaseModel):
    body: str = Field(min_length=1, max_length=2000)
    name: str = Field(default="Client", max_length=120)


class ClientAnswerIn(BaseModel):
    question_id: int
    answer: str = Field(min_length=1, max_length=2000)
    name: str = Field(default="Client", max_length=120)


class DecisionIn(BaseModel):
    decision: Literal["approved", "changes_requested"]
    note: str = Field(default="", max_length=2000)
    name: str = Field(default="Client", max_length=120)


class ScopeIn(BaseModel):
    request_text: str = Field(min_length=1, max_length=50000)
