---
type: integration
status: researching
owner: AI
updated: 2026-12-05
tags: [integration]
---

# Integration - SMS

> **Status: researching.** Wave 1 research of 2026-12-05 ([[Technical Research Plan]]). Facts below are sourced; anything marked **Proposal** waits for the owner. Not a specification until `locked`.

## 1. Snapshot

- **Need:** SMS nudge ([[Research Report#7a. Requirements coverage (Prescribed mode)|R8]])
- **Free primary option:** Android SMS gateway (`capcom6` / SMS Gateway for Android) on a team phone
- **Fallback:** Logged mock
- **Catch:** Not DLT-compliant; demo only, team phones only
- **Evidence:** [[Research Report#^src-52|52]][[Research Report#^src-12|12]][[Research Report#^src-53|53]] · [[Sources#^src-194|194]]
- **Used by:** [[R08 Digital Nudges|R8]] · [[R09 Payment Collection and Receipt|R9]] (receipts)

## 2. What we need from it

- Send a reminder or receipt text with a payment link to a phone number, from the server ([[R08 Digital Nudges|R8]]).
- Know whether it was sent, delivered or failed, to log it on the case and count it against frequency caps.
- Stay within the rules: real commercial SMS needs DLT registration ([[Compliance Rules Register#CR-11 SMS template registration|CR-11]]); the demo route is not DLT-registered and must say so.

## 3. Chosen provider and why

**SMS Gateway for Android** (`capcom6/android-sms-gateway`), local-server mode on one team phone (candidate from the Research Report; owner to confirm).

- Apache-2.0, free, Android 5.0+ [[Research Report#^src-52|52]].
- Has an HTTP API to send and signed webhooks for sent, delivered and failed [[Sources#^src-194|194]].
- Paid Indian providers need DLT entity, header and template registration [[Research Report#^src-12|12]], and Twilio's India rules prohibit loan content [[Research Report#^src-53|53]], so no ₹0 compliant route exists.

## 4. Limits, quotas and cost

| Item | Value | Source |
|---|---|---|
| Cost | ₹0 for the app; SMS charged by the SIM's own plan | [[Research Report#^src-52\|52]] |
| Send rate / daily cap | Not stated in the pages read; depends on the SIM plan and Android | — |
| Webhook retries | About 2 days, 14 retries by default; our server must return 2xx within 30 s | [[Sources#^src-194\|194]] |
| Delivery receipts | `sms:delivered` fires once per part of a multipart SMS | [[Sources#^src-194\|194]] |
| Recipients | **Proposal:** allow-list of team phones only ([[Compliance Rules Register#CR-11 SMS template registration\|CR-11]] draft response, [[Assumptions#AS4 Live versus simulated channels\|AS4]]) | — |

## 5. Account, keys and setup steps

_Steps only. Never put a key or password in the vault._

1. Install SMS Gateway for Android on a spare team phone with a SIM [[Research Report#^src-52|52]].
2. Turn on **Local Server**, tap **Start Service**; note the username and password the app shows [[Research Report#^src-52|52]]. Keep them in the server's environment only.
3. The phone and the API must reach each other: local mode listens on `http://<device_ip>:8080` [[Sources#^src-194|194]], so the Azure server cannot reach it directly. Either use the vendor's cloud relay (`https://api.sms-gate.app/3rdparty/v1`) [[Sources#^src-194|194]] or run the sender from a laptop on the same Wi-Fi (open question).
4. Register a webhook for `sms:sent`, `sms:delivered`, `sms:failed` pointing at our API [[Research Report#^src-52|52]].

## 6. Requests and responses we rely on

- **Send:** `POST http://<device_ip>:8080/message`, HTTP Basic auth, body `{ "textMessage": { "text": "…" }, "phoneNumbers": ["+91…"] }` [[Research Report#^src-52|52]]. The docs call Basic auth "legacy" and recommend JWT bearer tokens [[Sources#^src-194|194]]. Swagger at `/docs` on the phone.
- **Register webhook:** `POST /webhooks` with `{ id, url, event }` [[Research Report#^src-52|52]].
- **Webhook payloads** [[Sources#^src-194|194]]:
  - `sms:sent`: `messageId`, `sender`, `recipient`, `simNumber`, `partsCount`, `sentAt`
  - `sms:delivered`: `messageId`, `sender`, `recipient`, `simNumber`, `deliveredAt`
  - `sms:failed`: `messageId`, `sender`, `recipient`, `simNumber`, `reason`, `failedAt`
- **Webhook signature:** headers `X-Signature` and `X-Timestamp`, HMAC-SHA256 [[Sources#^src-194|194]]. Exact signed string not yet checked.

## 7. Failure modes and fallback

| Failure | Handling |
|---|---|
| Phone off, no signal, or out of balance | Send fails or no webhook; nudge marked failed; fallback to the **logged mock** (message shown in the demo inbox, labelled simulated) |
| Webhook delivered twice | Dedupe on `messageId` + event |
| Number not on the allow-list | Server refuses to send (Proposal) |
| Judges ask about DLT | Say plainly: demo route only; production uses a DLT-registered provider ([[Compliance Rules Register#CR-11 SMS template registration\|CR-11]], [[Rulebook - TRAI SMS and DLT Rules]]) |

## 8. Licence and permission

_The event's terms require permission for third-party APIs and datasets ([[Rules]], T&C 06)._

- App: Apache-2.0 [[Research Report#^src-52|52]]. The cloud relay's terms were not read.
- Messages go only to team members who agreed to receive them; no real borrowers ([[Assumptions#AS6 Data|AS6]]).

## 9. Open questions

- [ ] Owner: local server on the same Wi-Fi as a laptop, or the `api.sms-gate.app` cloud relay (a third party sees message text and numbers)?
- [ ] Exact string signed for `X-Signature` and how `X-Timestamp` is checked.
- [ ] Any send-rate limit in the app or Android that affects a demo burst.
- [ ] Production path: which DLT-registered provider to name in the pitch (research only; not built).

## Sources

- [[Research Report#5. Data and APIs|Research Report §5]]
- [[03 Data and APIs]]
- [[Research Report#^src-12|12]] · [[Research Report#^src-52|52]] · [[Research Report#^src-53|53]] · [[Sources#^src-194|194]]
