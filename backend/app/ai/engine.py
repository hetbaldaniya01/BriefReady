"""Turns a raw project request into verified requirements and clarification questions.

Flow: rules always run. If an AI extractor is configured, its output is verified
(every quote must exist in the original text) and merged with the rules. If the
AI is missing, slow or invalid, the rules-only result is returned with a warning."""

from typing import Optional, Protocol

from .errors import AIResponseError, AIUnavailable, InputError
from .evidence import locate_quote
from .questions import build_questions
from .rules import run_rules
from .schemas import (
    AIPayload,
    AIRequirement,
    AnalysisResult,
    Classification,
    Evidence,
    Requirement,
)

MAX_REQUEST_CHARS = 50_000
MIN_EVIDENCE = {
    Classification.CONFIRMED: 1,
    Classification.UNCLEAR: 1,
    Classification.CONFLICT: 2,
    Classification.MISSING: 0,
}


class Extractor(Protocol):
    def extract(self, source: str) -> AIPayload: ...


def _from_ai(item: AIRequirement, evidence: list[Evidence]) -> Requirement:
    return Requirement(
        title=item.title,
        description=item.description,
        category=item.category,
        classification=item.classification,
        evidence=evidence,
        explanation=item.explanation,
        confidence=item.confidence,
        origin="ai",
    )


def verify_ai_items(source: str, items: list[AIRequirement]) -> tuple[list[Requirement], list[str]]:
    """Keep AI items whose quotes exist in the original text. Quotes that cannot be
    found are removed, and items left with too little evidence are dropped."""
    accepted: list[Requirement] = []
    warnings: list[str] = []
    for item in items:
        if item.classification is Classification.MISSING:
            accepted.append(_from_ai(item, []))
            continue

        evidence: list[Evidence] = []
        seen: set[tuple[int, int]] = set()
        for quote in item.evidence_quotes:
            span = locate_quote(source, quote)
            if span is None:
                warnings.append(f"'{item.title}': a quoted passage was not found in the request and was removed")
                continue
            if span in seen:
                continue
            seen.add(span)
            evidence.append(Evidence(quote=source[span[0]:span[1]], start=span[0], end=span[1]))

        needed = MIN_EVIDENCE[item.classification]
        if len(evidence) < needed:
            warnings.append(f"Dropped '{item.title}': it needs {needed} verified quote(s) but has {len(evidence)}")
            continue
        accepted.append(_from_ai(item, evidence))
    return accepted, warnings


def _overlaps(a: Requirement, b: Requirement) -> bool:
    return any(x.start < y.end and y.start < x.end for x in a.evidence for y in b.evidence)


def merge(ai_items: list[Requirement], rule_items: list[Requirement]) -> list[Requirement]:
    """Rule evidence overrides an AI claim that a category is missing. A rule item is
    skipped when its evidence overlaps something already kept, and a rule 'missing'
    item is skipped when the category is already covered."""
    rule_found = {r.category for r in rule_items if r.classification is not Classification.MISSING}
    merged = [
        r for r in ai_items
        if not (r.classification is Classification.MISSING and r.category in rule_found)
    ]
    for item in rule_items:
        if item.classification is Classification.MISSING:
            if any(r.category == item.category for r in merged):
                continue
        elif any(_overlaps(item, r) for r in merged):
            continue
        merged.append(item)
    return merged


def analyze_request(source: str, extractor: Optional[Extractor] = None) -> AnalysisResult:
    if not source or not source.strip():
        raise InputError("The project request is empty.")
    if len(source) > MAX_REQUEST_CHARS:
        raise InputError(f"The project request is longer than {MAX_REQUEST_CHARS} characters.")

    rule_items = run_rules(source)
    ai_items: list[Requirement] = []
    warnings: list[str] = []
    mode = "rules_only"

    if extractor is not None:
        try:
            payload = extractor.extract(source)
            ai_items, dropped = verify_ai_items(source, payload.requirements)
            warnings.extend(dropped)
            mode = "ai"
        except AIUnavailable as exc:
            warnings.append(f"AI analysis unavailable, showing rules-only results: {exc}")
        except AIResponseError as exc:
            warnings.append(f"AI response rejected, showing rules-only results: {exc}")

    requirements = merge(ai_items, rule_items)
    counts = {c.value: 0 for c in Classification}
    for req in requirements:
        counts[req.classification.value] += 1

    return AnalysisResult(
        mode=mode,
        requirements=requirements,
        questions=build_questions(requirements),
        counts=counts,
        warnings=warnings,
    )
