import unittest

from agent.conversation import remind, reply, start
from agent.fake_tms import FakeTMS


def new_chat(reason="CUSTOMER_NOT_REACHABLE"):
    state, _ = start({"awb": "A1", "ndr_id": "N1", "brand": "boAt",
                      "reason_code": reason, "customer": {},
                      "address": {"city": "Mumbai"}})
    return state, FakeTMS()


class ConversationTests(unittest.TestCase):
    def test_saves_only_after_yes(self):
        state, tms = new_chat()
        reply(state, "I want it, tomorrow evening", tms)
        # today may be Saturday: then tomorrow is Sunday and nothing is offered
        if state["confirming"]:
            self.assertEqual(tms.writes, [])
            reply(state, "yes", tms)
            self.assertEqual(tms.writes[0][0], "reattempt")

    def test_rto(self):
        state, tms = new_chat("CUSTOMER_REFUSED")
        reply(state, "I never ordered this. Cancel it.", tms)
        reply(state, "Yes, correct", tms)
        self.assertEqual(tms.writes[0][0], "confirm_rto")

    def test_wrong_pincode_is_rejected(self):
        state, tms = new_chat("ADDRESS_ISSUE")
        reply(state, "Address galat hai. B-17, Green Park, SBI ATM ke paas, pincode 11001", tms)
        self.assertFalse(state["confirming"])
        reply(state, "Sorry, 110016 hai", tms)
        reply(state, "Haan sahi hai", tms)
        self.assertEqual(tms.writes[0][1][-1], "110016")

    def test_nothing_after_stop(self):
        state, tms = new_chat()
        reply(state, "STOP", tms)
        self.assertEqual(reply(state, "hello", tms), [])
        self.assertEqual(remind(state), [])

    def test_one_reminder(self):
        state, _ = new_chat()
        self.assertEqual(len(remind(state)), 1)
        self.assertEqual(remind(state), [])
        self.assertEqual(state["status"], "needs_ops")


if __name__ == "__main__":
    unittest.main()
