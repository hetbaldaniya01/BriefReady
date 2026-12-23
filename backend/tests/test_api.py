import io
import uuid

from fastapi.testclient import TestClient
from reportlab.pdfgen import canvas

from app.main import app

client = TestClient(app)
PASSWORD = "correct-horse-1"
REQUEST = (
    "Build a modern e-commerce website quickly. We need around 20 product pages. "
    "The client will provide the product photos. Budget: $4,500. Launch within 10 days. "
    "The marketing team wants the site live next month. "
    "Acceptance criteria: checkout works end to end."
)


def register(name="Ana"):
    email = f"{uuid.uuid4().hex[:10]}@test.dev"
    r = client.post("/api/auth/register", json={"name": name, "email": email, "password": PASSWORD})
    assert r.status_code == 201, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}, email


def create_project(headers, text=REQUEST):
    r = client.post("/api/projects", json={
        "name": "Shop rebuild", "client_name": "Acme", "category": "Website", "original_request": text,
    }, headers=headers)
    assert r.status_code == 201, r.text
    return r.json()


def answer_conflict(headers, pid):
    analysis = client.get(f"/api/projects/{pid}/analysis", headers=headers).json()
    conflict_q = next(q for q in analysis["questions"] if "conflict" in q["text"])
    r = client.post(f"/api/questions/{conflict_q['id']}/answer",
                    json={"answer": "Ten days for the first release"}, headers=headers)
    assert r.status_code == 200, r.text
    return analysis


def test_register_login_and_protected_routes():
    headers, email = register()
    assert client.get("/api/auth/me", headers=headers).json()["email"] == email
    assert client.post("/api/auth/register", json={"name": "Dup", "email": email, "password": PASSWORD}).status_code == 409
    assert client.post("/api/auth/login", json={"email": email, "password": "wrong-password"}).status_code == 401
    assert client.post("/api/auth/login", json={"email": email, "password": PASSWORD}).status_code == 200
    assert client.get("/api/auth/me").status_code == 401
    assert client.get("/api/projects").status_code == 401


def test_password_reset_flow():
    _, email = register()
    token = client.post("/api/auth/forgot-password", json={"email": email}).json()["dev_reset_token"]
    assert client.post("/api/auth/reset-password", json={"token": token, "password": "brand-new-pass-1"}).status_code == 200
    assert client.post("/api/auth/reset-password", json={"token": token, "password": "brand-new-pass-2"}).status_code == 400
    assert client.post("/api/auth/login", json={"email": email, "password": "brand-new-pass-1"}).status_code == 200


def test_empty_request_is_rejected():
    headers, _ = register()
    r = client.post("/api/projects", json={"name": "Empty", "original_request": "   "}, headers=headers)
    assert r.status_code == 422


def test_analysis_answers_and_requirement_edit_rules():
    headers, _ = register()
    project = create_project(headers)
    pid = project["id"]
    assert project["original_request"] == REQUEST
    assert project["status"] == "analysed" and project["analysis_mode"] == "rules_only"

    analysis = answer_conflict(headers, pid)
    analysis = client.get(f"/api/projects/{pid}/analysis", headers=headers).json()
    deadline = next(r for r in analysis["requirements"] if r["title"] == "Conflicting deadlines")
    assert deadline["classification"] == "confirmed"
    assert deadline["history"][-1]["to"] == "confirmed"

    budget = next(r for r in analysis["requirements"] if r["category"] == "budget")
    r = client.put(f"/api/requirements/{budget['id']}", json={"classification": "unclear"}, headers=headers)
    assert r.status_code == 409  # classification changes need confirmation
    r = client.put(f"/api/requirements/{budget['id']}",
                   json={"classification": "unclear", "confirm_classification_change": True}, headers=headers)
    assert r.status_code == 200 and r.json()["classification"] == "unclear"

    r = client.post(f"/api/projects/{pid}/requirements",
                    json={"title": "Blog", "category": "feature", "classification": "confirmed"}, headers=headers)
    assert r.status_code == 201
    assert client.delete(f"/api/requirements/{r.json()['id']}", headers=headers).status_code == 200

    # Re-analysis keeps owner edits and does not ask the answered question again.
    analysis = client.post(f"/api/projects/{pid}/analyse", headers=headers).json()
    assert not any("conflict" in q["text"] and q["status"] == "open" for q in analysis["questions"])
    budget_now = next(r for r in analysis["requirements"] if r["category"] == "budget")
    assert budget_now["classification"] == "unclear"


