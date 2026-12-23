from app.ai.evidence import locate_quote

SOURCE = "Build a modern site.   Budget: $5,000."


def test_exact_quote_is_found():
    span = locate_quote(SOURCE, "a modern site")
    assert span is not None
    assert SOURCE[span[0]:span[1]] == "a modern site"


def test_match_ignores_case_and_spacing_but_returns_source_text():
    span = locate_quote(SOURCE, "build a  MODERN site")
    assert SOURCE[span[0]:span[1]] == "Build a modern site"


def test_invented_quote_is_rejected():
    assert locate_quote(SOURCE, "integrate Stripe payments") is None


def test_empty_or_tiny_quote_is_rejected():
    assert locate_quote(SOURCE, "") is None
    assert locate_quote(SOURCE, "a") is None
