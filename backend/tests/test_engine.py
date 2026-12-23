import pytest

from app.ai.engine import analyze_request
from app.ai.errors import AIResponseError, AIUnavailable, InputError
from app.ai.schemas import AIPayload, AIRequirement, Category, Classification, Priority


class FakeExtractor:
    def __init__(self, payload=None, error=None):
        self.payload = payload
        self.error = error

    def extract(self, source):
        if self.error:
            raise self.error
        return self.payload


def item(**kwargs):
    defaults = dict(title="Item", category=Category.FEATURE, classification=Classification.CONFIRMED)
    return AIRequirement(**{**defaults, **kwargs})


def test_rules_only_when_no_extractor():
    result = analyze_request("Build a modern e-commerce website quickly.")
    assert result.mode == "rules_only"
    assert result.warnings == []
    assert result.counts["unclear"] == 2
    assert result.counts["missing"] == 3


def test_verified_ai_items_are_kept_with_origin_ai():
    source = "Build a shop. Budget is $5,000."
    payload = AIPayload(requirements=[item(title="Online shop", evidence_quotes=["Build a shop"])])
    result = analyze_request(source, FakeExtractor(payload))
    assert result.mode == "ai"
    shop = [r for r in result.requirements if r.title == "Online shop"][0]
    assert shop.origin == "ai"
    assert shop.evidence[0].quote == "Build a shop"


def test_invented_quote_is_removed_and_item_dropped():
    source = "The shop needs a cart. Budget is $5,000."
    payload = AIPayload(requirements=[
        item(title="Payment gateway", category=Category.TECHNICAL, evidence_quotes=["integrate Stripe"]),
        item(title="Shopping cart", evidence_quotes=["needs a cart"]),
    ])
    result = analyze_request(source, FakeExtractor(payload))
    titles = [r.title for r in result.requirements]
    assert "Payment gateway" not in titles
    assert "Shopping cart" in titles
    assert any("Payment gateway" in w for w in result.warnings)


def test_conflict_with_one_quote_is_dropped():
    source = "Deliver within 10 days."
    payload = AIPayload(requirements=[
        item(title="Deadline clash", category=Category.DEADLINE,
             classification=Classification.CONFLICT, evidence_quotes=["within 10 days"]),
    ])
    result = analyze_request(source, FakeExtractor(payload))
    assert not any(r.title == "Deadline clash" for r in result.requirements)


def test_ai_unavailable_falls_back_to_rules():
    result = analyze_request("Build a modern website.", FakeExtractor(error=AIUnavailable("the provider timed out")))
    assert result.mode == "rules_only"
    assert any("unavailable" in w for w in result.warnings)
    assert result.requirements


def test_invalid_ai_response_falls_back_to_rules():
    result = analyze_request("Build a modern website.", FakeExtractor(error=AIResponseError("not valid JSON")))
    assert result.mode == "rules_only"
    assert any("rejected" in w for w in result.warnings)


def test_rule_evidence_overrides_ai_claim_of_missing_budget():
    source = "Budget is $5,000. Build a website."
    payload = AIPayload(requirements=[item(title="Budget", category=Category.BUDGET,
                                           classification=Classification.MISSING)])
    result = analyze_request(source, FakeExtractor(payload))
    assert not any(r.classification is Classification.MISSING and r.category is Category.BUDGET
                   for r in result.requirements)
    assert any(r.classification is Classification.CONFIRMED and r.category is Category.BUDGET
               for r in result.requirements)


def test_same_evidence_from_ai_and_rules_is_not_duplicated():
    source = "Budget is $5,000. Build a website."
    payload = AIPayload(requirements=[item(title="Budget", category=Category.BUDGET,
                                           evidence_quotes=["$5,000"])])
    result = analyze_request(source, FakeExtractor(payload))
    confirmed_budgets = [r for r in result.requirements
                         if r.category is Category.BUDGET and r.classification is Classification.CONFIRMED]
    assert len(confirmed_budgets) == 1


def test_empty_request_is_rejected():
    with pytest.raises(InputError):
        analyze_request("   ")


def test_oversized_request_is_rejected():
    with pytest.raises(InputError):
        analyze_request("x" * 50_001)


def test_high_priority_questions_come_first():
    result = analyze_request("Build a modern e-commerce website quickly.")
    assert result.questions[0].priority is Priority.HIGH
    assert any('"modern"' in q.text for q in result.questions)


def test_conflict_question_quotes_both_statements():
    result = analyze_request("We must deliver within 10 days. The launch is next month.")
    conflict_q = [q for q in result.questions if "conflict" in q.text]
    assert conflict_q
    assert '"within 10 days"' in conflict_q[0].text
    assert '"next month"' in conflict_q[0].text
