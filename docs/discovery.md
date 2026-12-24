# Discovery note: Dellivery NDR Rescue

## Problem
Dellivery ships for 2,000 D2C brands. About 18% of cash-on-delivery (COD) orders fail on the first attempt. Each failure that becomes a return (RTO) costs the brand ₹150 to ₹200 in two-way freight, and brands are leaving over RTO rates.

## Users
| User | What they need |
|---|---|
| Customer | Fix the delivery quickly, in their own language, without a phone call |
| Dellivery ops team | See every case, step in when needed, not call everyone by hand |
| D2C brand | Fewer returns, no promises made in its name |

## Today's process
1. A delivery attempt fails and the TMS records an NDR with a reason.
2. A 40-person desk in Gurugram calls customers from a spreadsheet.
3. They reach about 35%, usually after the shipment is already marked for return.

## Success in 4 weeks (client's targets)
| Metric | How it is measured | Target |
|---|---|---|
| RTO rate on pilot brands | Failed COD shipments that end as returns | From 31% to below 24% |
| Re-attempt success | Re-attempts delivered, divided by re-attempts booked | Above 70% |
| Median time to resolve | From first message to saved outcome | Under 2 hours |

I would also watch reply rate (against today's 35%), wrong write-backs (target zero) and cost per rescued shipment (ops wants a reason if above ₹10). The agent uses no paid AI model, so model cost is ₹0; real WhatsApp fees and hosting still need to be added.

The console's "rescued %" counts fixes saved to the TMS, not parcels delivered. RTO rate and re-attempt success need the later delivery status.

## In scope
- WhatsApp-style web chat in English, Hinglish, Hindi and Tamil.
- Outcomes: new delivery slot, corrected address with pincode check, switch to prepaid, confirmed return, opt-out.
- Customer confirms before a booking, address change or return is saved.
- One reminder, then hand over to ops.
- Ops console with filters, takeover, timeline and metrics.
- TMS client with rate limiting, retries, pagination and idempotency keys.

## Not in scope, and why
| Left out | Reason |
|---|---|
| Real WhatsApp | The brief allows a web chat; the flow can be tested without it |
| LLM for understanding | Rules are predictable and send no customer data outside; the cost is that unusual phrasing is missed |
| Automatic outreach within 30 minutes | **Client asked for this; not built yet.** The demo starts a chat on request. Next step is a scheduled job that polls open NDRs, because the webhook drops events |
| Refunds and discounts | The agent must never promise them |
| Voice calls | Bonus item, after the core works |

## Risks
| Risk | Effect | What limits it |
|---|---|---|
| Message misunderstood | Wrong reschedule | Customer confirms first; unclear messages are asked again |
| TMS saves a write but the reply is lost | Double reschedule | Every retry uses the same idempotency key |
| TMS is down | Customer thinks it is booked | Agent hands to ops and does not say "done" |
| Personal data in logs | Privacy harm | Phone numbers are masked; addresses are not yet masked in the chat history |
| Customer does not want messages | Complaints | "STOP" opts out |
| Free hosting sleeps | Slow first reply, late reminders | Paid server and a scheduled job in a real rollout |

## Week 1 of a real rollout
Start with one brand and a small share of NDRs, keep the rest on manual calls for comparison, and read a sample of chats daily. Measure reply rate, wrong write-backs, hand-overs to ops and re-attempt success.
