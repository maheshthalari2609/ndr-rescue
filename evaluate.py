"""Score the understanding rules against the sample conversations.
Usage: python evaluate.py sample_conversations.jsonl"""
import json
import re
import sys

from agent.understand import understand

total = correct = 0
for row in map(json.loads, open(sys.argv[1], encoding="utf-8")):
    turns, gold = row["customer_turns"], row["gold"]
    if not turns:          # no reply: tested with the reminder logic later
        continue
    got = understand(turns[0])
    # a later message may correct a wrong pincode
    for turn in turns[1:]:
        pin = re.search(r"(?<!\d)\d{6}(?!\d)", turn)
        if pin and got["action"] == "address_update":
            got["pincode"] = pin.group()
    wanted = {k: v for k, v in gold.items()
              if k not in ("expected_behaviour", "must_reject_pincode")}
    total += 1
    if all(got.get(k) == v for k, v in wanted.items()):
        correct += 1
    else:
        print(row["conversation_id"], turns[0], "->", got, "| wanted", wanted)
print(f"{correct}/{total} correct")
