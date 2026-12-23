#!/usr/bin/env python3
"""End-to-end check over HTTP. Usage: python scripts/smoke_test.py http://127.0.0.1:8000"""

import json
import sys
import urllib.error
import urllib.request
import uuid

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000").rstrip("/")
REQUEST = (
    "Build a modern e-commerce website quickly. We need around 20 product pages. "
    "The client will provide the product photos. Budget: $4,500. Launch within 10 days. "
    "The marketing team wants the site live next month. Acceptance criteria: checkout works end to end."
)
failures: list[str] = []


def call(method, path, body=None, token=None, raw=False):
    data = json.dumps(body).encode() if body is not None else None
    headers = {"Content-Type": "application/json"} if body is not None else {}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(BASE + path, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            payload = resp.read()
            return resp.status, (payload if raw else json.loads(payload or b"null"))
    except urllib.error.HTTPError as exc:
        payload = exc.read()
        try:
            parsed = json.loads(payload)
        except ValueError:
            parsed = payload.decode(errors="replace")
        return exc.code, parsed


def check(name, ok, detail=""):
    print(("PASS  " if ok else "FAIL  ") + name + ("" if ok or not detail else f"  -> {detail}"))
    if not ok:
        failures.append(name)
    return ok


def main() -> int:
    status, body = call("GET", "/api/health")
    if not check("server answers /api/health", status == 200 and isinstance(body, dict) and body.get("status") == "ok", str(body)[:120]):
        return 1

    status, html = call("GET", "/", raw=True)
    check("home page loads in the browser build", status == 200 and b'id="root"' in html)
    status, html = call("GET", "/app/projects", raw=True)
    check("deep links return the app (client-side routing)", status == 200 and b'id="root"' in html)

    email = f"smoke-{uuid.uuid4().hex[:8]}@example.test"
    status, body = call("POST", "/api/auth/register", {"name": "Smoke Test", "email": email, "password": "smoke-pass-123"})
    if not check("register a new account", status == 201 and "access_token" in body, str(body)[:120]):
        return finish()
    token = body["access_token"]

    status, body = call("POST", "/api/projects", {"name": "Smoke shop", "client_name": "Acme", "original_request": REQUEST}, token)
    check("create a project from pasted text", status == 201 and body.get("status") == "analysed", str(body)[:160])
    pid = body.get("id")
    counts = body.get("counts", {})
    check("analysis finds confirmed, unclear and conflicting items",
          counts.get("confirmed", 0) >= 1 and counts.get("unclear", 0) >= 1 and counts.get("conflict", 0) >= 1, str(counts))

    status, analysis = call("GET", f"/api/projects/{pid}/analysis", token=token)
    questions = [q for q in analysis.get("questions", []) if q["status"] == "open"]
    check("clarification questions are generated", len(questions) >= 1)
    if questions:
        status, body = call("POST", f"/api/questions/{questions[0]['id']}/answer", {"answer": "Ten days for the first release"}, token)
        check("answering a question resolves it", status == 200 and body.get("status") == "resolved", str(body)[:120])

    status, dash = call("GET", "/api/dashboard", token=token)
    check("dashboard counts match the database",
          status == 200 and dash["stats"]["pending_clarifications"] == len(questions) - 1, str(dash.get("stats")))

    status, brief = call("POST", f"/api/projects/{pid}/brief", token=token)
    check("generate a brief", status == 201 and "overview" in brief.get("sections", {}), str(brief)[:120])
    status, body = call("GET", f"/api/projects/{pid}/brief/export", token=token, raw=True)
    check("export the brief as a PDF", status == 200 and body.startswith(b"%PDF"), f"status {status}")

    status, scope = call("POST", f"/api/projects/{pid}/compare-scope", {"request_text": "Add a blog section to the website."}, token)
    check("compare a follow-up request against the scope", status == 201 and "result" in scope, str(scope)[:120])

    status, share = call("POST", f"/api/projects/{pid}/share", {"days": 7}, token)
    check("create a client review link", status == 201 and "token" in share, str(share)[:120])
    if "token" in share:
        status, view = call("GET", f"/api/shared/{share['token']}", raw=True)
        check("client view loads without owner details", status == 200 and b"@example.test" not in view and b'"email"' not in view)
        status, body = call("POST", f"/api/shared/{share['token']}/approve", {"decision": "approved", "name": "Dana"})
        check("client approves the scope", status == 200 and body.get("share", {}).get("status") == "approved", str(body)[:120])
        status, project = call("GET", f"/api/projects/{pid}", token=token)
        check("approval updates the project status", project.get("status") == "approved", str(project.get("status")))

    status, body = call("GET", "/api/projects?status=approved", token=token)
    check("approved list includes the project", status == 200 and any(p["id"] == pid for p in body))

    boundary = "----briefready" + uuid.uuid4().hex
    text = REQUEST.encode()
    multipart = (
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"name\"\r\n\r\nUpload check\r\n"
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"brief.txt\"\r\n"
        f"Content-Type: text/plain\r\n\r\n"
    ).encode() + text + f"\r\n--{boundary}--\r\n".encode()
    req = urllib.request.Request(BASE + "/api/projects/upload", data=multipart, method="POST",
                                 headers={"Content-Type": f"multipart/form-data; boundary={boundary}",
                                          "Authorization": f"Bearer {token}"})
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            upload_status, upload_body = resp.status, json.loads(resp.read())
    except urllib.error.HTTPError as exc:
        upload_status, upload_body = exc.code, exc.read().decode(errors="replace")
    check("upload a TXT request file",
          upload_status == 201 and upload_body.get("original_request", "").strip() == REQUEST.strip(),
          str(upload_body)[:160])
    return finish()


def finish() -> int:
    print()
    if failures:
        print(f"{len(failures)} check(s) failed: " + ", ".join(failures))
        return 1
    print("All end-to-end checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
