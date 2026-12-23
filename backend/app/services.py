"""Business rules behind the API routes: analysis, clarifications, briefs, sharing and scope checks."""

import io
import re
import secrets
from datetime import timedelta
from typing import Optional

from fastapi import HTTPException
from pypdf import PdfReader
from sqlalchemy.orm import Session

from .ai.engine import analyze_request
from .ai.errors import InputError
from .ai.llm import ChatCompletionsClient
from .ai.schemas import Classification
from .models import (
    ActivityLog, Brief, BriefRevision, Comment, Project, Question,
    Requirement, ScopeChange, Share, User, utcnow,
)
from .pdf import build_brief_pdf

TBC = "To be confirmed"
MAX_REQUEST_CHARS = 50_000
CLASSIFICATIONS = ("confirmed", "unclear", "missing", "conflict")
CATEGORIES = (
    "deliverable", "feature", "functional", "technical", "constraint",
    "deadline", "responsibility", "budget", "acceptance", "dependency",
)
SECTIONS = [
    ("overview", "Project Overview"),
    ("objectives", "Project Objectives"),
    ("scope", "Project Scope"),
    ("deliverables", "Deliverables"),
    ("functional", "Functional Requirements"),
    ("technical", "Technical Requirements"),
    ("constraints", "Constraints"),
    ("timeline", "Timeline"),
    ("responsibilities", "Responsibilities"),
    ("acceptance", "Acceptance Criteria"),
    ("pending", "Pending Decisions"),
    ("exclusions", "Exclusions"),
]
SECTION_KEYS = {key for key, _ in SECTIONS}
STOPWORDS = {
    "the", "and", "for", "with", "that", "this", "will", "should", "must", "have",
    "from", "are", "was", "our", "your", "into", "they", "their", "all", "any", "can",
}


def now_iso() -> str:
    return utcnow().isoformat() + "Z"


def log_activity(db: Session, user_id: int, project: Optional[Project], message: str) -> None:
    db.add(ActivityLog(user_id=user_id, project_id=project.id if project else None, message=message[:300]))


def analyse_text(text: str):
    """Run the AI engine (rules always, LLM when LLM_API_KEY is set)."""
    try:
        return analyze_request(text, ChatCompletionsClient.from_env())
    except InputError as exc:
        raise HTTPException(422, str(exc)) from exc


def extract_text(data: bytes, ext: str) -> str:
    if ext == "txt":
        text = data.decode("utf-8-sig", errors="replace")
    else:
        try:
            reader = PdfReader(io.BytesIO(data))
            text = "\n".join((page.extract_text() or "") for page in reader.pages)
        except Exception as exc:
            raise HTTPException(422, "This PDF could not be read. Try another file.") from exc
    if not text.strip():
        raise HTTPException(422, "No readable text was found. Scanned PDFs need OCR before upload.")
    return text


def run_analysis(db: Session, project: Project) -> None:
    """Re-run analysis. Owner edits and answered items are kept; open questions are regenerated."""
    result = analyse_text(project.original_request)

    for row in db.query(Requirement).filter(Requirement.project_id == project.id).all():
        if row.origin != "manual" and not row.user_edited:
            db.delete(row)
    for question in db.query(Question).filter(
        Question.project_id == project.id, Question.status == "open"
    ).all():
        db.delete(question)
    db.flush()

    kept = db.query(Requirement).filter(Requirement.project_id == project.id)\
        .order_by(Requirement.position).all()
    existing = {(r.title.lower(), r.category) for r in kept}
    by_title = {r.title: r for r in kept}
    position = len(kept)
    for req in result.requirements:
        key = (req.title.lower(), req.category.value)
        if key in existing:
            continue
        row = Requirement(
            project_id=project.id,
            title=req.title,
            description=req.description,
            category=req.category.value,
            classification=req.classification.value,
            explanation=req.explanation,
            confidence=req.confidence,
            origin="ai",
            evidence=[e.model_dump() for e in req.evidence],
            history=[],
            position=position,
        )
        db.add(row)
        db.flush()
        existing.add(key)
        by_title[req.title] = row
        position += 1

    for q in result.questions:
        linked = by_title.get(q.about)
        if linked is not None and linked.user_edited:
            continue  # already clarified or edited by the owner: do not ask again
        db.add(Question(
            project_id=project.id,
            requirement_id=linked.id if linked else None,
            text=q.text,
            priority=q.priority.value,
            category=q.category.value,
            about=q.about,
            status="open",
            answer="",
            answer_history=[],
        ))

    project.analysis_mode = result.mode
    project.analysed_at = utcnow()
    if project.status == "draft":
        project.status = "analysed"


