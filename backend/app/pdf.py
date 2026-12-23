"""Branded, printable PDF for a project brief."""

from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

FOREST = colors.HexColor("#18352F")
GOLD = colors.HexColor("#B69A62")
CHARCOAL = colors.HexColor("#252B29")
MUTED = colors.HexColor("#6B6F6D")
LABELS = {"confirmed": "Confirmed", "unclear": "Unclear", "missing": "Missing", "conflict": "Conflict"}


def _para(text: str, style: ParagraphStyle) -> Paragraph:
    return Paragraph(escape(text or "").replace("\n", "<br/>"), style)


def _footer(canvas, doc) -> None:
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(GOLD)
    canvas.drawString(20 * mm, 12 * mm, "BriefReady project brief")
    canvas.drawRightString(A4[0] - 20 * mm, 12 * mm, f"Page {doc.page}")
    canvas.restoreState()


def build_brief_pdf(
    project_name: str,
    client_name: str,
    status: str,
    sections: list[tuple[str, str]],
    groups: dict[str, list[tuple[str, str]]],
    questions: list[str],
) -> bytes:
    buffer = BytesIO()
    base = getSampleStyleSheet()
    brand = ParagraphStyle("brand", parent=base["BodyText"], fontName="Helvetica-Bold", fontSize=9, textColor=GOLD)
    title = ParagraphStyle("title", parent=base["Title"], fontName="Times-Bold", fontSize=22,
                           textColor=FOREST, alignment=0, spaceAfter=4)
    heading = ParagraphStyle("heading", parent=base["Heading2"], fontName="Times-Bold", fontSize=14,
                             textColor=FOREST, spaceBefore=12, spaceAfter=4)
    body = ParagraphStyle("body", parent=base["BodyText"], fontName="Helvetica", fontSize=9.5,
                          leading=13.5, textColor=CHARCOAL)
    bold = ParagraphStyle("bold", parent=body, fontName="Helvetica-Bold", spaceBefore=6)
    muted = ParagraphStyle("muted", parent=body, fontSize=8.5, textColor=MUTED)
    quote = ParagraphStyle("quote", parent=body, leftIndent=10, fontName="Helvetica-Oblique",
                           textColor=colors.HexColor("#5C5340"))

    story = [
        Paragraph("BRIEFREADY", brand),
        _para(project_name, title),
        _para(f"Client: {client_name or 'Not specified'}   |   Approval status: {status}", muted),
        Spacer(1, 8),
    ]
    for label, text in sections:
        story.append(Paragraph(escape(label), heading))
        story.append(_para(text, body))

    story.append(Paragraph("Extracted requirements", heading))
    for key in ("confirmed", "unclear", "missing", "conflict"):
        items = groups.get(key, [])
        story.append(Paragraph(f"{LABELS[key]} ({len(items)})", bold))
        if not items:
            story.append(_para("None.", muted))
        for item_title, evidence in items:
            story.append(_para(f"- {item_title}", body))
            if evidence:
                story.append(_para(f'"{evidence}"', quote))

    if questions:
        story.append(Paragraph("Open clarification questions", heading))
        for number, text in enumerate(questions, 1):
            story.append(_para(f"{number}. {text}", body))

    doc = SimpleDocTemplate(
        buffer, pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm,
        topMargin=18 * mm, bottomMargin=20 * mm,
        title=f"{project_name} brief", author="BriefReady",
    )
    doc.build(story, onFirstPage=_footer, onLaterPages=_footer)
    return buffer.getvalue()
