"""Deterministic checks that run on every request, with or without AI.

Every item these checks produce quotes the original text, so none of them can
invent evidence. Conflict detection is a heuristic: it flags two different
values for the same kind of fact, and a person decides whether they truly clash.
"""

import re

from .schemas import Category, Classification, Evidence, Requirement

CONFIDENCE = {
    Classification.CONFIRMED: 0.9,
    Classification.UNCLEAR: 0.7,
    Classification.MISSING: 0.8,
    Classification.CONFLICT: 0.6,
}

WORD_NUMBERS = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6,
    "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12,
    "fourteen": 14, "fifteen": 15, "twenty": 20, "thirty": 30,
}
UNIT_DAYS = {"day": 1, "days": 1, "week": 7, "weeks": 7, "month": 30, "months": 30}

DURATION_RE = re.compile(
    r"\b(?:within|in|over|after)\s+(\d+|" + "|".join(WORD_NUMBERS) + r")\s+(days?|weeks?|months?)\b",
    re.IGNORECASE,
)
NEXT_RE = re.compile(r"\bnext\s+(week|month)\b", re.IGNORECASE)
MONTHS = "jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec"
ABSOLUTE_DATE_RE = re.compile(
    r"\b(?:by|on|before|due)\s+("
    r"(?:" + MONTHS + r")[a-z]*\.?\s+\d{1,2}(?:st|nd|rd|th)?(?:,?\s+\d{4})?"
    r"|\d{4}-\d{2}-\d{2}"
    r")\b",
    re.IGNORECASE,
)

AMOUNT_RE = re.compile(
    r"[$£€]\s?\d[\d,]*(?:\.\d+)?|\b\d[\d,]*(?:\.\d+)?\s?(?:usd|gbp|eur|dollars|pounds|euros)\b",
    re.IGNORECASE,
)
BUDGET_WORD_RE = re.compile(r"\bbudget\b", re.IGNORECASE)
ACCEPTANCE_RE = re.compile(
    r"\b(acceptance criteria|acceptance|done when|definition of done|success criteria)\b",
    re.IGNORECASE,
)
RESPONSIBILITY_RE = re.compile(
    r"\b(responsib\w*|will (?:provide|supply|write|create)|provided by|owner)\b",
    re.IGNORECASE,
)

VAGUE_TERMS = {
    "quickly": Category.DEADLINE, "asap": Category.DEADLINE,
    "soon": Category.DEADLINE, "urgent": Category.DEADLINE,
    "modern": Category.FEATURE, "simple": Category.FEATURE,
    "user-friendly": Category.FEATURE, "intuitive": Category.FEATURE,
    "nice": Category.FEATURE,
    "robust": Category.TECHNICAL, "scalable": Category.TECHNICAL,
    "flexible": Category.CONSTRAINT, "as needed": Category.CONSTRAINT,
    "tbd": Category.CONSTRAINT, "maybe": Category.CONSTRAINT,
    "roughly": Category.CONSTRAINT,
    "etc": Category.FUNCTIONAL, "and so on": Category.FUNCTIONAL,
    "a few": Category.DELIVERABLE,
}
VAGUE_RE = re.compile(
    r"\b(" + "|".join(re.escape(t) for t in sorted(VAGUE_TERMS, key=len, reverse=True)) + r")\b",
    re.IGNORECASE,
)

QUANTITY_RE = re.compile(
    r"\b(\d+)\s+(pages?|screens?|sections?|languages?|integrations?|products?|users?|members?|revisions?|rounds?)\b",
    re.IGNORECASE,
)
QUANTITY_CATEGORY = {
    "page": Category.DELIVERABLE, "screen": Category.DELIVERABLE,
    "section": Category.DELIVERABLE, "language": Category.TECHNICAL,
    "integration": Category.TECHNICAL, "product": Category.FUNCTIONAL,
    "user": Category.FUNCTIONAL, "member": Category.FUNCTIONAL,
    "revision": Category.CONSTRAINT, "round": Category.CONSTRAINT,
}


def _span(source: str, start: int, end: int) -> Evidence:
    return Evidence(quote=source[start:end], start=start, end=end)


def _sentence_span(source: str, pos: int) -> tuple[int, int]:
    start = max(source.rfind(ch, 0, pos) for ch in ".!?\n") + 1
    ends = [i for i in (source.find(ch, pos) for ch in ".!?\n") if i != -1]
    end = min(ends) if ends else len(source)
    chunk = source[start:end]
    lead = len(chunk) - len(chunk.lstrip())
    trail = len(chunk) - len(chunk.rstrip())
    return start + lead, end - trail


def _req(title, description, category, classification, evidence, explanation) -> Requirement:
    return Requirement(
        title=title,
        description=description,
        category=category,
        classification=classification,
        evidence=evidence,
        explanation=explanation,
        confidence=CONFIDENCE[classification],
        origin="rules",
    )


def _vague_findings(source: str) -> list[Requirement]:
    findings, seen = [], set()
    for match in VAGUE_RE.finditer(source):
        word = match.group(1)
        if word.lower() in seen:
            continue
        seen.add(word.lower())
        findings.append(_req(
            title=f"Unclear wording: {word}",
            description=f'The request says "{word}", which has no measurable meaning.',
            category=VAGUE_TERMS[word.lower()],
            classification=Classification.UNCLEAR,
            evidence=[_span(source, match.start(), match.end())],
            explanation="Subjective or open-ended wording needs a measurable definition before it can be built or priced.",
        ))
    return findings


