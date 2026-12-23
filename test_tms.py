import unittest
from datetime import date

import requests

from agent import tms


class Reply:
    def __init__(self, status, data=None):
        self.status_code, self.data, self.headers = status, data or {}, {}

    def json(self):
        return self.data


class FakeSession:
    """Plays back a list of replies and remembers what was sent."""
    def __init__(self, *replies):
        self.replies, self.sent = list(replies), []

    def request(self, method, url, **kwargs):
        self.sent.append(kwargs)
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return reply


def client(*replies):
    tms._calls.clear()
    session = FakeSession(*replies)
    return tms.TMSClient("test", session=session, sleep=lambda s: None), session


class TMSTests(unittest.TestCase):
    def test_lost_response_retries_with_same_key(self):
        api, session = client(requests.Timeout(), Reply(500), Reply(200))
        api.reattempt("AWB1", "NDR1", "2026-12-24", "morning")
        keys = [call["headers"]["Idempotency-Key"] for call in session.sent]
        self.assertEqual(keys, ["NDR1:reattempt"] * 3)

    def test_bad_request_is_not_retried(self):
        api, session = client(Reply(400))
        with self.assertRaises(tms.TMSError):
            api.confirm_rto("AWB1", "NDR1", "refused")
        self.assertEqual(len(session.sent), 1)

    def test_reads_every_page(self):
        api, _ = client(Reply(200, {"data": [1, 2], "next_page": 2}),
                        Reply(200, {"data": [3], "next_page": None}))
        self.assertEqual(list(api.list_ndr()), [1, 2, 3])

    def test_31st_request_waits(self):
        tms._calls.clear()
        now, waits = [0], []

        def sleep(seconds):
            waits.append(seconds)
            now[0] += seconds

        api = tms.TMSClient("k", session=object(), sleep=sleep, clock=lambda: now[0])
        for _ in range(31):
            api._wait_for_slot()
        self.assertEqual(waits, [60])

    def test_no_sunday(self):
        wednesday = date(2026, 12, 23)
        self.assertEqual(tms.reattempt_date(1, wednesday), "2026-12-24")
        self.assertIsNone(tms.reattempt_date(4, wednesday))
        self.assertIsNone(tms.reattempt_date(1, date(2026, 12, 26)))


if __name__ == "__main__":
    unittest.main()
