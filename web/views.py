import hmac
import json

from django.conf import settings
from django.core import signing
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404, render
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from agent.conversation import reply
from agent.privacy import mask_customer, mask_reply
from agent.tms import TMSClient, TMSError

from .models import Conversation
from .outreach import contact_new_ndrs, new_conversation
from .reminders import remind_if_due


def home(request):
    return render(request, "chat.html")


def body_of(request):
    try:
        data = json.loads(request.body or "{}")
    except ValueError:
        return {}
    return data if isinstance(data, dict) else {}


def answer(conversation, texts):
    return JsonResponse({"conversation_id": str(conversation.id),
                         "messages": [{"text": t} for t in texts]})


def open_conversation(api_key, awb=None):
    tms = TMSClient(api_key)
    # STOP means never again: remember the shipments that opted out
    stopped = {c.state["awb"] for c in Conversation.objects.filter(
        tms_api_key=api_key, state__status="opted_out")}
    if awb in stopped:
        return JsonResponse({"error": "customer opted out"}, status=409)
    try:
        if awb:
            ndr = tms.get_ndr(awb)["data"][0]
        else:
            ndr = next(n for n in tms.list_ndr() if n["awb"] not in stopped)
    except (IndexError, StopIteration):
        return JsonResponse({"error": "no open NDR found"}, status=404)
    except TMSError:
        return JsonResponse({"error": "TMS is not responding, try again"}, status=502)
    conversation, texts = new_conversation(api_key, ndr)
    return answer(conversation, texts)


def take_message(request, conversation):
    text = str(body_of(request).get("text", "")).strip()[:1000]
    if not text:
        return JsonResponse({"error": "text is required"}, status=400)
    before = conversation.state["status"]
    texts = reply(conversation.state, text, TMSClient(conversation.tms_api_key))
    # the customer gets the full replies; we store them with the address hidden
    draft = conversation.state["draft"]
    kept = mask_customer(text, conversation.state["reason"])
    safe = [mask_reply(t, draft) for t in texts]
    conversation.messages.append({"from": "customer", "text": kept})
    conversation.messages += [{"from": "agent", "text": t} for t in safe]
    conversation.log("Customer: " + kept)
    for t in safe:
        conversation.log("Agent: " + t)
    status = conversation.state["status"]
    if status != before:
        conversation.log(f"Status changed: {before} -> {status}")
    if status == "resolved" and before != "resolved":
        conversation.resolved_at = timezone.now()
        conversation.log("Saved to TMS: " + draft["action"])
        for field in ("line1", "landmark", "pincode"):
            draft.pop(field, None)          # the TMS has it now, we do not need it
    conversation.save()
    return answer(conversation, texts)


# ---- chat page (uses the server's own sandbox key) ----
@csrf_exempt
@require_POST
def chat_start(request):
    response = open_conversation(settings.TMS_API_KEY)
    if response.status_code == 200:
        # remember which chat belongs to this visitor
        request_id = json.loads(response.content)["conversation_id"]
        response.set_signed_cookie("chat", request_id, httponly=True, samesite="Strict")
    return response


@csrf_exempt
@require_POST
def chat_message(request):
    number = request.get_signed_cookie("chat", default=None)
    return take_message(request, get_object_or_404(Conversation, id=number))


def chat_poll(request):
    """Ops messages and reminders, so the customer page can show them."""
    number = request.get_signed_cookie("chat", default=None)
    conversation = get_object_or_404(Conversation, id=number)
    remind_if_due(conversation.id)
    conversation.refresh_from_db()
    return answer(conversation, [m["text"] for m in conversation.messages
                                 if m.get("ops") or m.get("reminder")])


# ---- automatic contact ----
def customer_link(request, token):
    """The personal link a customer would get. It opens their own chat."""
    try:
        number = signing.loads(token, salt="chat-link", max_age=7 * 24 * 3600)
    except signing.BadSignature:
        raise Http404
    conversation = get_object_or_404(Conversation, id=number)
    response = render(request, "chat.html", {"history": conversation.messages})
    response.set_signed_cookie("chat", str(number), httponly=True, samesite="Strict")
    return response


def cron_contact(request):
    """Called by the scheduler. Needs the secret token."""
    token = request.GET.get("token", "").encode()
    if not settings.CRON_TOKEN or not hmac.compare_digest(token, settings.CRON_TOKEN.encode()):
        raise Http404
    try:
        started = contact_new_ndrs(settings.TMS_API_KEY)
    except TMSError:
        return JsonResponse({"error": "TMS is not responding"}, status=502)
    return JsonResponse({"started": started})


# ---- test hooks used by the judges ----
@csrf_exempt
@require_POST
def eval_start(request):
    if not settings.EVAL_HOOKS:
        raise Http404
    data = body_of(request)
    if not data.get("awb") or not data.get("tms_api_key"):
        return JsonResponse({"error": "awb and tms_api_key are required"}, status=400)
    return open_conversation(data["tms_api_key"], data["awb"])


@csrf_exempt
@require_POST
def eval_message(request, number):
    if not settings.EVAL_HOOKS:
        raise Http404
    return take_message(request, get_object_or_404(Conversation, id=number))
