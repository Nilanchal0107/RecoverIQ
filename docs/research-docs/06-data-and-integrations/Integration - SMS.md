---
type: integration
status: locked
owner: AI
updated: 2026-12-07
tags: [integration]
---

# Integration - SMS

> **Status: locked (2026-12-06, wave 5 grilling sitting, [[Decision Log]]).** Owner decisions are recorded below; questions only a teammate or an outsider can answer were moved out under the lock rule in [[Conventions]] §4. Change it only through that section's change process.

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

**SMS Gateway for Android** (`capcom6/android-sms-gateway`), on one team phone, reached through the vendor's **cloud relay** `api.sms-gate.app` (decided 2026-12-06; local-server mode on the venue Wi-Fi is the fallback). Only synthetic text to team phones passes through the relay.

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
| Recipients | Allow-list of team phones only ([[R08 Digital Nudges\|R08]]-BR8) ([[Compliance Rules Register#CR-11 SMS template registration\|CR-11]] draft response, [[Assumptions#AS4 Live versus simulated channels\|AS4]]) | — |

## 5. Account, keys and setup steps

_Steps only. Never put a key or password in the vault._

1. Install SMS Gateway for Android on a spare team phone with a SIM [[Research Report#^src-52|52]].
2. Turn on **Local Server**, tap **Start Service**; note the username and password the app shows [[Research Report#^src-52|52]]. Keep them in the server's environment only.
3. The phone and the API must reach each other: local mode listens on `http://<device_ip>:8080` [[Sources#^src-194|194]], so the Azure server cannot reach it directly. We use the vendor's cloud relay (`https://api.sms-gate.app/3rdparty/v1`) [[Sources#^src-194|194]]; a laptop on the same Wi-Fi in local mode is the fallback.
4. Register a webhook for `sms:sent`, `sms:delivered`, `sms:failed` pointing at our API [[Research Report#^src-52|52]].

## 6. Requests and responses we rely on

- **Send:** `POST http://<device_ip>:8080/message`, HTTP Basic auth, body `{ "textMessage": { "text": "…" }, "phoneNumbers": ["+91…"] }` [[Research Report#^src-52|52]]. The docs call Basic auth "legacy" and recommend JWT bearer tokens [[Sources#^src-194|194]]. Swagger at `/docs` on the phone.
- **Register webhook:** `POST /webhooks` with `{ id, url, event }` [[Research Report#^src-52|52]].
- **Webhook payloads** [[Sources#^src-194|194]]:
  - `sms:sent`: `messageId`, `sender`, `recipient`, `simNumber`, `partsCount`, `sentAt`
  - `sms:delivered`: `messageId`, `sender`, `recipient`, `simNumber`, `deliveredAt`
  - `sms:failed`: `messageId`, `sender`, `recipient`, `simNumber`, `reason`, `failedAt`
- **Incoming SMS** (added 2026-12-07): event `sms:received` with `messageId`, `message`, `sender`, `recipient` (null without `READ_PHONE_STATE`), `simNumber`, `receivedAt` [[Sources#^src-244|244]]. The phone needs the `RECEIVE_SMS` permission [[Sources#^src-245|245]]; RCS messages do not trigger it, so RCS is turned off in Google Messages, and the app must not be battery-optimised [[Sources#^src-246|246]]. We use it for `STOP` opt-outs ([[R08 Digital Nudges|R8]]-BR6) and replies ([[R19 Sentiment View|R19]]-BR1). Cost: none stated; inferred none, since it uses the phone's own SIM.
- **Webhook signature:** headers `X-Signature` and `X-Timestamp`, HMAC-SHA256 [[Sources#^src-194|194]]: hex digest over the raw request body followed by the `X-Timestamp` value, keyed with the webhook secret [[Sources#^src-228|228]].

## 7. Failure modes and fallback

| Failure | Handling |
|---|---|
| Phone off, no signal, or out of balance | Send fails or no webhook; nudge marked failed; fallback to the **logged mock** (message shown in the demo inbox, labelled simulated) |
| Webhook delivered twice | Dedupe on `messageId` + event |
| Number not on the allow-list | Server refuses to send |
| Judges ask about DLT | Say plainly: demo route only; production uses a DLT-registered provider ([[Compliance Rules Register#CR-11 SMS template registration\|CR-11]], [[Rulebook - TRAI SMS and DLT Rules]]) |

## 8. Licence and permission

_The event's terms require permission for third-party APIs and datasets ([[Rules]], T&C 06)._

- App: Apache-2.0 [[Research Report#^src-52|52]]. The cloud relay's terms were not read.
- Messages go only to team members who agreed to receive them; no real borrowers ([[Assumptions#AS6 Data|AS6]]).

## 9. Open questions

- [x] Relay or local: the **cloud relay** for the demo; local mode is the fallback (decided 2026-12-06).
- [x] Signed string: hex HMAC-SHA256 of raw body + `X-Timestamp`, keyed with the webhook secret [[Sources#^src-228|228]]. The vendor example does not check the timestamp's age; replays are absorbed by deduping on `messageId` + event (§7).
- [x] Send-rate limit: not stated by the vendor; **team task** in [[Build Plan]] §3 (send a 20-message burst during setup and record what happens).
- [x] Production path for the pitch: a DLT-registered provider such as Fast2SMS, which charges the same rate for every DLT category [[Sources#^src-225|225]]; not built ([[Compliance Rules Register#CR-11 SMS template registration|CR-11]]).

## Sources

- [[Research Report#5. Data and APIs|Research Report §5]]
- [[03 Data and APIs]]
- [[Research Report#^src-12|12]] · [[Research Report#^src-52|52]] · [[Research Report#^src-53|53]] · [[Sources#^src-194|194]] · [[Sources#^src-244|244]] · [[Sources#^src-245|245]] · [[Sources#^src-246|246]]
