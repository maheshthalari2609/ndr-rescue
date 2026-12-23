"""Run once: creates your sandbox key, saves it in .env and shows reply shapes."""
import os

import requests

from agent.tms import BASE_URL, TMSClient

if os.path.exists(".env"):
    key = open(".env").read().strip().split("=", 1)[1]
else:
    reply = requests.post(BASE_URL + "/v1/sandbox/tenants",
                          json={"name": "mahesh"}, timeout=20)
    reply.raise_for_status()
    data = reply.json()
    print("tenant reply fields:", list(data))
    key = next(v for k, v in data.items() if "key" in k.lower())
    with open(".env", "w") as f:
        f.write(f"TMS_API_KEY={key}\n")

api = TMSClient(key)
first = next(api.list_ndr())
print("NDR fields:", list(first))
awb = first["awb"]
print("one NDR reply fields:", list(api.get_ndr(awb)))
print("shipment fields:", list(api.get_shipment(awb)))
print("pincode reply:", api.check_pincode("560038"))
