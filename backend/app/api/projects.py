"""Owner-side routes: projects, analysis, clarifications, briefs, sharing and scope checks."""

import re
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import Response
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import current_user, owned_project, owned_question, owned_requirement
from ..models import Brief, Comment, Project, Question, Requirement, ScopeChange, Share, User
from ..schemas import (
    AnswerIn, BriefUpdate, ProjectIn, ProjectUpdate, QuestionIn, QuestionUpdate,
    ReplyIn, RequirementIn, RequirementUpdate, ScopeIn, ShareIn,
)
from ..serializers import (
    brief_out, project_detail, project_summary, question_out, requirement_out,
    scope_change_out, share_out,
)
from ..services import (
    CATEGORIES, CLASSIFICATIONS, MAX_REQUEST_CHARS,
    answer_question, brief_pdf, compare_scope, create_project_record, create_share,
    extract_text, generate_brief, log_activity, now_iso, run_analysis, save_brief_edits,
)

router = APIRouter(tags=["projects"])
MAX_UPLOAD_BYTES = 5 * 1024 * 1024
PRIORITIES = ("high", "medium", "low")


def analysis_payload(db: Session, project: Project) -> dict:
    reqs = db.query(Requirement).filter(Requirement.project_id == project.id)\
        .order_by(Requirement.position).all()
    questions = db.query(Question).filter(Question.project_id == project.id)\
        .order_by(Question.id).all()
    return {
        "project": project_summary(db, project),
        "requirements": [requirement_out(r) for r in reqs],
        "questions": [question_out(q) for q in questions],
    }


# ---------- projects ----------

@router.get("/projects")
def list_projects(status: Optional[str] = None, user: User = Depends(current_user), db: Session = Depends(get_db)):
    query = db.query(Project).filter(Project.owner_id == user.id)
    if status:
        query = query.filter(Project.status == status)
    return [project_summary(db, p) for p in query.order_by(Project.updated_at.desc()).all()]


