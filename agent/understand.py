"""Turn one customer message into a structured action. Plain rules, no LLM,
so no customer data leaves our server."""
import re
from datetime import datetime, timedelta, timezone

IST = timezone(timedelta(hours=5, minutes=30))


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

# English and Hinglish words are matched as whole words ("kal" is not inside "nikal").
# Order matters: "day after tomorrow" must be checked before "tomorrow".
DAYS = [(2, r"\b(day after tomorrow|day after|parso|parson)\b|परसों|நாளை மறுநாள்"),
        (1, r"\b(tomorrow|tomorow|tommorow|tommorrow|tmrw|tmr|kal|kaal)\b|कल(?![\u0900-\u097F])|நாளை"),
        (0, r"\b(today|aaj)\b|आज|இன்று")]
# Monday is 0 ... Sunday is 6
WEEKDAYS = [r"\b(monday|somvar|somwar)\b|सोमवार|திங்கள்",
            r"\b(tuesday|mangalvar|mangalwar)\b|मंगलवार|செவ்வாய்",
            r"\b(wednesday|budhvar|budhwar)\b|बुधवार|புதன்",
            r"\b(thursday|guruvar|guruwar)\b|गुरुवार|வியாழன்",
            r"\b(friday|shukravar|shukrawar)\b|शुक्रवार|வெள்ளி",
            r"\b(saturday|shanivar|shaniwar)\b|शनिवार|சனி",
            r"\b(sunday|ravivar|raviwar|itwar)\b|रविवार|इतवार|ஞாயிறு"]
SLOTS = {"morning": r"\b(morning|subah|subha|\d{1,2} ?am)\b|सुबह|காலை",
         "afternoon": r"\b(afternoon|dopahar|dopehar|dophar|noon|(12|1|2|3) ?pm)\b|दोपहर|மதியம்",
         "evening": r"\b(evening|shaam|sham|(4|5|6|7|8) ?pm)\b|शाम|மாலை"}
# Days the customer is refusing, such as "not tomorrow" or "aaj nahi"
DAY_WORD = (r"(today|tomorrow|aaj|kal|parso|monday|tuesday|wednesday|thursday|"
            r"friday|saturday|sunday|आज|कल)")
NOT_THAT_DAY = [r"\bnot (on )?" + DAY_WORD + r"\b", DAY_WORD + r" (nahi|nahin|mat|नहीं)(?![a-z])"]
LANDMARK = [r"\bnear ([^,]+)", r"\blandmark ([^,]+)", r"([^,.]+?) ke paas",
            r"([^,.]+?) के पास", r"([^,]+?) அருகில்"]


def is_stop(text):
    # "STOP" opts out. "stop wasting my time" is anger, not an opt-out.
    t = text.lower().strip(" .!")
    return (t in ("stop", "stop it", "please stop", "stop please", "unsubscribe")
            or t.startswith(("stop bhej", "stop messag", "stop send"))
            or has(t, ["don't message me", "do not message me", "message mat",
                       "msg mat", "मैसेज मत"]))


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


def find_day(text, today):
    """How many days from today the customer means, or None."""
    for pattern in NOT_THAT_DAY:
        text = re.sub(pattern, " ", text)
    for number, pattern in enumerate(WEEKDAYS):     # a named day is the clearest
        if re.search(pattern, text):
            return (number - today.weekday()) % 7
    date = re.search(r"\b(\d{1,2}) ?(st|nd|rd|th|tarikh|tareekh|dec|jan)\b(?! (floor|cross|main|block|stage|phase|lane|street))|(\d{1,2}) ?(तारीख|தேதி)", text)
    if date:
        wanted = int(date.group(1) or date.group(3))
        return next((d for d in range(31) if (today + timedelta(days=d)).day == wanted), None)
    return next((d for d, pattern in DAYS if re.search(pattern, text)), None)


def understand(message, today=None):
    today = today or datetime.now(IST).date()
    text = message.lower().replace("’", "'") + " "
    if is_stop(message):
        return {"action": "opt_out"}
    if has(text, ABUSE):
        return {"action": "close_politely"}
    if has(text, PROMISE):
        return {"action": "no_promise"}
    if has(text, ADDRESS):
        return find_address(message)
    if has(re.sub(r"(don't|dont|do not) cancel|cancel (mat|nahi)", " ", text), RTO):
        return {"action": "rto"}
    if has(text.replace("ordered online", " "), PREPAID):
        return {"action": "prepaid"}
    # many people send just the address, without ever writing the word "address"
    if re.search(r"(?<!\d)\d{6}(?!\d)", text) and re.search(r"[^\W\d]{3}", text):
        return find_address(message)
    day = find_day(text, today)
    slot = next((s for s, pattern in SLOTS.items() if re.search(pattern, text)), None)
    # "What is the score today?" mentions a day but is not a booking
    if slot or (day is not None and not message.strip().endswith("?")):
        return {"action": "reattempt", "day_offset": day, "slot": slot}
    # Anything else: ask again (later an LLM can try, with PII masked)
    return {"action": "redirect"}
