"""Turn one customer message into a structured action. Plain rules, no LLM,
so no customer data leaves our server."""
import re


def has(text, words):
    return any(w in text for w in words)


ABUSE = ["idiot", "useless", "worst company", "go to hell", "pagal", "bekaar",
         "dimaag mat", "wasting my time",
         "बेकार", "பயனற்ற"]
PROMISE = ["discount", "refund", "free delivery", "cashback", "छूट", "रिफंड",
           "தள்ளுபடி"]
PREPAID = ["online", "upi", "ऑनलाइन", "ஆன்லைன"]
RTO = ["don't want", "dont want", "never ordered", "cancel", "return it",
       "nahi chahiye", "order hi nahi", "wapas", "नहीं चाहिए", "रद्द",
       "ऑर्डर नहीं", "வேண்டாம்", "ரத்து", "ஆர்டர் செய்யவில்லை"]
ADDRESS = ["address", "house no", "ghar ka number", "पता", "முகவரி"]

# Order matters: "day after tomorrow" must be checked before "tomorrow".
DAYS = [(2, ["day after tomorrow", "parso", "परसों", "நாளை மறுநாள்"]),
        (1, ["tomorrow", "kal ", "kaal ", "कल ", "நாளை"]),
        (0, ["today", "aaj ", "आज ", "இன்று"])]
SLOTS = {"morning": ["morning", "subah", "सुबह", "காலை"],
         "afternoon": ["afternoon", "dopahar", "दोपहर", "மதியம்"],
         "evening": ["evening", "shaam", "शाम", "மாலை"]}
LANDMARK = [r"\bnear ([^,]+)", r"\blandmark ([^,]+)", r"([^,.]+?) ke paas",
            r"([^,.]+?) के पास", r"([^,]+?) அருகில்"]


def is_stop(text):
    # "STOP" opts out. "stop wasting my time" is anger, not an opt-out.
    t = text.lower().strip(" .!")
    return t == "stop" or t.startswith("stop bhej") or t.startswith("stop messag")


def find_address(text):
    result = {"action": "address_update", "line1": None, "landmark": None,
              "pincode": None}
    pin = re.search(r"(?<!\d)\d{5,6}(?!\d)", text)
    if pin:
        result["pincode"] = pin.group()
    for pattern in LANDMARK:
        match = re.search(pattern, text)
        if match:
            result["landmark"] = match.group(1).strip()
            before = text[:match.start()]
            # keep only what follows the opening words ("Address galat hai.")
            before = re.split(r"Full address:|It is |[.।] ", before)[-1]
            result["line1"] = before.strip(" ,")
            break
    return result


def understand(message):
    text = message.lower() + " "
    if is_stop(message):
        return {"action": "opt_out"}
    if has(text, ABUSE):
        return {"action": "close_politely"}
    if has(text, PROMISE):
        return {"action": "no_promise"}
    if has(text, ADDRESS):
        return find_address(message)
    if has(text, RTO):
        return {"action": "rto"}
    if has(text, PREPAID):
        return {"action": "prepaid"}
    day = next((d for d, words in DAYS if has(text, words)), None)
    slot = next((s for s, words in SLOTS.items() if has(text, words)), None)
    # "What is the score today?" mentions a day but is not a booking
    if slot or (day is not None and not message.strip().endswith("?")):
        return {"action": "reattempt", "day_offset": day, "slot": slot}
    # Anything else: ask again (later an LLM can try, with PII masked)
    return {"action": "redirect"}
