"""M3: one reminder when the customer is silent, then hand over to the ops team.
The free server has no background worker, so we check whenever the customer
page or the ops console asks for data."""
from datetime import datetime, timedelta

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from agent.conversation import remind

from .models import Conversation


def is_due(chat):
    if chat.state["status"] != "open" or not chat.events:
        return False
    last = datetime.fromisoformat(chat.events[-1]["at"])
    wait = (settings.AUTO_REMIND_AFTER_SECONDS if chat.state.get("auto")
            else settings.REMIND_AFTER_SECONDS)
    return timezone.now() - last >= timedelta(seconds=wait)


def remind_if_due(number):
    # lock the row, so two requests at the same moment cannot remind twice
    with transaction.atomic():
        chat = Conversation.objects.select_for_update().get(id=number)
        if not is_due(chat):
            return
        texts = remind(chat.state)
        for t in texts:
            chat.messages.append({"from": "agent", "text": t, "reminder": True})
            chat.log("Reminder: " + t)
        if not texts:
            chat.log("No reply after reminder, sent to ops team")
        chat.save()
