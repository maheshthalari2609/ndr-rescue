# Dellivery NDR Rescue

A WhatsApp-style agent that rescues failed cash-on-delivery shipments and writes the result back to the TMS.

- Live demo: https://ndr-rescue-s3hr.onrender.com
- Ops console: https://ndr-rescue-s3hr.onrender.com/ops
- Test login: the console password is given in the submission form (not stored in this public repo).
- Free hosting sleeps when idle, so the first request can take about a minute.

Try it: open the demo, click **Start chat**, type `kal subah`, then `haan`.

## Run locally
    pip install -r requirements.txt
    copy .env.example .env      (Linux/Mac: cp) and fill in the values
    python manage.py migrate
    python manage.py runserver

## Tests
    python manage.py test web
    python test_conversation.py
    python test_hidden.py
    python test_tms.py
    python tests.py
    python evaluate.py sample_conversations.jsonl    (file from the pilot pack)

On 24 Dec all 279 sample conversations with customer replies reached the expected outcome. The rules were written with this kind of data in mind, so unseen phrasing may do worse.

## Feature status
| Item | Status |
|---|---|
| M1 Discovery note | Done, `docs/discovery.md` |
| M2 TMS integration | Done: retries with backoff, rate limit, pagination, idempotency keys |
| M3 Conversation agent | Done: four languages, pincode check, confirmation, one reminder |
| M4 Write-back and timeline | Done |
| M5 Ops console | Done: filters, chat view, takeover, metrics |
| M6 Safety | Done: phone numbers and addresses hidden in stored chats and timeline, no third-party AI, no promises, STOP |
| Contact every NDR within 30 minutes (client brief) | Partly: a scheduler creates chats for new NDRs (5 per run, 100 cap). Web demo only, nothing is sent to a phone; open a chat from the console's customer link |
| G1 Eval harness and cost | `evaluate.py`; console shows cost per rescue = agent messages x `MESSAGE_COST_INR` / rescued (0 for web chat; hosting not included) |
| G2 Per-brand settings | `agent/brands.py`: tone, allowed actions, languages. Only tone differs for the demo brands (boAt, Sugar Cosmetics) |

## Bonus features
- Pincode serviceability check before an address is saved (try an unserved pincode on an address case).
- Replies in Tamil script and Hindi (Devanagari) script.

## Known limits
- Day names, dates and "not tomorrow" are understood through word rules; unusual wording is asked again or may be misread, so every booking is confirmed first with the day name.
- Addresses are free text, so a message that looks like one is hidden completely. The address is held only until it is saved to the TMS.
- The reminder is checked when the chat page or console asks for data, as there is no background worker.
- STOP is remembered per shipment, not per phone number.
- The rate limit is counted inside one server process.

## AI usage log
I used Claude (Anthropic) for this project.

| Area | Claude's part | My part |
|---|---|---|
| Agent, TMS client, web app, console, tests | Wrote and tested much of the code | Added files, ran it, deployed, tested on the live link |
| Bugs | Found causes and wrote fixes | Reported them from live testing (for example the spelling "kaal") |
| Documents | Drafted | Reviewed |
