"""Tricky messages that are not in the sample conversations."""
import unittest
from datetime import date

from agent.brands import BRANDS
from agent.conversation import reply, start
from agent.fake_tms import FakeTMS
from agent.understand import understand

TODAY = date(2026, 12, 24)      # a Thursday


class HiddenCases(unittest.TestCase):
    def check(self, message, **wanted):
        got = understand(message, TODAY)
        for key, value in wanted.items():
            self.assertEqual(got.get(key), value, f"{message!r} -> {got}")

    def test_days(self):
        for message, offset in [
                ("Saturday morning", 2), ("shanivar ko subah", 2), ("शनिवार सुबह", 2),
                ("சனி காலை", 2), ("on 26th evening", 2), ("26 tarikh ko shaam", 2),
                ("not tomorrow, saturday morning", 2), ("aaj nahi, kal shaam", 1),
                ("kal nahi parso subah", 2), ("tmrw 5 pm", 1), ("Friday 10 am", 1),
                ("कल सुबह", 1), ("நாளை மாலை", 1)]:
            self.check(message, action="reattempt", day_offset=offset)

    def test_other_actions(self):
        self.check("please don't cancel, deliver tomorrow", action="reattempt")
        self.check("I ordered online, deliver tomorrow morning", action="reattempt")
        self.check("I will pay online", action="prepaid")
        self.check("please don't message me again", action="opt_out")
        self.check("Stop.", action="opt_out")
        self.check("unsubscribe", action="opt_out")
        self.check("nikal gaya tha main", action="redirect")
        self.check("2nd floor, 12th main road", action="redirect")

    def chat(self, *messages):
        tms = FakeTMS()
        state, _ = start({"awb": "A", "ndr_id": "N", "reason_code": "CUSTOMER_NOT_REACHABLE",
                          "address": {"city": "x"}, "brand": "B"})
        replies = [reply(state, m, tms) for m in messages]
        return tms.writes, replies

    def test_no_wrong_booking(self):
        writes, _ = self.chat("today evening", "no that is wrong, ok?")
        self.assertEqual(writes, [])
        writes, _ = self.chat("today evening", "theek hai")
        self.assertEqual(writes[0][0], "reattempt")


class BrandSettings(unittest.TestCase):
    def test_limited_brand_goes_to_ops(self):
        BRANDS["Limited"] = {"actions": ["reattempt"], "languages": ["en"]}
        self.addCleanup(BRANDS.pop, "Limited")
        tms = FakeTMS()
        state, _ = start({"awb": "A", "ndr_id": "N", "reason_code": "COD_NOT_READY",
                          "address": {"city": "x"}, "brand": "Limited",
                          "customer": {"preferred_language": "ta"}})
        self.assertEqual(state["language"], "en")
        reply(state, "I will pay online", tms)
        self.assertEqual((state["status"], tms.writes), ("needs_ops", []))


if __name__ == "__main__":
    unittest.main()
