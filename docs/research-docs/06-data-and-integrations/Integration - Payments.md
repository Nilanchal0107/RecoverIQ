---
type: integration
status: locked
owner: AI
updated: 2026-12-06
tags: [integration]
---

# Integration - Payments

> **Status: locked (2026-12-06, wave 5 grilling sitting, [[Decision Log]]).** Owner decisions are recorded below; questions only a teammate or an outsider can answer were moved out under the lock rule in [[Conventions]] §4. Change it only through that section's change process.

## 1. Snapshot

- **Need:** Payment link + confirmation ([[Research Report#7a. Requirements coverage (Prescribed mode)|R9]], [[Research Report#7a. Requirements coverage (Prescribed mode)|R10]])
- **Free primary option:** Razorpay test mode + `payment_link.paid` webhook, dedupe on event ID
- **Fallback:** a second teammate's Razorpay test account; mock gateway sending signed webhooks
- **Catch:** Public HTTPS needed (no ngrok/localhost); **only 30 payment links per business in test mode** [[Research Report#^src-45|45]]
- **Evidence:** [[Research Report#^src-44|44]]–[[Research Report#^src-49|49]] · [[Sources#^src-179|179]]
- **Used by:** [[R09 Payment Collection and Receipt|R9]] · [[R10 Payment Confirmation|R10]]

## 2. What we need from it

- Create a payment link for one instalment and show it to the borrower (agent's phone shows it as a link or QR; nudges carry it) ([[R09 Payment Collection and Receipt|R9]]).
- A signed, server-to-server confirmation that the link was paid, so the case moves to paid only on gateway confirmation, exactly once ([[R10 Payment Confirmation|R10]]).
- A way to fetch link status when webhooks fail (reconciliation poller).
- Test credentials that make a payment succeed or fail on demand, for the demo.

## 3. Chosen provider and why

**Razorpay test mode** (decided 2026-12-06, [[Decision Log]]; Cashfree dropped).

- Test mode works "without KYC completion"; live mode needs KYC (24–48 h) [[Research Report#^src-44|44]].
- `reference_id` must be unique per link, so a retry of "create link" for the same instalment is rejected instead of making a second link [[Research Report#^src-45|45]].
- Webhooks are HMAC-SHA256 signed and carry a per-event ID header for dedupe [[Research Report#^src-47|47]][[Sources#^src-179|179]].

## 4. Limits, quotas and cost

| Item | Value | Source |
|---|---|---|
| Cost in test mode | ₹0; no money moves | [[Research Report#^src-48\|48]] |
| Payment links in test mode | **30 per business** | [[Research Report#^src-45\|45]] |
| UPI Payment Links (`upi_link: true`) | **Not supported in test mode**; use standard links | [[Research Report#^src-45\|45]] |
| Minimum amount | 100 paise (₹1) | [[Research Report#^src-45\|45]] |
| Link validity | Default and maximum 6 months; `expire_by` must be at least 15 min in the future | [[Research Report#^src-45\|45]] |
| `reference_id` | Unique per link, max 40 characters | [[Research Report#^src-45\|45]] |
| `notes` | Max 15 pairs, 256 characters each | [[Research Report#^src-45\|45]] |
| Webhook response timeout | 5 s | [[Sources#^src-179\|179]] |
| Webhook retries | Exponential backoff for 24 h, then the webhook is disabled until re-enabled in the Dashboard | [[Sources#^src-179\|179]][[Research Report#^src-83\|83]] |
| Webhook URL | Public URL, ports 80/443 only, TLS 1.2+ | [[Sources#^src-179\|179]] |
| API rate limit in test mode | Not stated in the pages read | — |

The 30-link cap means the demo cannot create a link for every seeded case: links are created lazily ([[R09 Payment Collection and Receipt|R9]]-BR2) and expired after use, and a second teammate's test account is the backup.

## 5. Account, keys and setup steps

_Steps only. Never put a key or password in the vault._

1. Sign up at Razorpay; stay in **Test Mode** (no KYC needed) [[Research Report#^src-44|44]].
2. Generate test API keys (they start `rzp_test_`) [[Research Report#^src-44|44]]. Store them as environment variables on the server only.
3. Dashboard → Webhooks: add the public HTTPS URL of `/webhooks/razorpay`, set a webhook secret, subscribe to `payment_link.paid`, `payment_link.partially_paid`, `payment_link.expired`, `payment_link.cancelled` [[Research Report#^src-46|46]].
4. No tunnel: webhooks point only at the Azure host ([[Integration - Hosting]]); local development replays saved webhook payloads (decided 2026-12-06).

## 6. Requests and responses we rely on

**Create link:** `POST https://api.razorpay.com/v1/payment_links/`, HTTP Basic auth with key ID and key secret, JSON body [[Research Report#^src-45|45]]:

| Field | Use |
|---|---|
| `amount` | Integer, paise |
| `currency` | `INR` |
| `reference_id` | Our instalment or attempt ID (≤ 40 chars, unique) |
| `description` | ≤ 2048 chars |
| `customer` | `name`, `email`, `contact` (8–14 chars) |
| `notify` | `{sms, email}`; `false` = we send the link ourselves (our nudges, [[R08 Digital Nudges\|R8]]) |
| `expire_by` | Unix seconds |
| `callback_url`, `callback_method` | Optional; method must be `get` |
| `notes` | Our case ID, for reconciliation |

Response fields we keep: `id` (`plink_…`), `short_url`, `status` (`created`, `partially_paid`, `expired`, `cancelled`, `paid`), `amount_paid`, `reference_id` [[Research Report#^src-45|45]].

**Webhook `payment_link.paid`** [[Research Report#^src-46|46]]:

| Path in payload | Meaning |
|---|---|
| `event` | `payment_link.paid` |
| `payload.payment.entity.id` | Payment ID (`pay_…`) |
| `payload.payment.entity.amount`, `.status` (`captured`), `.method` | Amount in paise, state, method |
| `payload.payment_link.entity.id` | Link ID (`plink_…`) |
| `payload.payment_link.entity.reference_id` | Our instalment ID |
| `payload.payment_link.entity.status`, `.amount_paid` | `paid`, paid amount |
| `payload.order.entity.id` | Order ID |

**Signature check** [[Research Report#^src-47|47]]: header `X-Razorpay-Signature` = HMAC-SHA256 of the **raw request body** with the webhook secret as key. Verify before parsing; never re-serialise the body. After rotating the secret, retries of older events must still validate with the old secret.

**Dedupe:** header `x-razorpay-event-id`, "unique per event" [[Sources#^src-179|179]]. Store it under a UNIQUE key in the same transaction as the ledger post ([[R10 Payment Confirmation|R10]]).

**Test payments:** UPI ID `success@razorpay` succeeds, `failure@razorpay` fails. In test mode, cancelling a payment results in a successful payment [[Research Report#^src-48|48]].

**Fetch link (poller):** `GET /v1/payment_links/:id`; the `payments` array lists captured payments (null until the first), with `amount_paid` [[Sources#^src-210|210]]. **Cancel:** `POST /v1/payment_links/:id/cancel`, only while the link is `created` [[Sources#^src-211|211]]. **Partial payments:** `accept_partial` defaults to `false` [[Sources#^src-212|212]]. How the poller and cancel are used: [[R10 Payment Confirmation|R10]]-BR4, [[R09 Payment Collection and Receipt|R9]]-BR2 (proposals).

## 7. Failure modes and fallback

| Failure | What Razorpay does | Our handling |
|---|---|---|
| Same event delivered twice | At-least-once delivery [[Sources#^src-179\|179]] | UNIQUE on event ID; second insert is a no-op |
| Events out of order | Possible [[Sources#^src-179\|179]] | State changes only forward; `paid` is final |
| Our server slow (> 5 s) or down | Marked timeout; retried for 24 h, then webhook disabled [[Sources#^src-179\|179]] | Return 2xx fast and post in the same request only if it fits; poller reconciles; check webhook health before each demo |
| Duplicate `reference_id` | Create rejected: "payment link creation with reference ID already attempted" [[Research Report#^src-45\|45]] | Treat as "already created"; look the link up |
| 30-link test cap reached | Create fails | Switch to the second teammate's test account |
| Razorpay unreachable on demo day | — | Mock gateway that sends the same signed payload, labelled simulated |

## 8. Licence and permission

_The event's terms require permission for third-party APIs and datasets ([[Rules]], T&C 06)._

- Razorpay test mode is free and needs no KYC [[Research Report#^src-44|44]]. No terms-of-use review done yet.
- Permission from the organisers for third-party APIs: not yet asked. Covered by [[Compliance Rules Register#CR-23 Hackathon originality, IP and third-party attribution|CR-23]].

## 9. Open questions

- [x] 30 payment links per business in test mode [[Research Report#^src-45|45]]: create lazily ([[R09 Payment Collection and Receipt|R9]]-BR2), expire after use, and keep a second teammate's test account as backup. Whether cancelled links still count is not stated; the backup account covers it (decided 2026-12-06).
- [x] Fetch-payment-link endpoint for the poller: `GET /v1/payment_links/:id` [[Sources#^src-210|210]] (2026-12-05).
- [x] Fetch links by `reference_id`: `GET /v1/payment_links/` filters on `reference_id` (at most 40 characters) [[Sources#^src-222|222]].
- [x] Rate limits on webhooks or the fetch API: not stated in the pages read (2026-12-06). The poller runs every 5 minutes ([[R10 Payment Confirmation|R10]]-BR4), so volume is low.
- [x] Cashfree sandbox: dropped; no second gateway in v1 (decided 2026-12-06).
- [x] Tunnel: none; webhooks go to the Azure host and local development replays saved payloads (decided 2026-12-06).

## Sources

- [[Research Report#5. Data and APIs|Research Report §5]]
- [[03 Data and APIs]]
- [[Research Report#^src-44|44]]–[[Research Report#^src-49|49]] · [[Research Report#^src-83|83]] · [[Sources#^src-179|179]]
