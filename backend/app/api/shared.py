"""Public client routes. Access is by revocable, expiring token; owner data is never exposed."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Comment, Question, Share
from ..schemas import ClientAnswerIn, CommentIn, DecisionIn
from ..serializers import brief_out, comment_out, iso, question_out
from ..services import active_share, answer_question, log_activity, record_decision

router = APIRouter(tags=["client review"])


def _view(share: Share) -> dict:
    project = share.project
    brief = project.brief
    return {
        "project": {
            "name": project.name,
            "client_name": project.client_name,
            "category": project.category,
            "deadline": project.deadline,
            "description": project.description,
        },
        "share": {
            "id": share.id,
            "status": share.status,
            "expires_at": iso(share.expires_at),
            "decided_at": iso(share.decided_at),
        },
        "brief": brief_out(brief) if brief else None,
        "requirements": [
            {
                "id": r.id,
                "title": r.title,
                "description": r.description,
                "category": r.category,
                "classification": r.classification,
                "explanation": r.explanation,
                "evidence": [e["quote"] for e in (r.evidence or [])],
            }
            for r in project.requirements
        ],
        "questions": [question_out(q) for q in project.questions],
        "comments": [comment_out(c) for c in share.comments],
    }


@router.get("/shared/{token}")
def view_shared(token: str, db: Session = Depends(get_db)):
    share = active_share(db, token)
    return _view(share)


@router.post("/shared/{token}/comments", status_code=201)
def add_comment(token: str, body: CommentIn, db: Session = Depends(get_db)):
    share = active_share(db, token)
    author = body.name.strip() or "Client"
    db.add(Comment(share_id=share.id, author_role="client", author_name=author, kind="comment", body=body.body.strip()))
    log_activity(db, share.project.owner_id, share.project, f"{author} commented on '{share.project.name}'")
    db.commit()
    db.refresh(share)
    return _view(share)


@router.post("/shared/{token}/answers")
def client_answer(token: str, body: ClientAnswerIn, db: Session = Depends(get_db)):
    share = active_share(db, token)
    question = db.get(Question, body.question_id)
    if question is None or question.project_id != share.project_id:
        raise HTTPException(404, "Question not found for this project.")
    text = body.answer.strip()
    if not text:
        raise HTTPException(422, "Write an answer before submitting.")
    author = body.name.strip() or "Client"
    answer_question(db, question, text, by=f"client ({author})")
    log_activity(db, share.project.owner_id, share.project, f"{author} answered a clarification on '{share.project.name}'")
    db.commit()
    db.refresh(share)
    return _view(share)


@router.post("/shared/{token}/approve")
def decide(token: str, body: DecisionIn, db: Session = Depends(get_db)):
    share = active_share(db, token)
    if share.status == "approved":
        raise HTTPException(409, "This scope has already been approved.")
    record_decision(db, share, body.decision, body.note, body.name)
    db.refresh(share)
    return _view(share)
