import re


def match_terms(text: str, terms: list[str]) -> list[str]:
    """Whole words only: "Unity" must not match "community"."""
    return [t for t in terms
            if re.search(rf"(?<![A-Za-z0-9]){re.escape(t)}(?![A-Za-z0-9+#])", text, re.I)]
