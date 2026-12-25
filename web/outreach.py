"""Automatic contact: start a chat for every new failed delivery.
A free scheduler calls /api/cron/contact every few minutes, so a new NDR is
picked up within 30 minutes. We poll because the TMS webhook drops events."""
from django.conf import settings

from agent.conversation import start
from agent.tms import TMSClient

from .models import Conversation


def new_conversation(api_key, ndr, auto=False):
    state, texts = start(ndr)
    state["auto"] = auto
    chat = Conversation(state=state, tms_api_key=api_key,
                        messages=[{"from": "agent", "text": t} for t in texts])
    chat.log("Conversation started, reason: " + state["reason"])
    for t in texts:
        chat.log("Agent: " + t)
    chat.save()
    return chat, texts


def contact_new_ndrs(api_key):
    """Returns how many new chats were started in this run."""
    states = [c.state for c in Conversation.objects.filter(tms_api_key=api_key)]
    done = {s.get("ndr_id") for s in states}
    stopped = {s["awb"] for s in states if s["status"] == "opted_out"}
    # the demo database and free server are small, so the total is capped
    room = settings.MAX_AUTO_CHATS - sum(1 for s in states if s.get("auto"))
    limit = min(settings.CONTACT_BATCH, room)
    started = 0
    if limit <= 0:
        return started
    for ndr in TMSClient(api_key).list_ndr():
        if ndr["ndr_id"] in done or ndr["awb"] in stopped:
            continue
        new_conversation(api_key, ndr, auto=True)
        done.add(ndr["ndr_id"])
        started += 1
        if started == limit:
            break
    return started