def test_brief_export_sharing_and_approval():
    headers, _ = register()
    pid = create_project(headers)["id"]
    answer_conflict(headers, pid)

    assert client.get(f"/api/projects/{pid}/brief", headers=headers).status_code == 404
    r = client.post(f"/api/projects/{pid}/brief", headers=headers)
    assert r.status_code == 201 and r.json()["revision"] == 1
    assert r.json()["sections"]["exclusions"] == "To be confirmed"

    r = client.put(f"/api/projects/{pid}/brief", json={"sections": {"overview": "Rebuild of the Acme online shop."}}, headers=headers)
    assert r.status_code == 200 and r.json()["revision"] == 2
    assert client.put(f"/api/projects/{pid}/brief", json={"sections": {"bogus": "x"}}, headers=headers).status_code == 422

    pdf = client.get(f"/api/projects/{pid}/brief/export", headers=headers)
    assert pdf.status_code == 200 and pdf.content.startswith(b"%PDF")

    share = client.post(f"/api/projects/{pid}/share", json={"days": 7}, headers=headers).json()
    view = client.get(f"/api/shared/{share['token']}")
    assert view.status_code == 200
    assert "email" not in view.text  # owner details are never exposed to clients
    assert view.json()["brief"]["sections"]["overview"].startswith("Rebuild")
    open_q = next(q for q in view.json()["questions"] if q["status"] == "open")

    assert client.post(f"/api/shared/{share['token']}/comments",
                       json={"body": "Can we keep the blog?", "name": "Dana"}).status_code == 201
    assert client.post(f"/api/shared/{share['token']}/answers",
                       json={"question_id": open_q["id"], "answer": "Yes, we supply the photos"}).status_code == 200
    assert client.post(f"/api/shared/{share['token']}/approve",
                       json={"decision": "approved", "note": "Looks good"}).status_code == 200

    assert client.get(f"/api/projects/{pid}", headers=headers).json()["status"] == "approved"
    assert any(p["id"] == pid for p in client.get("/api/projects?status=approved", headers=headers).json())
    assert client.get("/api/dashboard", headers=headers).json()["stats"]["approved_briefs"] >= 1
    kinds = [c["kind"] for c in client.get(f"/api/projects/{pid}/shares", headers=headers).json()[0]["comments"]]
    assert "approval" in kinds and "comment" in kinds


def test_revoked_link_and_cross_user_access_are_blocked():
    headers, _ = register()
    pid = create_project(headers)["id"]
    client.post(f"/api/projects/{pid}/brief", headers=headers)
    share = client.post(f"/api/projects/{pid}/share", json={"days": 7}, headers=headers).json()
    assert client.post(f"/api/projects/{pid}/shares/{share['id']}/revoke", headers=headers).status_code == 200
    assert client.get(f"/api/shared/{share['token']}").status_code == 410

    other, _ = register("Ben")
    assert client.get(f"/api/projects/{pid}", headers=other).status_code == 404
    assert client.post(f"/api/projects/{pid}/brief", headers=other).status_code == 404
    assert client.get(f"/api/projects/{pid}/analysis", headers=other).status_code == 404


def test_share_needs_a_brief_first():
    headers, _ = register()
    pid = create_project(headers)["id"]
    assert client.post(f"/api/projects/{pid}/share", json={"days": 7}, headers=headers).status_code == 409


def test_scope_comparison_reports_changes_without_approving():
    headers, _ = register()
    pid = create_project(headers)["id"]
    changed = (
        "Build a modern e-commerce website quickly. The client will provide the product photos. "
        "Acceptance criteria: checkout works end to end. Add a blog section."
    )
    r = client.post(f"/api/projects/{pid}/compare-scope", json={"request_text": changed}, headers=headers)
    assert r.status_code == 201
    result = r.json()["result"]
    assert result["potential_scope_change"] is True
    assert any(item["title"] == "Budget" for item in result["removed"])
    assert any(item["title"] == "Responsibilities" for item in result["unchanged"])
    assert client.get(f"/api/projects/{pid}", headers=headers).json()["status"] == "analysed"
    assert len(client.get(f"/api/projects/{pid}/scope-changes", headers=headers).json()) == 1


def test_upload_txt_pdf_and_reject_bad_files():
    headers, _ = register()
    r = client.post("/api/projects/upload", data={"name": "From text"},
                    files={"file": ("brief.txt", REQUEST.encode(), "text/plain")}, headers=headers)
    assert r.status_code == 201 and r.json()["original_request"] == REQUEST

    buf = io.BytesIO()
    pdf = canvas.Canvas(buf)
    pdf.drawString(72, 720, "Budget: $7,000 and launch within 10 days.")
    pdf.save()
    r = client.post("/api/projects/upload", data={"name": "From PDF"},
                    files={"file": ("brief.pdf", buf.getvalue(), "application/pdf")}, headers=headers)
    assert r.status_code == 201 and "$7,000" in r.json()["original_request"]

    assert client.post("/api/projects/upload", data={"name": "Bad"},
                       files={"file": ("photo.png", b"\x89PNG", "image/png")}, headers=headers).status_code == 422
    assert client.post("/api/projects/upload", data={"name": "Big"},
                       files={"file": ("big.txt", b"a" * (5 * 1024 * 1024 + 1), "text/plain")}, headers=headers).status_code == 422


def test_dashboard_counts_come_from_the_database():
    headers, _ = register()
    pid = create_project(headers)["id"]
    dash = client.get("/api/dashboard", headers=headers).json()
    assert dash["stats"]["total_projects"] == 1
    assert dash["stats"]["completed_analyses"] == 1
    open_now = client.get(f"/api/projects/{pid}/questions?status=open", headers=headers).json()
    assert dash["stats"]["pending_clarifications"] == len(open_now)


def test_delete_project_removes_it():
    headers, _ = register()
    pid = create_project(headers)["id"]
    assert client.delete(f"/api/projects/{pid}", headers=headers).status_code == 200
    assert client.get(f"/api/projects/{pid}", headers=headers).status_code == 404
