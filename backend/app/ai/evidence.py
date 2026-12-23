import re
from typing import Optional


def locate_quote(source: str, quote: str) -> Optional[tuple[int, int]]:
    """Return the (start, end) span of a quote inside the source, or None.

    Matching ignores letter case and whitespace differences, but the span always
    points at the original text, so the stored evidence is exactly what the
    person wrote."""
    tokens = quote.split()
    if not tokens or sum(len(t) for t in tokens) < 3:
        return None
    pattern = r"\s+".join(re.escape(t) for t in tokens)
    match = re.search(pattern, source, flags=re.IGNORECASE)
    return (match.start(), match.end()) if match else None
