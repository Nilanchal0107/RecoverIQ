---
type: concept
tags: [api, payments, architecture]
created: 2026-11-09
updated: 2026-11-09
source: https://razorpay.com/docs/webhooks/
status: seed
---

# Idempotency and Webhooks

> A **webhook** is the payment gateway calling *your* server to say "this was paid". **Idempotency** means handling the same message twice has the same effect as handling it once.

## The problem
A borrower pays ₹5,000. The gateway's webhook arrives, the network hiccups, and the gateway sends it again. A careless server records ₹10,000. Or an agent taps "paid" before the money has actually arrived, the payment then fails, and the case shows "closed" anyway.

## The root cause
Networks retry. Payment gateways like Razorpay say plainly that the same event can be delivered more than once. And a person's claim that a payment was made is not proof that it was.

## The idea
1. **The gateway is the only source of truth for "paid".** A case moves to PAID only inside the webhook handler, never when someone taps a button.
2. **Verify the signature:** compute an HMAC-SHA256 of the raw request body with your webhook secret, and compare it to the signature header. This proves the message really came from the gateway.
3. **Deduplicate:** save each event ID (Razorpay sends `x-razorpay-event-id`) in a table with a UNIQUE constraint. If the insert fails, you've already handled that event.
4. **One payment link per instalment:** Razorpay rejects a reused `reference_id`, so the same dues can't get two live links.

```java
@Transactional
public void onWebhook(String eventId, String rawBody, String signature) {
    if (!hmacSha256(rawBody, secret).equals(signature)) throw new SecurityException("bad signature");
    if (!processedEvents.insertIfAbsent(eventId)) return;     // already handled → do nothing
    Payment p = parse(rawBody);
    ledger.post(p);                                            // posts exactly once
    caseService.markPaidIfFullyCovered(p.caseId());
    receiptService.send(p);                                    // instant receipt
}
```

Analogy: a ticket checker who stamps each ticket. A stamped ticket shown again doesn't get you in twice.

**Demo gotcha:** webhooks can't reach `localhost`, and Razorpay blocks ngrok.io. Use a public host or a tunnel like zrok.

## Where it shows up
- [[Loan Collections in India]] · RecoverIQ R9, R10 · [[Offline-First Sync]] (the same trick for sync pushes)

## Related
[[Event-Driven Architecture]]: the loop guard there is the same kind of "don't do it twice" check

## Where I learned this
[[03 Data and APIs|Data and API research notes]]
