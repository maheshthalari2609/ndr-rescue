"""Practise as the customer. Nothing is sent to the real TMS.
Type quit to stop."""
from agent.conversation import reply, start
from agent.fake_tms import FakeTMS

tms = FakeTMS()
state, messages = start({"awb": "DEMO1", "ndr_id": "NDR1", "brand": "boAt",
                         "reason_code": "CUSTOMER_NOT_REACHABLE",
                         "customer": {}, "address": {"city": "Mumbai"}})
while True:
    for message in messages:
        print("AGENT:", message)
    text = input("YOU:   ")
    if text.strip().lower() == "quit":
        break
    messages = reply(state, text, tms)
    print("(would be saved to TMS:", tms.writes, ")")
