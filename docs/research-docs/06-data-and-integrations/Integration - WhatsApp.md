---
type: integration
status: locked
owner: AI
updated: 2026-12-07
tags: [integration]
---

# Integration - WhatsApp

> **Status: locked (2026-12-06, wave 5 grilling sitting, [[Decision Log]]).** Owner decisions are recorded below; questions only a teammate or an outsider can answer were moved out under the lock rule in [[Conventions]] §4. Change it only through that section's change process.

## 1. Snapshot

- **Need:** WhatsApp nudge ([[Research Report#7a. Requirements coverage (Prescribed mode)|R8]])
- **Free primary option:** Meta Cloud API test number, utility "payment reminder" template, team phones only
- **Fallback:** Mock inbox + `wa.me` click-to-chat link
- **Catch:** **Policy lists "debt collection" under Prohibited Organizations** [[Sources#^src-195|195]] (`OQ-11`)
- **Evidence:** [[Research Report#^src-50|50]][[Research Report#^src-51|51]] · [[Sources#^src-195|195]][[Sources#^src-196|196]]
- **Used by:** [[R08 Digital Nudges|R8]]

## 2. What we need from it

- Send a reminder with a payment link to a borrower's WhatsApp number from the server ([[R08 Digital Nudges|R8]]).
- Delivery status back, to log on the case and count against frequency caps.
- Show the judges a real WhatsApp message, while being honest about the policy limit ([[Compliance Rules Register#CR-12 WhatsApp debt-collection ban|CR-12]]).

## 3. Chosen provider and why

**Meta WhatsApp Cloud API** with the developer test setup (decided 2026-12-06; switch off by default, [[R08 Digital Nudges|R8]]-BR1). It is the only free official route; the get-started flow sends a `hello_world` template from the test setup [[Research Report#^src-50|50]].

**The policy problem.** The WhatsApp Business Messaging Policy (last updated 23 Sep 2026), §4 "Prohibited Organizations and Restrictions on Use", lists "Payday loans, paycheck advances, peer-to-peer lending, debt collection, and bail bonds" [[Sources#^src-195|195]]. Where a lender's factual EMI reminder stops being "debt collection" is not defined on the pages read (`OQ-11`). For the demo this matters less than for a pilot: messages go only to team phones.

## 4. Limits, quotas and cost

| Item | Value | Source |
|---|---|---|
| Pricing model | Per delivered message since 1 Jul 2025; charged only when delivered | [[Research Report#^src-51\|51]] |
| Free service messages | 1,000 per month per business phone number | [[Research Report#^src-51\|51]] |
| Template categories | Authentication, marketing, utility; utility = "transactional or informational objectives" | [[Sources#^src-196\|196]][[Research Report#^src-51\|51]] |
| Outside the 24 h customer-service window | Only approved templates may be sent | [[Sources#^src-195\|195]][[Sources#^src-196\|196]] |
| Starting a conversation | Only with an approved template | [[Sources#^src-195\|195]] |
| Test-number recipients | Up to 5 verified numbers (2026-11 research) | [[Research Report#^src-50\|50]] ⚠ not re-confirmed on 2026-12-05 |
| Temporary access token | "Expires quickly"; Meta suggests a system-user token for development | [[Research Report#^src-50\|50]] |
| Utility templates inside an open window free? | Not confirmed verbatim on 2026-12-05 | — |

## 5. Account, keys and setup steps

_Steps only. Never put a key or password in the vault._

1. Create a Meta developer app with the WhatsApp product; note the test phone-number ID [[Research Report#^src-50|50]].
2. Add the team phones as recipients and verify them [[Research Report#^src-50|50]].
3. Create a system-user access token instead of the short-lived temporary one [[Research Report#^src-50|50]]; keep it in the server's environment only.
4. Submit a **utility** template for the reminder (factual: amount, due date, link); wording waits on `OQ-11` and [[Compliance Rules Register#CR-15 Vernacular borrower communication|CR-15]].
5. Set the webhook URL on the public host ([[Integration - Hosting]]) for message status updates.

## 6. Requests and responses we rely on

- **Send a template:** `POST /PHONE_NUMBER_ID/messages` with `type=template` and a `template` object (name, language, components) [[Sources#^src-229|229]]. The `components` layout is copied from Meta's template guide when the `UTILITY` template is built.
- **Status webhook:** `entry.changes.value.statuses[]`, each with `id` (the message's WAMID, matched to the send) and `status` (sent, delivered, read, failed); a failure carries `errors` [[Sources#^src-229|229]]. Dedupe on `id` + `status`.
- **Incoming message** (added 2026-12-07): `value.messages[]` with `from` (the sender's `wa_id`), `id` (WAMID), `timestamp` (Unix seconds as a string), `type: text`, `text.body` [[Sources#^src-247|247]]. A user's message opens a 24-hour customer service window; outside it only approved templates may be sent [[Sources#^src-248|248]]. We still send templates only. Used for `STOP` opt-outs and replies.
- **Verification and signing** (added 2026-12-07): the endpoint answers a `GET` with `hub.mode=subscribe`, `hub.verify_token` and `hub.challenge` by returning the challenge when the token matches; payloads carry `X-Hub-Signature-256: sha256=…`, a SHA256 signature made with the app secret [[Sources#^src-249|249]]. That it is an HMAC over the raw body is inferred, not stated; confirm with a real call (Build Plan `T-07`). Failed deliveries are retried over 36 hours on one Meta page [[Sources#^src-249|249]] and for up to 7 days on another [[Sources#^src-250|250]]; we keep dedupe keys 7 days.

## 7. Failure modes and fallback

| Failure | Handling |
|---|---|
| Template rejected or app restricted for debt collection | Fallback: mock inbox in the demo, labelled simulated, plus a `wa.me` click-to-chat link the agent sends by hand |
| Recipient not verified on the test setup | Send fails; only team phones are used |
| Token expired | Use a system-user token [[Research Report#^src-50\|50]] |
| Borrower opts out | Stop at once ([[Compliance Rules Register#CR-12 WhatsApp debt-collection ban\|CR-12]]) |

## 8. Licence and permission

_The event's terms require permission for third-party APIs and datasets ([[Rules]], T&C 06)._

- Use is bound by the WhatsApp Business Messaging Policy [[Sources#^src-195|195]] and [[Compliance Rules Register#CR-12 WhatsApp debt-collection ban|CR-12]] ([[Rulebook - WhatsApp Business Messaging Policy]]).
- Recipients are team members who opted in; no real borrowers ([[Assumptions#AS6 Data|AS6]]).

## 9. Open questions

- [x] `OQ-11` where Meta draws the line: still undrawn; moved to `OQ-11` in [[Open Questions]]. Covered by the switch being off by default ([[R08 Digital Nudges|R8]]-BR1, decided 2026-12-06).
- [x] 5-recipient limit and test-number terms: shown in the Meta dashboard when the test number is set up; **team task** in [[Build Plan]] §3.
- [x] Send-template request and status-webhook fields: §6 [[Sources#^src-229|229]].
- [x] Build the live send: yes, behind the switch; the demo tenant sends only to the test number's verified recipients ([[R08 Digital Nudges|R8]]-BR1, R08-BR8).

## Sources

- [[Research Report#5. Data and APIs|Research Report §5]]
- [[03 Data and APIs]]
- [[Research Report#^src-50|50]] · [[Research Report#^src-51|51]] · [[Sources#^src-195|195]] · [[Sources#^src-196|196]] · [[Sources#^src-247|247]] · [[Sources#^src-248|248]] · [[Sources#^src-249|249]] · [[Sources#^src-250|250]]
