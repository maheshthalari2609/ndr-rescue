"""The ops console: list, metrics, one conversation, human takeover."""
import hmac
from statistics import median

from django.conf import settings
from django.core import signing
from django.shortcuts import get_object_or_404, redirect, render

from .models import Conversation
from .reminders import is_due, remind_if_due

RESCUE = ("reattempt", "address_update", "prepaid")     # a return is not a rescue
STATUSES = ["open", "resolved", "needs_ops", "human", "closed", "opted_out"]


def logged_in(request):
    return request.get_signed_cookie("ops", default=None, max_age=8 * 3600) == "yes"


def login(request):
    error = ""
    if request.method == "POST":
        typed = request.POST.get("password", "").encode()
        if settings.OPS_PASSWORD and hmac.compare_digest(typed, settings.OPS_PASSWORD.encode()):
            response = redirect("/ops")
            # SameSite=Strict: other websites cannot send forms as this user
            response.set_signed_cookie("ops", "yes", max_age=8 * 3600,
                                       httponly=True, samesite="Strict")
            return response
        error = "Wrong password"
    return render(request, "login.html", {"error": error})


def metrics(rows):
    """Counted per shipment (AWB), so two chats about one parcel count once."""
    contacted = {c.state["awb"] for c in rows}
    done = [c for c in rows if c.state["status"] == "resolved"]
    resolved = {c.state["awb"] for c in done}
    rescued = {c.state["awb"] for c in done if c.state["draft"].get("action") in RESCUE}
    times = [c.resolved_at - c.created for c in done if c.resolved_at]
    middle = median(times) if times else None
    # G1: no AI model is used, so the only running cost is the price per message
    sent = sum(1 for c in rows for m in c.messages if m["from"] == "agent")
    cost = (f"{sent * settings.MESSAGE_COST_INR / len(rescued):.2f}" if rescued else "-")
    return {"cost": cost, "contacted": len(contacted), "resolved": len(resolved),
            "rescued": round(100 * len(rescued) / len(contacted)) if contacted else 0,
            "minutes": round(middle.total_seconds() / 60, 1) if times else "-"}


def listing(request):
    if not logged_in(request):
        return redirect("/ops/login")
    for c in Conversation.objects.all():
        if is_due(c):
            remind_if_due(c.id)
    rows = list(Conversation.objects.order_by("-id"))
    status = request.GET.get("status", "")
    brand = request.GET.get("brand", "")
    shown = [c for c in rows
             if (not status or c.state["status"] == status)
             and (not brand or c.state["brand"] == brand)]
    return render(request, "list.html", {
        "rows": shown, "metrics": metrics(rows), "status": status, "brand": brand,
        "statuses": STATUSES, "brands": sorted({c.state["brand"] for c in rows})})


def detail(request, number):
    if not logged_in(request):
        return redirect("/ops/login")
    chat = get_object_or_404(Conversation, id=number)
    if request.method == "POST" and chat.state["status"] != "opted_out":
        text = request.POST.get("text", "").strip()[:1000]
        if "takeover" in request.POST:
            chat.state["status"], chat.state["confirming"] = "human", False
            chat.log("Ops team took over")
        elif text and chat.state["status"] == "human":
            chat.messages.append({"from": "agent", "text": text, "ops": True})
            chat.log("Ops: " + text)
        chat.save()
        return redirect(f"/ops/{number}")
    # timeline of the whole shipment, across all its conversations
    timeline = sorted(
        (e for c in Conversation.objects.all() if c.state["awb"] == chat.state["awb"]
         for e in c.events), key=lambda e: e["at"])
    link = "/c/" + signing.dumps(chat.id, salt="chat-link")
    return render(request, "detail.html", {"chat": chat, "timeline": timeline, "link": link})
