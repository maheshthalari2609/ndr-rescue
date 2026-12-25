from unittest.mock import patch

from unittest import mock
from django.core import signing
from django.test import TestCase, override_settings
from web.models import Conversation
from web.reminders import remind_if_due
from web.views import open_conversation
from agent.privacy import mask_customer, mask_reply

from agent.fake_tms import FakeTMS

NDR = {"awb": "A1", "ndr_id": "N1", "brand": "boAt", "reason_code": "CUSTOMER_REFUSED",
       "customer": {}, "address": {"city": "Mumbai"}}


class PracticeTMS(FakeTMS):
    def get_ndr(self, awb):
        return {"data": [NDR]}


@override_settings(EVAL_HOOKS=True)
class HookTests(TestCase):
    def post(self, url, data):
        return self.client.post(url, data, content_type="application/json")

    def test_full_conversation(self):
        tms = PracticeTMS()
        with patch("web.views.TMSClient", return_value=tms):
            first = self.post("/api/eval/conversations",
                              {"awb": "A1", "tms_api_key": "k"}).json()
            url = f"/api/eval/conversations/{first['conversation_id']}/messages"
            self.post(url, {"text": "cancel it"})
            self.post(url, {"text": "yes"})
        self.assertEqual(tms.writes[0][0], "confirm_rto")

    @override_settings(EVAL_HOOKS=False)
    def test_hooks_can_be_switched_off(self):
        self.assertEqual(self.post("/api/eval/conversations", {}).status_code, 404)


@override_settings(OPS_PASSWORD="test-pass")
class ConsoleTests(TestCase):
    def test_login_takeover_and_reply(self):
        chat = Conversation.objects.create(tms_api_key="k", state={
            "awb": "A1", "brand": "Plum", "reason": "X", "status": "open", "draft": {}})
        self.assertEqual(self.client.get("/ops").status_code, 302)
        self.client.post("/ops/login", {"password": "test-pass"})
        self.assertContains(self.client.get("/ops"), "A1")
        self.client.post(f"/ops/{chat.id}", {"takeover": ""})
        self.client.post(f"/ops/{chat.id}", {"text": "Hello from ops"})
        self.assertContains(self.client.get(f"/ops/{chat.id}"), "Hello from ops")


@override_settings(REMIND_AFTER_SECONDS=0)
class ReminderTests(TestCase):
    def test_one_reminder_then_ops(self):
        chat = Conversation(tms_api_key="k", state={
            "awb": "A1", "status": "open", "language": "en", "reminded": False})
        chat.log("Conversation started")
        chat.save()
        remind_if_due(chat.id)
        remind_if_due(chat.id)
        remind_if_due(chat.id)
        chat.refresh_from_db()
        self.assertEqual(len(chat.messages), 1)
        self.assertEqual(chat.state["status"], "needs_ops")


class StopTests(TestCase):
    def test_no_new_chat_after_stop(self):
        Conversation.objects.create(tms_api_key="k", state={"awb": "A1", "status": "opted_out"})
        self.assertEqual(open_conversation("k", "A1").status_code, 409)


class PrivacyTests(TestCase):
    def test_address_is_hidden(self):
        typed = "It is Flat 302, Sector 21, near SBI ATM, pincode 560038"
        self.assertEqual(mask_customer(typed, "ADDRESS_ISSUE"), "[ADDRESS HIDDEN]")
        self.assertEqual(mask_customer("yes", "ADDRESS_ISSUE"), "yes")
        shown = mask_reply("New address Flat 302, 560038", {"line1": "Flat 302", "pincode": "560038"})
        self.assertEqual(shown, "New address [HIDDEN], [HIDDEN]")


@override_settings(CRON_TOKEN="secret", TMS_API_KEY="k", CONTACT_BATCH=2)
class OutreachTests(TestCase):
    def test_new_ndrs_are_contacted_once(self):
        ndrs = [{"awb": f"A{i}", "ndr_id": f"N{i}", "reason_code": "COD_NOT_READY",
                 "address": {"city": "x"}, "brand": "B"} for i in range(3)]
        with mock.patch("web.outreach.TMSClient") as tms:
            tms.return_value.list_ndr.side_effect = lambda: iter(ndrs)
            self.assertEqual(self.client.get("/api/cron/contact").status_code, 404)
            url = "/api/cron/contact?token=secret"
            self.assertEqual(self.client.get(url).json()["started"], 2)
            self.assertEqual(self.client.get(url).json()["started"], 1)
            self.assertEqual(self.client.get(url).json()["started"], 0)
        chat = Conversation.objects.first()
        link = "/c/" + signing.dumps(chat.id, salt="chat-link")
        self.assertContains(self.client.get(link), "history")
        self.assertEqual(self.client.get("/api/chat/poll").status_code, 200)
        self.assertEqual(self.client.get("/c/forged").status_code, 404)
