---
type: integration
status: locked
owner: AI
updated: 2026-12-07
tags: [integration]
---

# Integration - Email

> **Status: locked (2026-12-06, wave 5 grilling sitting, [[Decision Log]]).** Owner decisions are recorded below; questions only a teammate or an outsider can answer were moved out under the lock rule in [[Conventions]] §4. Change it only through that section's change process.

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

**Brevo** transactional API (decided 2026-12-06, [[Decision Log]]).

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
2. Authenticate the team's free student domain in Brevo (GitHub Student Developer Pack, held by a teammate, name not recorded) [[Sources#^src-217|217]]; if that fails, a single verified sender address.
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

**Unsubscribe** (added 2026-12-07): `unsubscribed` is a transactional webhook event with `message-id` and `ts_event` [[Sources#^src-251|251]]. Whether Brevo adds an unsubscribe link or `List-Unsubscribe` header to transactional email by itself is **not confirmed** (its help articles could not be read). We do not rely on it: every email carries our own signed unsubscribe link ([[API Contracts]] `O102`). Standard headers cannot be set through the send call's `headers` field [[Sources#^src-252|252]].

**Webhook event values** [[Sources#^src-198|198]]: `request` (sent), `delivered`, `deferred`, `soft_bounce`, `hard_bounce`, `blocked`, `invalid_email`, `error`, `spam`, `opened`, `unique_opened`, `click`, `unsubscribed`. Payload fields beyond `event` not yet copied.

## 7. Failure modes and fallback

| Failure | Handling |
|---|---|
| Daily cap reached | Queue until next day; switch the adapter to Resend |
| Hard bounce | Mark the address bad on the borrower record; stop email nudges to it |
| Unsubscribe | Stop email nudges for that borrower |
| Lands in spam | Send from the authenticated student domain; in the demo only team inboxes receive email |

## 8. Licence and permission

_The event's terms require permission for third-party APIs and datasets ([[Rules]], T&C 06)._

- Free plans of a commercial service; terms not read in full.
- Recipients are team members; no real borrowers ([[Assumptions#AS6 Data|AS6]]).

## 9. Open questions

- [x] Free-plan limit and branding: 300 emails a day, no roll-over, and a "Sent with Brevo" badge on every Free-plan email [[Sources#^src-216|216]]. The badge is accepted: email is the third channel and goes only to team inboxes in the demo (decided 2026-12-06).
- [x] Own domain: the team's free student `.me` domain [[Sources#^src-217|217]], held by a teammate (name not recorded); the same domain serves HTTPS ([[Integration - Hosting]]). Whether a single verified address works on the Free plan was not confirmed and is only the fallback.
- [x] Webhooks: secured by a bearer token in the `auth` object (or URL credentials / custom headers); there is no payload signature, so the endpoint checks the token. Payload: `event` (`request` means sent), `message-id`, `ts_event` (seconds, UTC). Brevo sends no unique event ID, so dedupe on `message-id` + `event` [[Sources#^src-230|230]].

## Sources

- [[Research Report#5. Data and APIs|Research Report §5]]
- [[03 Data and APIs]]
- [[Research Report#^src-54|54]] · [[Research Report#^src-55|55]] · [[Sources#^src-197|197]] · [[Sources#^src-198|198]] · [[Sources#^src-251|251]] · [[Sources#^src-252|252]]