@router.post("/projects", status_code=201)
def create_project(body: ProjectIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    project = create_project_record(db, user, body.model_dump())
    return project_detail(db, project)


@router.post("/projects/upload", status_code=201)
def create_project_from_file(
    name: str = Form(...),
    description: str = Form(""),
    client_name: str = Form(""),
    category: str = Form(""),
    deadline: str = Form(""),
    file: UploadFile = File(...),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    filename = file.filename or "upload"
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext not in ("pdf", "txt"):
        raise HTTPException(422, "Unsupported file type. Upload a PDF or TXT file.")
    data = file.file.read(MAX_UPLOAD_BYTES + 1)
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(422, "The file is larger than 5 MB.")
    if not data:
        raise HTTPException(422, "The file is empty.")
    text = extract_text(data, ext)
    if len(text) > MAX_REQUEST_CHARS:
        raise HTTPException(422, "The document is too long to analyse in one request.")
    fields = {
        "name": name, "description": description, "client_name": client_name,
        "category": category, "deadline": deadline, "original_request": text,
    }
    project = create_project_record(db, user, fields, source_filename=filename)
    return project_detail(db, project)


@router.get("/projects/{project_id}")
def get_project(project: Project = Depends(owned_project), db: Session = Depends(get_db)):
    return project_detail(db, project)


@router.put("/projects/{project_id}")
def update_project(
    body: ProjectUpdate,
    project: Project = Depends(owned_project),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    for field, value in body.model_dump(exclude_unset=True).items():
        if value is None:
            continue
        if field == "name" and not value.strip():
            raise HTTPException(422, "Give the project a name.")
        setattr(project, field, value.strip())
    log_activity(db, user.id, project, f"Updated project details for '{project.name}'")
    db.commit()
    db.refresh(project)
    return project_detail(db, project)


@router.delete("/projects/{project_id}")
def delete_project(project: Project = Depends(owned_project), user: User = Depends(current_user), db: Session = Depends(get_db)):
    name = project.name
    db.delete(project)
    db.commit()
    return {"deleted": True, "name": name}


# ---------- analysis and requirements ----------

@router.post("/projects/{project_id}/analyse")
def analyse(project: Project = Depends(owned_project), user: User = Depends(current_user), db: Session = Depends(get_db)):
    run_analysis(db, project)
    log_activity(db, user.id, project, f"Re-analysed '{project.name}' ({project.analysis_mode})")
    db.commit()
    db.refresh(project)
    return analysis_payload(db, project)


@router.get("/projects/{project_id}/analysis")
def get_analysis(project: Project = Depends(owned_project), db: Session = Depends(get_db)):
    return analysis_payload(db, project)


@router.post("/projects/{project_id}/requirements", status_code=201)
def add_requirement(
    body: RequirementIn,
    project: Project = Depends(owned_project),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    if body.category not in CATEGORIES or body.classification not in CLASSIFICATIONS:
        raise HTTPException(422, "Unknown category or classification.")
    if not body.title.strip():
        raise HTTPException(422, "Give the requirement a title.")
    position = db.query(Requirement).filter(Requirement.project_id == project.id).count()
    row = Requirement(
        project_id=project.id,
        title=body.title.strip(),
        description=body.description.strip(),
        category=body.category,
        classification=body.classification,
        explanation="Added manually by the owner.",
        confidence=1.0 if body.classification == "confirmed" else 0.5,
        origin="manual",
        user_edited=True,
        evidence=[],
        history=[],
        position=position,
    )
    db.add(row)
    log_activity(db, user.id, project, f"Added requirement '{row.title}'")
    db.commit()
    db.refresh(row)
    return requirement_out(row)


@router.put("/requirements/{requirement_id}")
def update_requirement(
    body: RequirementUpdate,
    requirement: Requirement = Depends(owned_requirement),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    changes = body.model_dump(exclude_unset=True)
    new_classification = changes.get("classification")
    if new_classification is not None and new_classification != requirement.classification:
        if new_classification not in CLASSIFICATIONS:
            raise HTTPException(422, "Unknown classification.")
        if not body.confirm_classification_change:
            raise HTTPException(
                409,
                f"Confirm the change from {requirement.classification} to {new_classification} to continue.",
            )
        requirement.history = [*(requirement.history or []), {
            "from": requirement.classification, "to": new_classification,
            "reason": "changed by owner", "at": now_iso(),
        }]
        requirement.classification = new_classification
    if changes.get("category") is not None:
        if changes["category"] not in CATEGORIES:
            raise HTTPException(422, "Unknown category.")
        requirement.category = changes["category"]
    if changes.get("title") is not None:
        if not changes["title"].strip():
            raise HTTPException(422, "Give the requirement a title.")
        requirement.title = changes["title"].strip()
    if changes.get("description") is not None:
        requirement.description = changes["description"].strip()
    requirement.user_edited = True
    log_activity(db, user.id, requirement.project, f"Edited requirement '{requirement.title}'")
    db.commit()
    db.refresh(requirement)
    return requirement_out(requirement)


@router.delete("/requirements/{requirement_id}")
def delete_requirement(
    requirement: Requirement = Depends(owned_requirement),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    project = requirement.project
    title = requirement.title
    db.delete(requirement)
    log_activity(db, user.id, project, f"Deleted requirement '{title}'")
    db.commit()
    return {"deleted": True}


# ---------- clarifications ----------

@router.get("/projects/{project_id}/questions")
def list_questions(status: Optional[str] = None, project: Project = Depends(owned_project), db: Session = Depends(get_db)):
    query = db.query(Question).filter(Question.project_id == project.id)
    if status:
        query = query.filter(Question.status == status)
    return [question_out(q) for q in query.order_by(Question.id).all()]


@router.post("/projects/{project_id}/questions", status_code=201)
def add_question(body: QuestionIn, project: Project = Depends(owned_project), db: Session = Depends(get_db)):
    if body.priority not in PRIORITIES or body.category not in CATEGORIES:
        raise HTTPException(422, "Unknown priority or category.")
    row = Question(
        project_id=project.id, text=body.text.strip(), priority=body.priority,
        category=body.category, about="Custom question", status="open", answer="", answer_history=[],
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return question_out(row)


@router.post("/questions/{question_id}/answer")
def answer(
    body: AnswerIn,
    question: Question = Depends(owned_question),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    text = body.answer.strip()
    if not text:
        raise HTTPException(422, "Write an answer before submitting.")
    answer_question(db, question, text, by=f"owner ({user.name})")
    log_activity(db, user.id, question.project, f"Answered a clarification on '{question.project.name}'")
    db.commit()
    db.refresh(question)
    return question_out(question)


@router.put("/questions/{question_id}")
def update_question(body: QuestionUpdate, question: Question = Depends(owned_question), db: Session = Depends(get_db)):
    changes = body.model_dump(exclude_unset=True)
    if changes.get("text") is not None:
        if len(changes["text"].strip()) < 3:
            raise HTTPException(422, "Question text is too short.")
        question.text = changes["text"].strip()
    if changes.get("priority") is not None:
        if changes["priority"] not in PRIORITIES:
            raise HTTPException(422, "Unknown priority.")
        question.priority = changes["priority"]
    if changes.get("status") is not None:
        if changes["status"] not in ("open", "resolved"):
            raise HTTPException(422, "Status must be open or resolved.")
        question.status = changes["status"]
    db.commit()
    db.refresh(question)
    return question_out(question)


# ---------- brief ----------

@router.post("/projects/{project_id}/brief", status_code=201)
def create_brief(project: Project = Depends(owned_project), user: User = Depends(current_user), db: Session = Depends(get_db)):
    brief = generate_brief(db, project)
    log_activity(db, user.id, project, f"Generated brief revision {brief.revision} for '{project.name}'")
    db.commit()
    db.refresh(brief)
    return brief_out(brief)


@router.get("/projects/{project_id}/brief")
def get_brief(project: Project = Depends(owned_project), db: Session = Depends(get_db)):
    brief = db.query(Brief).filter(Brief.project_id == project.id).first()
    if brief is None:
        raise HTTPException(404, "No brief has been generated yet.")
    return brief_out(brief)


@router.put("/projects/{project_id}/brief")
def update_brief(
    body: BriefUpdate,
    project: Project = Depends(owned_project),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    brief = save_brief_edits(db, project, body.sections)
    log_activity(db, user.id, project, f"Edited the brief for '{project.name}' (revision {brief.revision})")
    db.commit()
    db.refresh(brief)
    return brief_out(brief)


@router.get("/projects/{project_id}/brief/export")
def export_brief(project: Project = Depends(owned_project), db: Session = Depends(get_db)):
    if db.query(Brief).filter(Brief.project_id == project.id).first() is None:
        raise HTTPException(404, "Generate the brief before exporting it.")
    pdf = brief_pdf(project)
    safe_name = re.sub(r"[^A-Za-z0-9_-]+", "-", project.name).strip("-") or "brief"
    return Response(
        content=pdf,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{safe_name}-brief.pdf"'},
    )


# ---------- sharing (owner side) ----------

@router.post("/projects/{project_id}/share", status_code=201)
def create_review_link(
    body: ShareIn,
    project: Project = Depends(owned_project),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    share = create_share(db, user, project, body.days)
    return share_out(share)


@router.get("/projects/{project_id}/shares")
def list_shares(project: Project = Depends(owned_project), db: Session = Depends(get_db)):
    rows = db.query(Share).filter(Share.project_id == project.id).order_by(Share.id.desc()).all()
    return [share_out(s) for s in rows]


def _owned_share(db: Session, project: Project, share_id: int) -> Share:
    share = db.get(Share, share_id)
    if share is None or share.project_id != project.id:
        raise HTTPException(404, "Review link not found.")
    return share


@router.post("/projects/{project_id}/shares/{share_id}/revoke")
def revoke_share(
    share_id: int,
    project: Project = Depends(owned_project),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    share = _owned_share(db, project, share_id)
    share.revoked = True
    log_activity(db, user.id, project, f"Revoked a review link for '{project.name}'")
    db.commit()
    db.refresh(share)
    return share_out(share)


@router.post("/projects/{project_id}/shares/{share_id}/comments", status_code=201)
def owner_reply(
    share_id: int,
    body: ReplyIn,
    project: Project = Depends(owned_project),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    share = _owned_share(db, project, share_id)
    db.add(Comment(share_id=share.id, author_role="owner", author_name=user.name,
                   kind="reply", body=body.body.strip()))
    db.commit()
    db.refresh(share)
    return share_out(share)


# ---------- scope comparison ----------

@router.post("/projects/{project_id}/compare-scope", status_code=201)
def compare(
    body: ScopeIn,
    project: Project = Depends(owned_project),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    change = compare_scope(db, user, project, body.request_text)
    return scope_change_out(change)


@router.get("/projects/{project_id}/scope-changes")
def scope_history(project: Project = Depends(owned_project), db: Session = Depends(get_db)):
    rows = db.query(ScopeChange).filter(ScopeChange.project_id == project.id)\
        .order_by(ScopeChange.id.desc()).all()
    return [scope_change_out(r) for r in rows]
