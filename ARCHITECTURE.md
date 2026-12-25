# Architecture

    TMS (NDR feed) -> Django app -> web chat (customer)
          ^              |      \-> ops console (/ops)
          |-- write-back-|
                         v
              Postgres (Neon), SQLite locally

## Parts
| File | Job |
|---|---|
| `agent/understand.py` | One message to a structured action, plain rules |
| `agent/conversation.py` | Collect details, confirm, save |
| `agent/messages.py` | Replies in each language |
| `agent/brands.py` | Tone, allowed actions and languages per brand |
| `agent/tms.py` | TMS calls: rate limit, retries, pagination, idempotency |
| `agent/privacy.py` | Hides phone numbers and addresses |
| `web/views.py` | Chat API and the judges' test hooks |
| `web/console.py` | Ops console and metrics |
| `web/outreach.py` | Scheduled job: new chats for new NDRs |
| `web/reminders.py` | One reminder, then hand to ops |
| `web/models.py` | One row per conversation: state, messages, timeline |

## Data model
One table, `Conversation`, one row per chat. One shipment can have several rows.

| Field | Holds |
|---|---|
| `id` | Chat number |
| `state` (JSON) | `awb`, `ndr_id`, `reason`, `status`, `language`, `brand`, `draft` (details being collected), `confirming`, `reminded`, `auto` |
| `tms_api_key` | Sandbox key this chat writes with |
| `messages` (JSON) | The chat, with phone numbers and addresses hidden |
| `events` (JSON) | Timeline entries `{at, text}` |
| `created`, `resolved_at` | Used for time to resolve |

Statuses: `open`, `resolved`, `needs_ops`, `human`, `closed`, `opted_out`. The shipment timeline joins all rows with the same `awb`.

## Decisions and trade-offs
- **Rules, not an LLM:** predictable, free, and no customer data leaves the server. Unusual phrasing is asked again.
- **Confirm before booking, address change or return:** one extra message prevents wrong writes. STOP acts at once.
- **Idempotency key built from NDR id and action:** a retry after a lost reply cannot book twice.
- **Never say "done" unless the TMS accepted it:** otherwise the case goes to ops.
- **Polling instead of webhooks:** the TMS engineer said the webhook drops events.

## For a real rollout
Real WhatsApp, a queue to contact every NDR at full volume, delivery-status tracking for RTO rate, and per-person ops logins.
