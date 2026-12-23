"""Client for the Dellivery TMS: rate limit, retries, pagination, safe writes."""
import time
from collections import deque
from datetime import datetime, timedelta, timezone

import requests

BASE_URL = "https://d2fx6o52qv8n2b.cloudfront.net"
IST = timezone(timedelta(hours=5, minutes=30))
_calls = {}  # api_key -> times of recent requests (shared by all clients)


class TMSError(Exception):
    def __init__(self, message, status=None):
        super().__init__(message)
        self.status = status


class TMSClient:
    def __init__(self, api_key, session=None, sleep=time.sleep, clock=time.monotonic):
        self.api_key = api_key
        self.session = session or requests.Session()
        self.sleep = sleep    # passed in so tests do not really wait
        self.clock = clock

    def _wait_for_slot(self):
        """Allow at most 30 requests in any 60 seconds."""
        times = _calls.setdefault(self.api_key, deque())
        while True:
            now = self.clock()
            while times and now - times[0] >= 60:
                times.popleft()
            if len(times) < 30:
                times.append(now)
                return
            self.sleep(60 - (now - times[0]))

    def _request(self, method, path, attempts=5, idempotency_key=None, **kwargs):
        headers = {"Authorization": f"Bearer {self.api_key}"}
        if idempotency_key:
            headers["Idempotency-Key"] = idempotency_key
        problem, status = "", None
        for attempt in range(attempts):
            self._wait_for_slot()
            delay = 2 ** attempt  # backoff: 1, 2, 4, 8 seconds
            try:
                response = self.session.request(
                    method, BASE_URL + path, headers=headers, timeout=10, **kwargs)
            except (requests.ConnectionError, requests.Timeout) as error:
                problem, status = type(error).__name__, None
            else:
                status = response.status_code
                if status < 400:
                    return response.json()
                if status == 429:
                    delay = int(response.headers.get("Retry-After", delay))
                elif status < 500:
                    # our request is wrong, so repeating it will not help
                    raise TMSError(f"{method} {path}: {status}", status)
                problem = str(status)
            if attempt < attempts - 1:
                self.sleep(delay)
        raise TMSError(f"{method} {path} failed: {problem}", status)

    # ---- reads ----
    def list_ndr(self, status="open"):
        page = 1
        while page:
            data = self._request("GET", "/v1/ndr", params={
                "status": status, "page": page, "per_page": 50})
            # the docs do not name the list field, so take the list in the reply
            yield from next((v for v in data.values() if isinstance(v, list)), [])
            page = data.get("next_page")

    def get_ndr(self, awb):
        return self._request("GET", "/v1/ndr", params={"awb": awb})

    def get_shipment(self, awb):
        return self._request("GET", f"/v1/shipments/{awb}")

    def check_pincode(self, pincode):
        return self._request("GET", f"/v1/pincodes/{pincode}")

    # ---- writes: every retry sends the SAME Idempotency-Key ----
    def _write(self, awb, action, ndr_id, body, extra=""):
        key = f"{ndr_id}:{action}{extra}"
        return self._request("POST", f"/v1/shipments/{awb}/{action}",
                             idempotency_key=key, json=body)

    def reattempt(self, awb, ndr_id, date, slot, note=""):
        return self._write(awb, "reattempt", ndr_id,
                           {"date": date, "slot": slot, "note": note})

    def update_address(self, awb, ndr_id, line1, landmark, city, pincode):
        body = {"line1": line1, "landmark": landmark, "city": city,
                "pincode": pincode}
        return self._write(awb, "address", ndr_id, body, extra=f":{pincode}")

    def switch_to_prepaid(self, awb, ndr_id):
        return self._write(awb, "payment-mode", ndr_id, {"mode": "prepaid"})

    def confirm_rto(self, awb, ndr_id, reason):
        return self._write(awb, "rto", ndr_id, {"reason": reason})

    def opt_out(self, awb, ndr_id):
        return self._write(awb, "opt-out", ndr_id, {})


def reattempt_date(day_offset, today=None):
    """Date string for a re-attempt, or None if the TMS would not allow it."""
    today = today or datetime.now(IST).date()
    date = today + timedelta(days=day_offset)
    if not 0 <= day_offset <= 3 or date.weekday() == 6:  # 6 = Sunday
        return None
    return date.isoformat()