def create_project_record(db: Session, user: User, fields: dict, source_filename: Optional[str] = None) -> Project:
    if not fields["name"].strip():
        raise HTTPException(422, "Give the project a name.")
    text = fields["original_request"]
    if not text or not text.strip():
        raise HTTPException(422, "The project request is empty. Paste requirements or upload a file.")
    project = Project(
        owner_id=user.id,
        name=fields["name"].strip(),
        description=(fields.get("description") or "").strip(),
        client_name=(fields.get("client_name") or "").strip(),
        category=(fields.get("category") or "").strip(),
        deadline=(fields.get("deadline") or "").strip(),
        original_request=text,  # stored exactly as submitted
        source_filename=source_filename,
        status="draft",
    )
    db.add(project)
    db.flush()
    run_analysis(db, project)
    log_activity(db, user.id, project, f"Analysed '{project.name}' ({project.analysis_mode})")
    db.commit()
    db.refresh(project)
    return project


def answer_question(db: Session, question: Question, answer: str, by: str) -> None:
    """Record an answer and update the linked requirement, keeping its history."""
    stamp = now_iso()
    question.answer = answer
    question.status = "resolved"
    question.answer_history = [*(question.answer_history or []), {"answer": answer, "by": by, "at": stamp}]
    db.add(question)

    requirement = question.requirement
    if requirement is not None:
        requirement.user_edited = True  # protects the item from re-analysis
        if requirement.classification != "confirmed":
            requirement.history = [*(requirement.history or []), {
                "from": requirement.classification, "to": "confirmed",
                "reason": f"clarified by {by}", "at": stamp,
            }]
            requirement.classification = "confirmed"
            requirement.confidence = 1.0
        note = f"Clarification: {answer}"
        if note not in (requirement.description or ""):
            requirement.description = f"{requirement.description or ''}\n{note}".strip()
        db.add(requirement)


def build_section_texts(project: Project, requirements: list[Requirement], questions: list[Question]) -> dict[str, str]:
    confirmed = [r for r in requirements if r.classification == "confirmed"]

    def lines_for(categories: tuple[str, ...]) -> str:
        rows = [r for r in confirmed if r.category in categories]
        if not rows:
            return TBC
        return "\n".join(f"- {r.title}" + (f": {r.description}" if r.description else "") for r in rows)

    timeline = lines_for(("deadline",))
    if project.deadline:
        timeline = f"- Requested deadline: {project.deadline}" + ("" if timeline == TBC else f"\n{timeline}")

    pending = [f"- {r.title} ({r.classification})" for r in requirements if r.classification != "confirmed"]
    pending += [f"- Open question: {q.text}" for q in questions if q.status == "open"]

    client = f" for {project.client_name}" if project.client_name else ""
    overview = f"{project.name}{client}."
    if project.category:
        overview += f" Category: {project.category}."

    return {
        "overview": overview,
        "objectives": project.description.strip() or TBC,
        "scope": lines_for(("deliverable", "feature", "functional")),
        "deliverables": lines_for(("deliverable",)),
        "functional": lines_for(("functional", "feature")),
        "technical": lines_for(("technical", "dependency")),
        "constraints": lines_for(("constraint", "budget")),
        "timeline": timeline,
        "responsibilities": lines_for(("responsibility",)),
        "acceptance": lines_for(("acceptance",)),
        "pending": "\n".join(pending) if pending else "Nothing pending.",
        "exclusions": TBC,
    }


def generate_brief(db: Session, project: Project) -> Brief:
    sections = build_section_texts(project, list(project.requirements), list(project.questions))
    brief = db.query(Brief).filter(Brief.project_id == project.id).first()
    if brief is None:
        brief = Brief(project_id=project.id, sections=sections, revision=1)
        db.add(brief)
    else:
        brief.sections = sections
        brief.revision += 1
    db.flush()
    db.add(BriefRevision(project_id=project.id, revision=brief.revision, sections=sections))
    return brief


def save_brief_edits(db: Session, project: Project, edits: dict[str, str]) -> Brief:
    unknown = set(edits) - SECTION_KEYS
    if unknown:
        raise HTTPException(422, f"Unknown brief sections: {', '.join(sorted(unknown))}")
    brief = db.query(Brief).filter(Brief.project_id == project.id).first()
    if brief is None:
        raise HTTPException(404, "No brief has been generated yet.")
    cleaned = {key: (value.strip() or TBC) for key, value in edits.items()}
    brief.sections = {**brief.sections, **cleaned}
    brief.revision += 1
    db.add(BriefRevision(project_id=project.id, revision=brief.revision, sections=brief.sections))
    return brief


