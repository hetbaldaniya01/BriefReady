from app.ai.rules import run_rules
from app.ai.schemas import Category, Classification


def by_class(items, classification):
    return [i for i in items if i.classification is classification]


def test_spec_example_flags_vague_words_and_gaps():
    items = run_rules("Build a modern e-commerce website quickly.")
    unclear = {i.evidence[0].quote.lower() for i in by_class(items, Classification.UNCLEAR)}
    assert unclear == {"modern", "quickly"}
    missing = {i.category for i in by_class(items, Classification.MISSING)}
    assert missing == {Category.BUDGET, Category.ACCEPTANCE, Category.RESPONSIBILITY}


def test_conflicting_deadlines_quote_both_statements():
    items = run_rules("We must deliver within 10 days. The launch is next month.")
    conflicts = by_class(items, Classification.CONFLICT)
    assert len(conflicts) == 1
    assert [e.quote for e in conflicts[0].evidence] == ["within 10 days", "next month"]


def test_same_deadline_twice_is_not_a_conflict():
    items = run_rules("Deliver within 10 days. QA also has to finish within 10 days.")
    assert by_class(items, Classification.CONFLICT) == []
    assert any(i.category is Category.DEADLINE and i.classification is Classification.CONFIRMED for i in items)


def test_budget_amount_is_confirmed_with_exact_span():
    items = run_rules("Budget: $5,000 total.")
    budget = [i for i in items if i.category is Category.BUDGET][0]
    assert budget.classification is Classification.CONFIRMED
    assert budget.evidence[0].quote == "$5,000"


def test_budget_word_without_amount_is_unclear():
    items = run_rules("We have a budget in mind.")
    budget = [i for i in items if i.category is Category.BUDGET][0]
    assert budget.classification is Classification.UNCLEAR


def test_quantity_conflict_is_flagged():
    items = run_rules("The site needs 5 pages. Later the client asked for 12 pages.")
    conflicts = by_class(items, Classification.CONFLICT)
    assert [e.quote for e in conflicts[0].evidence] == ["5 pages", "12 pages"]


def test_every_evidence_quote_matches_source_text():
    text = "Budget: $5,000 total. Launch within 10 days. Acceptance criteria: checkout works."
    for item in run_rules(text):
        for ev in item.evidence:
            assert text[ev.start:ev.end] == ev.quote
