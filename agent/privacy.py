import re


def mask(text):
    """Hide phone numbers before text is logged or sent to an LLM."""
    return re.sub(r"(?<!\d)(\+?91[\s-]?)?[6-9]\d{4}[\s-]?\d{5}(?!\d)", "[PHONE]", text)


ADDRESS_HINTS = r"address|pincode|flat|house|road|street|nagar|sector|near |ke paas|पता|के पास|முகவரி|அருகில்|(?<!\d)\d{5,6}(?!\d)"


def mask_customer(text, reason):
    """What we keep of a customer's message. Addresses are free text, so we
    cannot cut them out exactly: we hide the whole message instead."""
    long_reply = reason == "ADDRESS_ISSUE" and len(text) > 25
    if long_reply or re.search(ADDRESS_HINTS, text.lower()):
        return "[ADDRESS HIDDEN]"
    return mask(text)


def mask_reply(text, draft):
    """Hide the address when the agent repeats it back in a confirmation."""
    for field in ("line1", "landmark", "pincode"):
        if draft.get(field):
            text = text.replace(draft[field], "[HIDDEN]")
    return mask(text)
