---
type: integration
status: researching
owner: AI
updated: 2026-12-05
tags: [integration]
---

# Integration - Email

> **Status: researching.** Wave 1 research of 2026-12-05 ([[Technical Research Plan]]). Facts below are sourced; anything marked **Proposal** waits for the owner. Not a specification until `locked`.

## 1. Snapshot

- **Need:** Email nudge ([[Research Report#7a. Requirements coverage (Prescribed mode)|R8]]) and receipts ([[R09 Payment Collection and Receipt|R9]])
- **Free primary option:** Brevo free plan (300/day ⚠ not re-confirmed)
- **Fallback:** Resend free plan (100/day, 3,000/month)
- **Catch:** Sender verification; free-plan limits
- **Evidence:** [[Research Report#^src-54|54]][[Research Report#^src-55|55]] · [[Sources#^src-197|197]][[Sources#^src-198|198]]
- **Used by:** [[R08 Digital Nudges|R8]] · [[R09 Payment Collection and Receipt|R9]]

## 2. What we need from it

- Send a reminder or receipt email with a payment link from the server.
- Delivery events (delivered, bounced) back to the case log.
- Free for the demo volume (a few hundred emails at most).

## 3. Chosen provider and why

**Brevo** transactional API (candidate from the Research Report; owner to confirm).

- Simple REST send with an `api-key` header and a `messageId` back [[Sources#^src-197|197]].
- Webhooks for `delivered`, `hard_bounce`, `soft_bounce`, `blocked` and more [[Sources#^src-198|198]].
- Free plan sends 300 a day per the 2026-11 research [[Research Report#^src-54|54]]; the help page returned 403 on 2026-12-05, so this is not re-confirmed.

Resend is the fallback: free plan 3,000 emails a month, **100 a day**, 3 custom domains, 1 webhook endpoint, DKIM/SPF/DMARC included [[Research Report#^src-55|55]].

## 4. Limits, quotas and cost

| Item | Brevo | Resend |
|---|---|---|
| Free volume | 300/day ⚠ [[Research Report#^src-54\|54]] | 3,000/month, 100/day [[Research Report#^src-55\|55]] |
| Recipients per request | Max 2,000 total; 99 per message version [[Sources#^src-197\|197]] | not checked |
| API rate limit | Not stated on the page read | not checked |
| Branding on free emails | Not confirmed | not checked |
| Cost | ₹0 | ₹0 |

## 5. Account, keys and setup steps

_Steps only. Never put a key or password in the vault._

1. Create a Brevo account; create an API key; keep it in the server's environment only.
2. Verify a sender address or domain (exact free-plan rule not confirmed; open question).
3. Add a transactional webhook pointing at our API for `delivered`, `hard_bounce`, `soft_bounce`, `blocked`, `error` [[Sources#^src-198|198]].

## 6. Requests and responses we rely on

**Send** [[Sources#^src-197|197]]: `POST https://api.brevo.com/v3/smtp/email`, header `api-key`.

| Field | Note |
|---|---|
| `sender` | `{ email, name? }`; required when no `templateId` |
| `to` | `[{ email, name }]` |
| `subject` | Required when no `templateId` |
| `htmlContent` | Required when no `templateId` |
| `textContent`, `replyTo`, `tags`, `params`, `headers` | Optional |

Response `201`: `messageId` [[Sources#^src-197|197]].

**Webhook event values** [[Sources#^src-198|198]]: `request` (sent), `delivered`, `deferred`, `soft_bounce`, `hard_bounce`, `blocked`, `invalid_email`, `error`, `spam`, `opened`, `unique_opened`, `click`, `unsubscribed`. Payload fields beyond `event` not yet copied.

## 7. Failure modes and fallback

| Failure | Handling |
|---|---|
| Daily cap reached | Queue until next day; switch the adapter to Resend |
| Hard bounce | Mark the address bad on the borrower record; stop email nudges to it |
| Unsubscribe | Stop email nudges for that borrower |
| Lands in spam (no own domain) | Open question below |

## 8. Licence and permission

_The event's terms require permission for third-party APIs and datasets ([[Rules]], T&C 06)._

- Free plans of a commercial service; terms not read in full.
- Recipients are team members; no real borrowers ([[Assumptions#AS6 Data|AS6]]).

## 9. Open questions

- [ ] Re-confirm Brevo's free-plan daily limit and whether free emails carry Brevo branding (help page 403 on 2026-12-05).
- [ ] Do we need our own domain for sender verification? A domain is not free; budget is ₹0. Check whether a single verified sender address is enough on Brevo's free plan.
- [ ] Webhook payload fields and how Brevo webhooks are authenticated.

## Sources

- [[Research Report#5. Data and APIs|Research Report §5]]
- [[03 Data and APIs]]
- [[Research Report#^src-54|54]] · [[Research Report#^src-55|55]] · [[Sources#^src-197|197]] · [[Sources#^src-198|198]]
