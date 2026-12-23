import re


def mask(text):
    """Hide phone numbers before text is logged or sent to an LLM."""
    return re.sub(r"(?<!\d)(\+?91[\s-]?)?[6-9]\d{4}[\s-]?\d{5}(?!\d)", "[PHONE]", text)
