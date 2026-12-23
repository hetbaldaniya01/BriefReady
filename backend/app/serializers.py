from typing import Optional

from sqlalchemy.orm import Session

from .models import Brief, Comment, Project, Question, Requirement, ScopeChange, Share, User
from .services import CLASSIFICATIONS, SECTIONS


def user_out(user: User) -> dict:
    return {"id": user.id, "name": user.name, "email": user.email}


def iso(value) -> Optional[str]:
    return value.isoformat() + "Z" if value else None


def project_summary(db: Session, project: Project) -> dict:
    counts = {c: 0 for c in CLASSIFICATIONS}
    rows = db.query(Requirement.classification).filter(Requirement.project_id == project.id).all()
    for (classification,) in rows:
        counts[classification] = counts.get(classification, 0) + 1
    open_questions = db.query(Question).filter(
        Question.project_id == project.id, Question.status == "open"
    ).count()
    return {
        "id": project.id,
        "name": project.name,
        "description": project.description,
        "client_name": project.client_name,
        "category": project.category,
        "deadline": project.deadline,
        "status": project.status,
        "analysis_mode": project.analysis_mode,
        "analysed_at": iso(project.analysed_at),
        "created_at": iso(project.created_at),
        "updated_at": iso(project.updated_at),
        "counts": counts,
        "open_questions": open_questions,
        "has_brief": db.query(Brief).filter(Brief.project_id == project.id).count() > 0,
    }


def project_detail(db: Session, project: Project) -> dict:
    return {
        **project_summary(db, project),
        "original_request": project.original_request,
        "source_filename": project.source_filename,
    }


def requirement_out(r: Requirement) -> dict:
    return {
        "id": r.id,
        "project_id": r.project_id,
        "title": r.title,
        "description": r.description,
        "category": r.category,
        "classification": r.classification,
        "explanation": r.explanation,
        "confidence": r.confidence,
        "origin": r.origin,
        "user_edited": r.user_edited,
        "evidence": r.evidence or [],
        "history": r.history or [],
        "position": r.position,
        "updated_at": iso(r.updated_at),
    }


def question_out(q: Question) -> dict:
    return {
        "id": q.id,
        "project_id": q.project_id,
        "requirement_id": q.requirement_id,
        "text": q.text,
        "priority": q.priority,
        "category": q.category,
        "about": q.about,
        "status": q.status,
        "answer": q.answer,
        "answer_history": q.answer_history or [],
        "updated_at": iso(q.updated_at),
    }


def comment_out(c: Comment) -> dict:
    return {
        "id": c.id,
        "author_role": c.author_role,
        "author_name": c.author_name,
        "kind": c.kind,
        "body": c.body,
        "created_at": iso(c.created_at),
    }


def share_out(s: Share) -> dict:
    return {
        "id": s.id,
        "project_id": s.project_id,
        "token": s.token,
        "status": s.status,
        "revoked": s.revoked,
        "expires_at": iso(s.expires_at),
        "created_at": iso(s.created_at),
        "decided_at": iso(s.decided_at),
        "comments": [comment_out(c) for c in s.comments],
    }


def brief_out(b: Brief) -> dict:
    return {
        "id": b.id,
        "project_id": b.project_id,
        "revision": b.revision,
        "updated_at": iso(b.updated_at),
        "sections": b.sections or {},
        "section_titles": [{"key": key, "label": label} for key, label in SECTIONS],
    }


def scope_change_out(s: ScopeChange) -> dict:
    return {
        "id": s.id,
        "project_id": s.project_id,
        "request_text": s.request_text,
        "created_at": iso(s.created_at),
        "result": s.result or {},
    }
