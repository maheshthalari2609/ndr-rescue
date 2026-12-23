import unittest

from agent.privacy import mask
from agent.understand import understand


class UnderstandTests(unittest.TestCase):
    def test_stop_opts_out(self):
        self.assertEqual(understand("STOP")["action"], "opt_out")

    def test_angry_stop_is_not_opt_out(self):
        self.assertEqual(understand("stop wasting my time")["action"], "close_politely")

    def test_day_after_tomorrow(self):
        result = understand("parso shaam ko bhej do")
        self.assertEqual((result["day_offset"], result["slot"]), (2, "evening"))

    def test_no_discounts(self):
        self.assertEqual(understand("Discount do toh le lunga")["action"], "no_promise")

    def test_phone_is_masked(self):
        self.assertEqual(mask("call 98765 43210"), "call [PHONE]")


if __name__ == "__main__":
    unittest.main()
