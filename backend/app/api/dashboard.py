"""Dashboard, cross-project clarifications and shares. Every figure is read from the database."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import current_user
from ..models import ActivityLog, Project, Question, Requirement, Share, User
from ..serializers import iso, project_summary, question_out, share_out
from ..services import CLASSIFICATIONS

router = APIRouter(tags=["dashboard"])


@router.get("/dashboard")
def dashboard(user: User = Depends(current_user), db: Session = Depends(get_db)):
    projects = db.query(Project).filter(Project.owner_id == user.id)\
        .order_by(Project.updated_at.desc()).all()
    ids = [p.id for p in projects]

    totals = {c: 0 for c in CLASSIFICATIONS}
    pending = 0
    if ids:
        for (classification,) in db.query(Requirement.classification).filter(Requirement.project_id.in_(ids)).all():
            totals[classification] = totals.get(classification, 0) + 1
        pending = db.query(Question).filter(Question.project_id.in_(ids), Question.status == "open").count()

    activity = db.query(ActivityLog).filter(ActivityLog.user_id == user.id)\
        .order_by(ActivityLog.id.desc()).limit(8).all()

    return {
        "stats": {
            "total_projects": len(projects),
            "completed_analyses": sum(1 for p in projects if p.analysed_at is not None),
            "pending_clarifications": pending,
            "approved_briefs": sum(1 for p in projects if p.status == "approved"),
        },
        "classification_totals": totals,
        "recent_projects": [project_summary(db, p) for p in projects[:5]],
        "activity": [
            {"id": a.id, "message": a.message, "created_at": iso(a.created_at), "project_id": a.project_id}
            for a in activity
        ],
    }


@router.get("/questions")
def my_questions(status: str = "open", user: User = Depends(current_user), db: Session = Depends(get_db)):
    query = db.query(Question).join(Question.project).filter(Project.owner_id == user.id)
    if status != "all":
        query = query.filter(Question.status == status)
    rows = query.order_by(Question.id.desc()).all()
    return [{**question_out(q), "project_name": q.project.name} for q in rows]


@router.get("/shares")
def my_shares(user: User = Depends(current_user), db: Session = Depends(get_db)):
    rows = db.query(Share).join(Share.project).filter(Project.owner_id == user.id)\
        .order_by(Share.id.desc()).all()
    return [{**share_out(s), "project_name": s.project.name} for s in rows]
