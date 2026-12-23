#!/usr/bin/env python3
"""Optional: drives the real website in headless Chrome.

Setup once:  python -m pip install playwright && python -m playwright install chromium
Run (with the site already started):  python scripts/browser_test.py http://127.0.0.1:8000
"""

import re
import sys
import tempfile
import uuid

from playwright.sync_api import expect, sync_playwright

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000").rstrip("/")
PROJECT = "UI test shop"
PASSWORD = "ui-pass-12345"
EMAIL = f"ui-{uuid.uuid4().hex[:8]}@example.test"
REQUEST = (
    "Build a modern e-commerce website quickly. We need around 20 product pages. "
    "The client will provide the product photos. Budget: $4,500. Launch within 10 days. "
    "The marketing team wants the site live next month. Acceptance criteria: checkout works end to end."
)
problems: list[str] = []


def watch(page) -> None:
    page.on("pageerror", lambda exc: problems.append(f"uncaught error: {exc}"))
    page.on("console", lambda msg: problems.append(f"console error: {msg.text}") if msg.type == "error" else None)
    page.on("response", lambda r: problems.append(f"server error {r.status}: {r.url}") if r.status >= 500 else None)


def log(message: str) -> None:
    print("PASS  " + message, flush=True)


def owner_flow(browser, shots: str) -> str:
    context = browser.new_context(viewport={"width": 1280, "height": 900}, accept_downloads=True)
    page = context.new_page()
    watch(page)

    page.goto(BASE + "/")
    expect(page.get_by_role("heading", name=re.compile("Turn Unclear Requests"))).to_be_visible()
    log("landing page renders the headline")
    page.get_by_role("link", name="Get Started").first.click()
    page.get_by_label("Full name").fill("UI Tester")
    page.get_by_label("Email").fill(EMAIL)
    page.get_by_label(re.compile(r"^Password")).fill(PASSWORD)
    page.get_by_label("Confirm password").fill(PASSWORD)
    page.get_by_role("button", name="Create account").click()
    expect(page).to_have_url(re.compile(r"/app$"))
    expect(page.get_by_role("heading", name="Dashboard")).to_be_visible()
    log("register and land on the dashboard")

    page.get_by_role("link", name="New Analysis", exact=True).click()
    page.get_by_label("Project name").fill(PROJECT)
    page.get_by_label("Client name").fill("Acme")
    page.get_by_label("Category").select_option("Website")
    page.get_by_label(re.compile(r"^Original project request")).fill(REQUEST)
    page.get_by_role("button", name="Analyse Requirements").click()
    expect(page).to_have_url(re.compile(r"/app/projects/\d+$"))
    expect(page.get_by_role("heading", name=PROJECT)).to_be_visible(timeout=15000)
    log("create a project from pasted text and open its analysis")

    expect(page.get_by_role("heading", name="Conflicting deadlines")).to_be_visible()
    expect(page.locator("blockquote").filter(has_text="within 10 days").first).to_be_visible()
    log("requirements show the conflict with its evidence quotes")

    page.get_by_role("button", name=re.compile(r"^Unclear \(")).click()
    expect(page.get_by_role("heading", name="Unclear wording: quickly")).to_be_visible()
    expect(page.get_by_role("heading", name="Conflicting deadlines")).to_have_count(0)
    page.get_by_role("button", name=re.compile(r"^All \(")).click()
    log("classification filter shows only the chosen class")

    page.locator('select[aria-label="Change classification"]').first.select_option("unclear")
    page.get_by_role("button", name="Confirm change").click()
    expect(page.get_by_text("Edited by owner").first).to_be_visible()
    log("change a classification after confirming it")

    page.get_by_role("button", name="Add requirement").click()
    page.get_by_label("Title").fill("Blog section")
    page.get_by_role("button", name="Save requirement").click()
    expect(page.get_by_role("heading", name="Blog section")).to_be_visible()
    log("add a requirement by hand")

    page.get_by_role("button", name=re.compile(r"^Clarifications")).click()
    page.get_by_placeholder("Write the answer").first.fill("Ten days for the first release")
    page.get_by_role("button", name="Submit answer").first.click()
    expect(page.get_by_text("Ten days for the first release").first).to_be_visible()
    log("answer a clarification question")

    page.get_by_role("button", name="Brief", exact=True).click()
    page.get_by_role("button", name="Generate brief").click()
    expect(page.get_by_text("Project Overview").first).to_be_visible(timeout=10000)
    log("generate the brief")
    with page.expect_download() as download_info:
        page.get_by_role("button", name="Export PDF").click()
    download = download_info.value
    assert download.suggested_filename.endswith(".pdf"), download.suggested_filename
    download.save_as(f"{shots}/brief.pdf")
    log(f"export the brief as a PDF ({download.suggested_filename})")

    page.get_by_role("button", name="Scope changes", exact=True).click()
    page.get_by_placeholder("Paste the new request here").fill(
        "Build a modern e-commerce website quickly. Add a blog section. The client will provide the product photos."
    )
    page.get_by_role("button", name="Compare scope").click()
    expect(page.get_by_text(re.compile("Potential scope change|No scope change"))).to_be_visible(timeout=15000)
    log("compare a follow-up request with the approved scope")

    page.get_by_role("button", name="Sharing", exact=True).click()
    page.get_by_role("button", name="Create review link").click()
    link_box = page.locator("input[readonly]").first
    expect(link_box).to_have_value(re.compile(r"/review/"), timeout=10000)
    review_url = link_box.input_value()
    log("create a private client review link")

    client = browser.new_context(viewport={"width": 1280, "height": 900})
    client_page = client.new_page()
    watch(client_page)
    client_page.goto(review_url)
    expect(client_page.get_by_role("heading", name=PROJECT)).to_be_visible(timeout=10000)
    client_page.get_by_placeholder("Add a comment for the project owner").fill("Please keep the blog section.")
    client_page.get_by_role("button", name="Send comment").click()
    expect(client_page.get_by_text("Comment sent to the project owner.")).to_be_visible()
    client_page.get_by_role("button", name="Approve scope").click()
    expect(client_page.get_by_text("Scope approved. Thank you.")).to_be_visible()
    log("client opens the link, comments and approves the scope")
    client.close()

    page.reload()
    page.get_by_role("button", name="Sharing", exact=True).click()
    expect(page.get_by_text("Approved", exact=True).first).to_be_visible(timeout=10000)
    log("owner sees the approval on the sharing tab")

    page.goto(BASE + "/app")
    expect(page.get_by_text("Approved briefs")).to_be_visible()
    expect(page.get_by_text("Recent activity")).to_be_visible()
    log("dashboard shows the database figures and activity")

    page.get_by_role("link", name="Settings", exact=True).click()
    expect(page.get_by_role("heading", name="Settings")).to_be_visible()
    page.get_by_role("button", name="Logout").click()
    expect(page).to_have_url(re.compile(r"/login$"))
    expect(page.get_by_role("heading", name="Welcome back")).to_be_visible()
    log("log out returns to the login page")

    page.get_by_label("Email").fill(EMAIL)
    page.get_by_label("Password").fill(PASSWORD)
    page.get_by_role("button", name="Log in").click()
    expect(page).to_have_url(re.compile(r"/app$"))
    log("log back in with the same account")

    page.goto(BASE + "/forgot-password")
    page.get_by_label("Email").fill(EMAIL)
    page.get_by_role("button", name="Send reset link").click()
    expect(page.get_by_role("link", name="Reset your password")).to_be_visible()
    log("forgot password shows the development reset link")
    context.close()
    return EMAIL