def brief_pdf(project: Project) -> bytes:
    brief = project.brief
    sections = [(label, brief.sections.get(key, TBC)) for key, label in SECTIONS]
    groups: dict[str, list[tuple[str, str]]] = {c: [] for c in CLASSIFICATIONS}
    for req in project.requirements:
        quote = req.evidence[0]["quote"] if req.evidence else ""
        groups.setdefault(req.classification, []).append((req.title, quote))
    questions = [q.text for q in project.questions if q.status == "open"]
    status = project.status.replace("_", " ").title()
    return build_brief_pdf(project.name, project.client_name, status, sections, groups, questions)


def create_share(db: Session, user: User, project: Project, days: int) -> Share:
    if project.brief is None:
        raise HTTPException(409, "Generate the project brief before sharing it with a client.")
    share = Share(
        project_id=project.id,
        token=secrets.token_urlsafe(24),
        status="pending_review",
        expires_at=utcnow() + timedelta(days=days),
    )
    project.status = "pending_review"
    db.add(share)
    log_activity(db, user.id, project, f"Created a review link for '{project.name}'")
    db.commit()
    db.refresh(share)
    return share


def active_share(db: Session, token: str) -> Share:
    share = db.query(Share).filter(Share.token == token).first()
    if share is None:
        raise HTTPException(404, "This review link does not exist.")
    if share.revoked or share.expires_at < utcnow():
        raise HTTPException(410, "This review link has expired or been revoked.")
    return share


def record_decision(db: Session, share: Share, decision: str, note: str, name: str) -> None:
    project = share.project
    author = name.strip() or "Client"
    share.status = decision
    share.decided_at = utcnow()
    project.status = decision
    approved = decision == "approved"
    kind = "approval" if approved else "change_request"
    default_note = "Approved the project scope." if approved else "Requested changes to the brief."
    db.add(Comment(share_id=share.id, author_role="client", author_name=author,
                   kind=kind, body=note.strip() or default_note))
    verb = "approved" if approved else "requested changes to"
    log_activity(db, project.owner_id, project, f"{author} {verb} '{project.name}'")
    db.commit()


def _tokens(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z0-9]+", text.lower()) if len(w) > 2 and w not in STOPWORDS}


def _jaccard(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def compare_scope(db: Session, user: User, project: Project, request_text: str) -> ScopeChange:
    """Compare a new request against confirmed scope. Nothing is approved automatically."""
    result = analyse_text(request_text)
    baseline = [r for r in project.requirements if r.classification == "confirmed"]
    base = [(r, _tokens(r.title + " " + " ".join(e["quote"] for e in r.evidence))) for r in baseline]

    used: set[int] = set()
    report: dict = {"new": [], "modified": [], "removed": [], "unchanged": []}
    for item in result.requirements:
        if item.classification is Classification.MISSING:
            continue  # absence of detail is not a scope change
        toks = _tokens(item.title + " " + " ".join(e.quote for e in item.evidence))
        best_idx, best_score = None, 0.0
        for idx, (_, btoks) in enumerate(base):
            if idx in used:
                continue
            score = _jaccard(toks, btoks)
            if score > best_score:
                best_idx, best_score = idx, score
        summary = {
            "title": item.title,
            "category": item.category.value,
            "classification": item.classification.value,
            "quotes": [e.quote for e in item.evidence],
        }
        if best_idx is None or best_score < 0.5:
            report["new"].append(summary)
            continue
        used.add(best_idx)
        row = base[best_idx][0]
        before = [e["quote"] for e in row.evidence]
        if best_score >= 0.9 and item.classification.value == "confirmed":
            report["unchanged"].append({"title": row.title, "quotes": before})
        else:
            report["modified"].append({"title": row.title, "before": before, "after": summary})

    for idx, (row, _) in enumerate(base):
        if idx not in used:
            report["removed"].append({"title": row.title, "quotes": [e["quote"] for e in row.evidence]})

    report["potential_scope_change"] = bool(report["new"] or report["modified"] or report["removed"])
    change = ScopeChange(project_id=project.id, request_text=request_text, result=report)
    db.add(change)
    log_activity(db, user.id, project, f"Compared a new request against '{project.name}'")
    db.commit()
    db.refresh(change)
    return change
