from unittest.mock import patch

from django.test import TestCase, override_settings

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