def _deadline_mentions(source: str) -> list[tuple[object, int, int]]:
    found: list[tuple[object, int, int]] = []
    for m in DURATION_RE.finditer(source):
        raw = m.group(1).lower()
        count = int(raw) if raw.isdigit() else WORD_NUMBERS[raw]
        found.append((count * UNIT_DAYS[m.group(2).lower()], m.start(), m.end()))
    for m in NEXT_RE.finditer(source):
        found.append((UNIT_DAYS[m.group(1).lower()], m.start(), m.end()))
    for m in ABSOLUTE_DATE_RE.finditer(source):
        found.append((m.group(1).lower(), m.start(), m.end()))
    return sorted(found, key=lambda f: f[1])


def _deadline_findings(source: str, vague_deadline_present: bool) -> list[Requirement]:
    mentions = _deadline_mentions(source)
    if not mentions:
        if vague_deadline_present:
            return []
        return [_req(
            "Missing: delivery deadline", "No deadline is stated.",
            Category.DEADLINE, Classification.MISSING, [],
            "No date, duration or time frame appears in the request.",
        )]

    first_by_value: dict[object, tuple[int, int]] = {}
    for value, start, end in mentions:
        first_by_value.setdefault(value, (start, end))

    if len(first_by_value) > 1:
        (s1, e1), (s2, e2) = list(first_by_value.values())[:2]
        return [_req(
            "Conflicting deadlines", "The request gives two different timeframes.",
            Category.DEADLINE, Classification.CONFLICT,
            [_span(source, s1, e1), _span(source, s2, e2)],
            "The statements may contradict each other. Confirm which deadline applies.",
        )]

    _, start, end = mentions[0]
    return [_req(
        "Delivery deadline", "A deadline is stated.",
        Category.DEADLINE, Classification.CONFIRMED,
        [_span(source, start, end)],
        "The request states a timeframe explicitly.",
    )]


def _budget_findings(source: str) -> list[Requirement]:
    amount = AMOUNT_RE.search(source)
    if amount:
        return [_req(
            "Budget", "A budget figure is stated.",
            Category.BUDGET, Classification.CONFIRMED,
            [_span(source, amount.start(), amount.end())],
            "The request gives an explicit amount.",
        )]
    word = BUDGET_WORD_RE.search(source)
    if word:
        return [_req(
            "Unclear: budget", "A budget is mentioned without an amount.",
            Category.BUDGET, Classification.UNCLEAR,
            [_span(source, word.start(), word.end())],
            "A budget with no figure cannot be checked against scope.",
        )]
    return [_req(
        "Missing: budget", "No budget is stated.",
        Category.BUDGET, Classification.MISSING, [],
        "The request does not mention a budget.",
    )]


def _presence_findings(source, pattern, category, title, found_text, missing_text) -> list[Requirement]:
    match = pattern.search(source)
    if match:
        start, end = _sentence_span(source, match.start())
        return [_req(
            title, found_text, category, Classification.CONFIRMED,
            [_span(source, start, end)], "Stated explicitly in the request.",
        )]
    return [_req(
        f"Missing: {title.lower()}", missing_text, category, Classification.MISSING, [],
        "The request does not state this.",
    )]


def _quantity_findings(source: str) -> list[Requirement]:
    by_noun: dict[str, list[tuple[int, int, int]]] = {}
    for m in QUANTITY_RE.finditer(source):
        noun = m.group(2).lower().rstrip("s")
        by_noun.setdefault(noun, []).append((int(m.group(1)), m.start(), m.end()))

    findings = []
    for noun, hits in by_noun.items():
        first: dict[int, tuple[int, int]] = {}
        for number, start, end in hits:
            first.setdefault(number, (start, end))
        if len(first) >= 2:
            (n1, n2) = list(first)[:2]
            (s1, e1), (s2, e2) = first[n1], first[n2]
            findings.append(_req(
                f"Conflicting number of {noun}s",
                f"The request gives {n1} and {n2} {noun}s.",
                QUANTITY_CATEGORY[noun], Classification.CONFLICT,
                [_span(source, s1, e1), _span(source, s2, e2)],
                "The numbers may contradict each other. Confirm the correct figure.",
            ))
    return findings


def run_rules(source: str) -> list[Requirement]:
    vague = _vague_findings(source)
    vague_deadline = any(item.category is Category.DEADLINE for item in vague)
    return [
        *_deadline_findings(source, vague_deadline),
        *_budget_findings(source),
        *_presence_findings(
            source, ACCEPTANCE_RE, Category.ACCEPTANCE, "Acceptance criteria",
            "Acceptance criteria are stated.", "No acceptance criteria are stated.",
        ),
        *_presence_findings(
            source, RESPONSIBILITY_RE, Category.RESPONSIBILITY, "Responsibilities",
            "Responsibilities are assigned.", "No one is named as responsible for deliverables or content.",
        ),
        *vague,
        *_quantity_findings(source),
    ]