def phone_check(browser) -> None:
    context = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
    page = context.new_page()
    watch(page)
    for path in ["/", "/login", "/register"]:
        page.goto(BASE + path)
        overflow = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
        if overflow > 2:
            problems.append(f"sideways scrolling on {path} at phone width: {overflow}px")
    page.goto(BASE + "/login")
    page.get_by_label("Email").fill(EMAIL)
    page.get_by_label("Password").fill(PASSWORD)
    page.get_by_role("button", name="Log in").click()
    expect(page).to_have_url(re.compile(r"/app$"))
    expect(page.get_by_role("heading", name="Dashboard")).to_be_visible()
    overflow = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
    if overflow > 2:
        problems.append(f"sideways scrolling on the dashboard at phone width: {overflow}px")
    log("phone-sized layout: no sideways scrolling, dashboard reachable")
    context.close()


def main() -> int:
    shots = tempfile.mkdtemp(prefix="briefready-ui-")
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        try:
            global EMAIL
            EMAIL = owner_flow(browser, shots)
            phone_check(browser)
        except Exception as exc:  # report the first broken step with a screenshot
            print(f"FAIL  {exc}", flush=True)
            print(f"      screenshots and files: {shots}", flush=True)
            return 1
        finally:
            browser.close()
    if problems:
        print("\nBrowser problems found:")
        for item in problems:
            print("  - " + item)
        return 1
    print("\nAll browser checks passed with no errors in the console.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
