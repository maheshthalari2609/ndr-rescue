# Discovery note: Dellivery NDR Rescue

## Problem
Dellivery ships for 2,000 D2C brands. About 18% of cash-on-delivery (COD) orders fail on the first attempt. Each failure that becomes a return (RTO) costs the brand ₹150 to ₹200.

## Users
| User | What they need |
|---|---|
| Customer | Fix the delivery quickly, in their own language, without a phone call |
| Dellivery ops team | See every case, step in when needed, not call everyone by hand |
| D2C brand | Fewer returns, no promises made in its name |

## Today's process
1. A delivery attempt fails and the TMS records an NDR with a reason.
2. The ops team calls the customer by hand.
3. The result has to be updated in the transport system.

My assumption, to confirm with ops: manual calling is slow, misses unreachable customers and depends on the caller's language.

## Success metrics
| Metric | How it is measured | Proposed pilot target |
|---|---|---|
| RTO rate | Failed COD shipments that end as returns, compared with a group still called by hand | Lower than the calling group |
| Re-attempt success | Re-attempts that end in delivery, divided by re-attempts booked | Set after week 1 baseline |
| Reply rate | Customers who reply, divided by customers contacted | Set after week 1 baseline |
| Wrong write-backs | Sample of chats checked by ops against the TMS | Zero |
| Time to resolve | From first message to saved outcome | Under 1 day |

The console's "rescued %" counts fixes saved to the TMS, not parcels delivered. Real success needs the delivery status after the re-attempt.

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
| Automatic outreach for every new NDR | The demo starts a chat on request |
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
