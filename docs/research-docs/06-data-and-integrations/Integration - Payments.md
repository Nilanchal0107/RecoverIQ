---
type: integration
status: stub
owner: 
updated: 2026-11-13
tags: [integration]
---

# Integration - Payments

> **Status: stub.** Snapshot copied on 2026-11-13 from [[Research Report#5. Data and APIs|Research Report §5]]. Providers named here are candidates until this note is `locked`. Detail is in [[03 Data and APIs]].

## 1. Snapshot

- **Need:** Payment link + confirmation ([[Research Report#7a. Requirements coverage (Prescribed mode)|R9]], [[Research Report#7a. Requirements coverage (Prescribed mode)|R10]])
- **Free primary option:** Razorpay test mode + `payment_link.paid` webhook, dedupe on event ID
- **Fallback:** Cashfree sandbox; mock gateway sending signed webhooks
- **Catch:** Public HTTPS needed (no ngrok/localhost)
- **Evidence:** [[Research Report#^src-44|44]]–[[Research Report#^src-49|49]]
- **Used by:** [[R09 Payment Collection and Receipt|R9]] · [[R10 Payment Confirmation|R10]]

## 2. What we need from it

_To research._

## 3. Chosen provider and why

_To research._

## 4. Limits, quotas and cost

_To research._

## 5. Account, keys and setup steps

_Steps only. Never put a key or password in the vault._

_To research._

## 6. Requests and responses we rely on

_Exact fields, copied from the provider's documentation with a link._

_To research._

## 7. Failure modes and fallback

_To research._

## 8. Licence and permission

_The event's terms require permission for third-party APIs and datasets ([[Rules]], T&C 06)._

_To research._

## 9. Open questions

- [ ] _To research._

## Sources

- [[Research Report#5. Data and APIs|Research Report §5]]
- [[03 Data and APIs]]
