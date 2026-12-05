---
type: integration
status: researching
owner: AI
updated: 2026-12-05
tags: [integration]
---

# Integration - WhatsApp

> **Status: researching.** Wave 1 research of 2026-12-05 ([[Technical Research Plan]]). Facts below are sourced; anything marked **Proposal** waits for the owner. Not a specification until `locked`.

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

**Meta WhatsApp Cloud API** with the developer test setup (candidate from the Research Report; owner to confirm). It is the only free official route; the get-started flow sends a `hello_world` template from the test setup [[Research Report#^src-50|50]].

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

Not yet copied from Meta's reference pages (send-message endpoint, template message body, status webhook fields). To do before this note can be locked.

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

- [ ] `OQ-11`: where Meta draws the line between banned debt collection and allowed utility EMI reminders. Still open; the policy text read on 2026-12-05 only lists the category.
- [ ] Re-confirm the 5-recipient limit and current test-number terms.
- [ ] Copy the send-template request, response and status-webhook fields from Meta's reference.
- [ ] Owner: build the live WhatsApp send at all for 21 Dec, or show the mock inbox and explain the policy? **Proposal:** live send to team phones with a utility template if Meta approves it; otherwise mock.

## Sources

- [[Research Report#5. Data and APIs|Research Report §5]]
- [[03 Data and APIs]]
- [[Research Report#^src-50|50]] · [[Research Report#^src-51|51]] · [[Sources#^src-195|195]] · [[Sources#^src-196|196]]
