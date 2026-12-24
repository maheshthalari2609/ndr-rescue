"""The chat flow: understand -> collect details -> confirm -> write to TMS.
`state` is a plain dictionary so it can be saved in a database."""
import re
from datetime import datetime

from .brands import language_for, settings_for
from .messages import TEXT, detect_language, say
from .tms import TMSError, reattempt_date
from .understand import understand

YES = (r"\b(yes|yeah|yep|y|ok|okay|sure|correct|confirm|confirmed|haan|han|haa|ha|ji|sahi|"
       r"theek|thik)\b|👍|हाँ|हां|सही|ठीक|ஆம்|சரி")
NO = r"\b(no|nope|n|nahi|nahin|wrong|galat)\b|नहीं|गलत|இல்லை|தவறு"


def start(ndr):
    language = (ndr.get("customer") or {}).get("preferred_language")
    state = {"awb": ndr["awb"], "ndr_id": ndr["ndr_id"], "reason": ndr["reason_code"],
             "city": ndr["address"]["city"], "brand": ndr["brand"],
             "language": language if language in ("en", "hi", "ta", "hinglish") else "en",
             "status": "open", "draft": {}, "confirming": False, "reminded": False}
    state["language"] = language_for(state["brand"], state["language"])
    reason = state["reason"]
    if reason not in ("ADDRESS_ISSUE", "COD_NOT_READY", "CUSTOMER_REFUSED",
                      "FUTURE_DELIVERY_REQUESTED"):
        reason = "CUSTOMER_NOT_REACHABLE"
    hello = say(state, "start", brand=state["brand"])
    if settings_for(state["brand"])["tone"] == "friendly":
        hello += " 😊"
    return state, [hello, say(state, reason)]


def reply(state, text, tms):
    """Handle one customer message and return the agent's replies."""
    if state["status"] == "opted_out":
        return []                       # never message them again
    found = understand(text)
    action = found["action"]
    brand = state.get("brand")
    state["language"] = language_for(brand, detect_language(text, state["language"]))

    if action == "opt_out":
        try:
            tms.opt_out(state["awb"], state["ndr_id"])
        except TMSError:
            state["opt_out_pending"] = True      # ops must retry this
        state["status"] = "opted_out"
        return [say(state, "stopped")]
    if state["status"] == "human":
        return []                       # a person is replying, the bot stays quiet
    if state["status"] != "open":
        return [say(state, "team")]     # closed, or a human has taken over
    if action == "close_politely":
        state["status"] = "closed"
        return [say(state, "close")]
    if action == "no_promise":
        return [say(state, "no_promise")]

    if action != "redirect" and action not in settings_for(brand)["actions"]:
        return hand_to_team(state)      # this brand does not let the agent do that

    draft = state["draft"]
    pin = re.search(r"(?<!\d)\d{6}(?!\d)", text)
    if action == "redirect" and draft.get("action") == "address_update" and pin:
        draft["pincode"] = pin.group()           # corrected pincode only
    elif action != "redirect":
        if action == draft.get("action"):        # add to what we already know
            draft.update({k: v for k, v in found.items() if v is not None})
        else:
            state["draft"] = draft = found
    elif state["confirming"] and re.search(NO, text.lower()):
        state["draft"], state["confirming"] = {}, False
        return [say(state, state["reason"] if state["reason"] == "ADDRESS_ISSUE"
                    else "CUSTOMER_NOT_REACHABLE")]
    elif (state["confirming"] and re.search(YES, text.lower())
          and not re.search(NO, text.lower())):
        return save(state, tms)
    elif re.search(YES, text.lower()) or re.search(NO, text.lower()):
        if draft:                                # we are still collecting details
            return next_question(state, tms)
        if state["reason"] == "CUSTOMER_REFUSED":
            if re.search(NO, text.lower()):      # "no, I don't want it"
                state["draft"] = {"action": "rto"}
                return next_question(state, tms)
            return [say(state, "CUSTOMER_NOT_REACHABLE")]
        return [say(state, "redirect")]
    else:
        return [say(state, "redirect")]
    return next_question(state, tms)


def next_question(state, tms):
    """Ask for whatever is missing, otherwise ask the customer to confirm."""
    draft, state["confirming"] = state["draft"], False
    if draft["action"] == "reattempt":
        if draft.get("day_offset") is None:
            return [say(state, "ask_day")]
        draft["date"] = reattempt_date(draft["day_offset"])
        if not draft["date"]:
            draft["day_offset"] = None
            return [say(state, "ask_day")]
        if not draft.get("slot"):
            return [say(state, "ask_slot")]
    if draft["action"] == "address_update":
        if not draft.get("line1"):
            return [say(state, "ask_address")]
        pincode = draft.get("pincode") or ""
        try:
            good = len(pincode) == 6 and tms.check_pincode(pincode)["serviceable"]
        except TMSError as error:
            if error.status not in (400, 404, 422):
                return hand_to_team(state)
            good = False
        if not good:
            return [say(state, "bad_pincode")]
    state["confirming"] = True
    values = dict(draft)
    if draft["action"] == "reattempt":
        # show the day name too: a bare date is easy to misread
        day = datetime.fromisoformat(draft["date"]).strftime("%A")
        values["date"] = f"{draft['date']} ({day})"
    summary = TEXT[state["language"]][draft["action"]].format(**values)
    return [say(state, "confirm", summary=summary)]


def save(state, tms):
    draft, ids = state["draft"], (state["awb"], state["ndr_id"])
    try:
        if draft["action"] == "reattempt":
            tms.reattempt(*ids, draft["date"], draft["slot"])
        elif draft["action"] == "address_update":
            tms.update_address(*ids, draft["line1"], draft.get("landmark") or "",
                               state["city"], draft["pincode"])
        elif draft["action"] == "prepaid":
            tms.switch_to_prepaid(*ids)
        else:
            tms.confirm_rto(*ids, "customer does not want the order")
    except TMSError:
        return hand_to_team(state)      # never say "done" if it was not saved
    state["status"], state["confirming"] = "resolved", False
    return [say(state, "done")]


def hand_to_team(state):
    state["status"], state["confirming"] = "needs_ops", False
    return [say(state, "team")]


def remind(state):
    """Call when the customer stays silent: one reminder, then the ops team."""
    if state["status"] != "open":
        return []
    if not state["reminded"]:
        state["reminded"] = True
        return [say(state, "reminder")]
    state["status"] = "needs_ops"
    return []
