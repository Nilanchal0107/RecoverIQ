---
type: requirement
id: R08
priority: must
status: locked
owner: AI
updated: 2026-12-17
tags: [requirement]
---

# R08 Digital Nudges

> **Status: researching (drafted by AI, pending teammate review).** Pre-filled on 2026-11-13 from the frozen [[Research Report]]. The "current plan" below is a draft until this note is `locked`. How to fill it in: [[Conventions]].

## 1. What the problem statement says

> "SMS, WhatsApp, and email nudges with secure payment links while enforcing frequency caps and quiet hours" (Core)

Source: [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope]], verbatim text in [[Original-Problem-Statement]].

**Our reading:** Automatic reminders to borrowers by SMS, WhatsApp and email, each carrying a secure [[G5 Paying Back#Payment Link|payment link]], limited by a [[G7 Rules That Protect Borrowers#Frequency Cap|frequency cap]] (how many messages) and quiet hours (when not to send) [[Original-Problem-Statement]]. See [[G4 Collecting the Money#Nudge|nudge]]. **Why it matters:** nudges are what lets low-risk cases pay without a visit ([[R03 Channel Decision|R3]]). The limits are law, not politeness: RBI allows contact only 08:00–19:00 ([[Compliance Rules Register#CR-01 Contact window|CR-01]]) and forbids harsh methods including excessive messaging ([[Compliance Rules Register#CR-06 No harsh methods|CR-06]]); SMS must use registered templates ([[Compliance Rules Register#CR-11 SMS template registration|CR-11]]). A known conflict: WhatsApp's business policy bans debt collection as a category ([[Compliance Rules Register#CR-12 WhatsApp debt-collection ban|CR-12]]) [[Research Report#^src-7|7]]. Reviews also show borrowers harassed after they had already paid [[Research Report#Low-star review themes (field-agent apps)|Research Report §4 review themes]]. **Not settled here:** cap values, templates, and stop triggers (section 11). Live vs simulated channels: [[Assumptions#AS4 Live versus simulated channels|AS4]].

**Assumptions in force:** [[Assumptions#AS4 Live versus simulated channels|AS4]]

## 2. Users, trigger, inputs, outputs

_Who uses it, what starts it, what goes in, what comes out._

- **Personas:** [[P5 Borrower|P5]] receives vernacular SMS, WhatsApp Utility, and email nudges carrying payment links (`S23`, `J3`); [[P2 Level-2 Manager|P2]] sends ad-hoc nudges from `S4` (`O6`) and checks blocked attempts; [[P3 Level-1 Manager|P3]] configures rules, templates, and per-channel kill switches (`S7`, `O17`, `O18`).
- **Trigger:** Case routed to `DIGITAL` self-cure ([[R03 Channel Decision|R3]]), scheduled cadence step, or manual manager trigger on `S4` (`O6` in [[04 API & Data Brief#Operations|04 API & Data Brief]]).
- **Inputs:** Case and dues breakdown (`E7`, `E8`), `Borrower` contact details, `preferred_language`, and opt-in flags (`E6`), `MessageTemplate` (`E28` with GRO footer and payment link), `ComplianceRule` table (`E21`), and active channel toggle states (`O18`).
- **Outputs:** Dispatched SMS / WhatsApp / email `ContactAttempt` (`E11` = `SENT`/`DELIVERED`) or blocked attempt (`BLOCKED` + `compliance_rule_ids[]`), automatic channel fallback on disabled channels (`503`), and `AuditEvent` (`E22`) ([[Feature Catalogue|F8]], [[04 API & Data Brief#Operations|04 API & Data Brief › O6, O18]]).

## 3. Business rules

_Number each rule `R08-BR1`, `R08-BR2`, … One rule per line, with exact values._

> **Decided by the owner on 2026-12-06 (wave 4 grilling sitting, [[Decision Log]]).** Every rule below was accepted with changes (R08-BR1, R08-BR5, R08-BR6), the rest as written. Numbers marked "a starting point, not sourced" are now decisions; field interviews (`OQ-06`) may revise them through the change process in [[Conventions]] §4.

1. **R08-BR1 Channel order and fallback.** Default order per borrower: SMS → email. WhatsApp is built behind a per-lender channel switch that is **off by default** while `OQ-11` is open ([[Compliance Rules Register#CR-12 WhatsApp debt-collection ban|CR-12]]); a lender who switches it on sees the CR-12 warning, and it then goes first for borrowers who opted in. In the demo it sends only to the test number's verified recipients (decided 2026-12-06). One channel per cadence step: if a channel is switched off, fails or returns `503`, the same step goes to the next allowed channel; it is never sent on two channels. A send that **times out** may still have gone out, so it is marked `UNKNOWN` and does not fall back until a status callback arrives or the next send-loop run (decided 2026-12-07).
2. **R08-BR2 Caps.** The per-borrower caps of [[R15 Audit and Compliance|R15]]-BR5 (counted across all loans and channels), not a second set. A `BLOCKED` attempt does not count toward the cap.
3. **R08-BR3 Contact window.** The portfolio's window rule from [[Compliance Rules Register#CR-01 Contact window|CR-01]] (08:00–19:00; microfinance 09:00–18:00 pending `OQ-07`), in India time. A **scheduled** step that falls outside waits for the next opening (`DEFERRED`); a **manual** send outside the window is blocked with the rule ID. `PAYMENT_RECEIVED` is the one exception: it goes at once, at any hour (decided 2026-12-16). The borrower has just paid, the message asks for no money, and [[Compliance Rules Register#CR-05 Prompt receipt|CR-05]] needs a prompt receipt.
4. **R08-BR4 Cadence on the `DIGITAL` track.** Day 0 (routed): `OVERDUE_NOTICE`. Days 3, 7 and 14: `REMINDER`. The day before a promise is due: `PTP_DUE`. Day 14 with no payment and no promise hands the case to `FIELD` ([[R03 Channel Decision|R3]]-BR3). Days are a starting point, not sourced. Clarified 2026-12-16: a day that passes while the cadence is paused is `CANCELLED` and does not come back. If the clock jumps over more than one day, only the newest due message goes. On day 14, the last `REMINDER` goes first, and then the case moves.
5. **R08-BR5 Templates.** One template per key × channel × language; languages English, Hindi and Marathi ([[Compliance Rules Register#CR-15 Vernacular borrower communication|CR-15]]). The Hindi and Marathi texts wait on the native-speaker check (`OQ-12`); until then the demo may run in English. Approved English `REMINDER` (decided 2026-12-07): "Dear {first name}, ₹{overdue} is overdue on your loan ending {last4} (principal ₹{principal}, interest ₹{interest}). Pay securely here: {link}. Questions or a complaint? Grievance Officer, {GRO name}, {GRO phone}. — {Lender}" (penal charges are added as a third part when above 0, [[Compliance Rules Register#CR-16 Penal charge transparency and no capitalisation|CR-16]]). Approved English `CASH_RECEIVED`, SMS and email only, for a PROVISIONAL cash receipt; it follows the same sending rules as `PAYMENT_RECEIVED` (decided 2026-12-16): "Dear {first name}, our agent collected ₹{amount} in cash for your loan ending {last4} on {date}. Provisional receipt: {receipt link}. Final receipt follows when the lender confirms the deposit. Questions or a complaint? Grievance Officer, {GRO name}, {GRO phone}. — {Lender}". Approved English `AGENT_ASSIGNED`, SMS and email only (decided 2026-12-14): "Dear {first name}, about your loan ending {last4}: our recovery agent {agent name} of {agency name}, {agency address}, may contact or visit you from {visitable from}. Agent ID {ID card no}. Questions or a complaint? Grievance Officer, {GRO name}, {GRO phone}. — {Lender}" ([[R04 Allocation|R4]]-BR9; an agent with no agency is named with the lender's name and address). Approved English `PAYMENT_RECEIVED`, SMS and email only (decided 2026-12-16): "Dear {first name}, we received ₹{amount} for your loan ending {last4} on {date}. Your receipt: {receipt link}. Questions or a complaint? Grievance Officer, {GRO name}, {GRO phone}. — {Lender}". The confirmation of a payment sends it; a manual send is blocked. Approved English `OVERDUE_NOTICE` (decided 2026-12-16): "Dear {first name}, ₹{overdue} is overdue on your loan ending {last4}: principal ₹{principal}, interest ₹{interest}, penal charges ₹{penal} ({reason}), less ₹{paid} already paid. Pay securely here: {link}. Questions or a complaint? Grievance Officer, {GRO name}, {GRO phone}. — {Lender}" (the penal part and the "already paid" part show only when they are above 0). Approved English `PTP_DUE` (decided 2026-12-16): "Dear {first name}, you agreed to pay ₹{promised amount} by {due date} for your loan ending {last4}. Pay securely here: {link}. Questions or a complaint? Grievance Officer, {GRO name}, {GRO phone}. — {Lender}". Its link asks only for the part of the promise that is not paid yet. Every email has the subject "About your loan ending {last4} — {Lender}" and the last line "To stop these emails, open this link: {unsubscribe link}" (decided 2026-12-16).

   | Key | Trigger | Must contain |
   |---|---|---|
   | `OVERDUE_NOTICE` | Routed to `DIGITAL` | Overdue principal, interest and any penal charge with its reason, shown separately ([[Compliance Rules Register#CR-16 Penal charge transparency and no capitalisation\|CR-16]]); payment link ([[R09 Payment Collection and Receipt\|R9]]) |
   | `REMINDER` | Cadence step | Overdue amount, payment link |
   | `PTP_DUE` | Day before a promise is due ([[R11 Promise-to-Pay and Escalation\|R11]]) | Promised amount and date, payment link |
   | `PAYMENT_RECEIVED` | Payment `CONFIRMED` ([[R10 Payment Confirmation\|R10]]-BR1) | Amount, receipt link ([[R09 Payment Collection and Receipt\|R9]]) |
   | `AGENT_ASSIGNED` | Allocation confirmed ([[R04 Allocation\|R4]]-BR9, R04-BR12) | Agent and agency name and ID, before any call or visit ([[Compliance Rules Register#CR-03 Pre-visit notice\|CR-03]], [[Compliance Rules Register#CR-20 Digital-lending pre-contact agent disclosure and data minimisation\|CR-20]]) |

   Every template: the Grievance Redressal Officer footer ([[Compliance Rules Register#CR-07 Grievance mechanism|CR-07]]), the loan number masked to its last 4 digits, only typed variables, no request for ID or bank numbers ([[Compliance Rules Register#CR-20 Digital-lending pre-contact agent disclosure and data minimisation|CR-20]]). SMS templates also store the DLT fields of [[Compliance Rules Register#CR-11 SMS template registration|CR-11]]. WhatsApp templates are submitted as `UTILITY`: Meta treats a template as utility only if it is non-promotional and specific to the user, re-categorises mixed or unclear content as marketing, and lists `PAYMENT_DUE_REMINDER` as a utility use case [[Sources#^src-215|215]]. That does not lift the "debt collection" ban ([[Compliance Rules Register#CR-12 WhatsApp debt-collection ban|CR-12]], `OQ-11`). Email uses the same text.
6. **R08-BR6 What stops nudges** (checked at send time, not only at scheduling, so a payment made an hour ago stops the next message, §5 case 3):
   - `PAID` or `CLOSED`: everything stops; queued steps are `CANCELLED`. Only `PAYMENT_RECEIVED` is sent.
   - Open promise: the cadence pauses until the promise is judged; only `PTP_DUE` is sent ([[R11 Promise-to-Pay and Escalation|R11]]-BR2).
   - Provisional cash pending its deposit: the cadence pauses ([[R21 Shared Case Record|R21]]-BR4, [[R10 Payment Confirmation|R10]]-BR5; clarified 2026-12-06).
   - Open dispute: everything stops, except `PAYMENT_RECEIVED` (decided 2026-12-16) ([[R11 Promise-to-Pay and Escalation|R11]]-BR7, [[Compliance Rules Register#CR-07 Grievance mechanism|CR-07]]).
   - Opt-out (a `STOP` reply on WhatsApp or SMS; in email, our own signed unsubscribe link in every message, or Brevo's `unsubscribed` event): that channel stops at once, for required notices too; other channels continue. A required notice (`AGENT_ASSIGNED`, `PAYMENT_RECEIVED`) goes on the next channel the borrower has not opted out of, and the receipt is always reachable through its receipt link (decided 2026-12-07). Opted out of every channel enabled for the lender: the case moves to `FIELD` ([[R03 Channel Decision|R3]]-BR3).
   - Case moved to `FIELD`: the cadence stops; `AGENT_ASSIGNED`, `PTP_DUE` and `PAYMENT_RECEIVED` still go.
7. **R08-BR7 `OQ-16` and `CR-20`.** `CR-20` disclosure is automatic in v1 (`AGENT_ASSIGNED`). `CR-18` applies as the state tag and warning of [[R15 Audit and Compliance|R15]]-BR7 and R15-BR10; nudges are not blocked by state.
8. **R08-BR8 Demo sending.** Real sends only to team phones and addresses: SMS to the allow-list ([[Compliance Rules Register#CR-11 SMS template registration|CR-11]]), WhatsApp to the test number's verified recipients, email to team inboxes ([[Assumptions#AS4 Live versus simulated channels|AS4]]). Every other synthetic borrower's message is recorded as `SIMULATED` and shown in a demo inbox, labelled.

## 4. States and transitions

_The statuses this function owns and what moves a record between them. Write "Not applicable" if none._

Proposed (see the banner in §3).

- Nudge (`ContactAttempt`): `SCHEDULED → SENT → DELIVERED → READ` (read only where the channel reports it); `SENT → FAILED` (fallback creates a new attempt on the next channel, R08-BR1); `SCHEDULED → DEFERRED` (outside the window, R08-BR3) `→ SCHEDULED`; `SCHEDULED → BLOCKED` (Compliance Guard) or `CANCELLED` (stop condition, R08-BR6); `SIMULATED` in the demo (R08-BR8).

## 5. Edge cases and failures

_What can go wrong, and what the system does in each case._

1. **WhatsApp Business Policy ban and 5-recipient test limit:** Meta's policy bars `"debt collection"` `"irrespective of"` licences [[Research Report#^src-7|7]][[Sources#^src-177|177]]; overdue templates risk rejection or re-categorisation, and the Cloud API test number reaches at most 5 pre-verified recipients [[Research Report#^src-50|50]] ([[04 Stress Test]] #16; `OQ-11` in [[Open Questions]]).
2. **TRAI DLT blocks and personal-SIM SMS exposure:** Commercial Indian SMS requires DLT entity/header/template registration plus pre-whitelisted URLs [[Research Report#^src-12|12]][[Sources#^src-174|174]], while Twilio India bans loan content [[Research Report#^src-53|53]]; using an Android SMS gateway (`capcom6`) outside a strict team-phone allow-list violates TRAI rules ([[04 Stress Test]] Quick checks).
3. **Post-payment and post-auto-debit borrower harassment:** `CF Collections` borrower reviews report 3 daily early-morning calls despite successful monthly auto-debit [[Sources#^src-128|128]], and manual EOD reconciliation leaves reminders firing after payment [[Sources#^src-141|141]] ([[Field App Review Themes]], [[04 Stress Test]] #11).
4. **Frequency caps counted per loan instead of per borrower:** Borrowers holding multiple loans (`6.6%` PAR 31–180 for MFI borrowers with `>3` lenders [[Sources#^src-165|165]]) receive multiplied nudges unless caps aggregate per borrower ([[04 Stress Test]] #18).
5. **Demo clock tampering and channel outage (`503`):** Changing a global system clock to 19:05 writes fake timestamps into the audit chain (edit the rule end time live instead) ([[04 Stress Test]] #10), while disabled/failing channels require fallback to the next allowed channel ([[04 API & Data Brief#Edge cases|04 API & Data Brief]]).
6. **Untested vernacular translations:** Sending English-only fee notices obscures dues, while unreviewed Hindi/Marathi templates risk misleading wording (`OQ-12` in [[Open Questions]]; [[04 Stress Test]] #20).

## 6. Compliance rules that apply

_Link each rule in the [[Compliance Rules Register]] and say how this function obeys it._

- [[Compliance Rules Register#CR-01 Contact window|CR-01]]: Blocks every outbound nudge outside the portfolio's active contact window before sending [[Research Report#^src-1|1]].
- [[Compliance Rules Register#CR-06 No harsh methods|CR-06]]: Enforces template-only messaging and cross-loan per-borrower frequency caps to prevent excessive contact [[Research Report#^src-1|1]][[04 Stress Test]].
- [[Compliance Rules Register#CR-07 Grievance mechanism|CR-07]]: Requires Grievance Redressal Officer contact details on every template and pauses nudges while a dispute is open [[Research Report#^src-1|1]][[Assumptions#AS5 Promise-to-pay routing|AS5]].
- [[Compliance Rules Register#CR-11 SMS template registration|CR-11]]: Stores DLT entity, header suffix, template ID, and whitelisted URL domain metadata for production while restricting demo Android SMS sends to an allow-list [[Research Report#^src-12|12]][[Sources#^src-174|174]].
- [[Compliance Rules Register#CR-12 WhatsApp debt-collection ban|CR-12]]: Gates WhatsApp behind a per-channel kill switch, enforces explicit opt-in and `UTILITY` payment-reminder templates with masked IDs, and discloses the Meta ban [[Research Report#^src-7|7]][[Decision Log]].
- [[Compliance Rules Register#CR-15 Vernacular borrower communication|CR-15]]: Renders templates in the borrower's `preferred_language` [[Research Report#^src-17|17]].
- [[Compliance Rules Register#CR-16 Penal charge transparency and no capitalisation|CR-16]]: Ensures payment reminders clearly disclose overdue principal/interest and any penal charge quantum and reason [[Research Report#^src-17|17]].
- [[Compliance Rules Register#CR-18 State coercive-recovery overlays|CR-18]]: Applies borrower-state anti-coercion overlays (such as Tamil Nadu) to outbound messaging checks [[Sources#^src-176|176]].
- [[Compliance Rules Register#CR-20 Digital-lending pre-contact agent disclosure and data minimisation|CR-20]]: Triggers mandatory SMS/email agent disclosure before first agent contact and avoids requesting sensitive IDs in chat [[Research Report#^src-8|8]].
- [[Compliance Rules Register#CR-22 TRAI 1600-series BFSI calling and UCC enforcement|CR-22]]: Ensures any callback numbers or linked voice outreach referenced in nudges obey TRAI `1600`-series and UCC rules [[Research Report#^src-11|11]][[Sources#^src-174|174]].

## 7. How competitors do it

_Link notes in `03-competitors`. See [[Competitor Matrix]]._

- [[Manual Spreadsheets and WhatsApp]]: **no** — Ad-hoc personal WhatsApp/SMS violates [[Compliance Rules Register#CR-11 SMS template registration|DLT (CR-11)]], lacks [[Compliance Rules Register#CR-01 Contact window|quiet hours (CR-01)]], and has no global [[Compliance Rules Register#CR-06 No harsh methods|frequency caps (CR-06)]].
- [[Credgenics]]: **yes** — SMS, WhatsApp, email, IVR, and `Swara` voicebot with payment links (vendor claim) [[Research Report#^src-20|20]][[Sources#^src-105|105]].
- [[Mobicule mCollect]]: **yes** — WhatsApp, RCS, SMS, email, IVR, and multilingual voice bots (vendor claim) [[Sources#^src-121|121]][[Sources#^src-124|124]].
- [[Bank In-House Apps]]: **partly** — `IDFC`/`IDBI` send payment links via SMS/email [[Research Report#^src-26|26]][[Sources#^src-126|126]]; automated frequency-capped multi-channel nudging is `no` (`CF Collections` drew harassment complaints despite active auto-debit [[Sources#^src-128|128]]).
- [[DPDzero]]: **yes** — Automated WhatsApp, SMS, RCS, IVR, and Voice AI in 8+ languages with caps and time windows (vendor claim) [[Sources#^src-108|108]].
- [[Vymo CollectIQ]]: **partly** — Mentions omnichannel orchestration (vendor claim) [[Sources#^src-117|117]]; borrower-level quiet hours, frequency caps, and DLT/WhatsApp self-cure messaging are `unknown`.
- [[Spocto X]]: **yes** — `Smart Collect`, `YuVoice`, and `YuVin` send omnichannel links, voicebots, and video messages (vendor claim) [[Sources#^src-111|111]].
- [[Channel Vendors]]: **yes** — Core capability: SMS, WhatsApp, RCS, IVR, voicebots, calling-window and DND/consent checks (vendor claim) [[Research Report#^src-31|31]][[Sources#^src-132|132]][[Sources#^src-133|133]].
- [[Enterprise Collections Suites]]: **yes** — SMS, WhatsApp, email, IVR, and `Maestro` multilingual AI voice bots (vendor claim) [[Sources#^src-136|136]][[Sources#^src-138|138]].

See [[Competitor Matrix]].

## 8. Options and chosen approach

_What we considered, what we chose, and why._

**Current plan (draft, from [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]]):**

Nudge orchestrator → channel adapters: Brevo email [[Research Report#^src-54|54]], Android SMS gateway [[Research Report#^src-52|52]] (sends only to an allow-list of team phones), WhatsApp Cloud API test number [[Research Report#^src-50|50]] (template submitted in week 1). Caps counted **per borrower**, not per loan, and quiet hours enforced by the Compliance Guard. Per-channel kill switch

**In the demo:** Real sends; WhatsApp to 5 test numbers; SMS not DLT-registered (stated)

**Differentiators involved:** [[Differentiator Register#D1 Compliance Guard|D1]]

**External services:** [[Integration - WhatsApp]] · [[Integration - SMS]] · [[Integration - Email]]

**Options considered:**

1. **Unified `Channel` orchestrator with free sandboxes (Brevo email, allow-listed `capcom6` Android SMS gateway, WhatsApp Cloud API test number + Utility switch) behind Compliance Guard:**
   - *Pros:* Demonstrates all three channels live at ₹0 (`AS4`), keeps WhatsApp toggleable and policy-disclosed (`Decision Log`), and enforces `CR-01`/`CR-06`/`CR-07` uniformly before dispatch [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]][[Research Report#^src-50|50]][[Research Report#^src-52|52]][[Research Report#^src-54|54]].
   - *Cons:* WhatsApp test number caps at 5 verified phones [[Research Report#^src-50|50]], and Android SMS is non-DLT demo-only requiring explicit allow-listing [[03 Data and APIs#3. SMS (India)|03 Data and APIs §3]].
2. **SMS + Email only (omitting live WhatsApp sends):**
   - *Pros:* Avoids Meta's `"debt collection"` policy restriction (`CR-12`) altogether [[Research Report#^src-7|7]].
   - *Cons:* Leaves the prompt's explicit `"SMS, WhatsApp, and email nudges"` requirement unfulfilled in live stage demos [[Research Report#6c. Weighted scoring (top 6)|Research Report §6c Checkpoint]].
3. **Unofficial WhatsApp libraries (`Baileys` / `whatsapp-web.js`) or paid CPaaS (`Twilio` / `Exotel` / `Fast2SMS`):**
   - *Pros:* No 5-recipient limit via unofficial bots; DLT-ready production routing on commercial Indian CPaaS.
   - *Cons:* Unofficial WhatsApp clients violate ToS and risk account bans [[03 Data and APIs#2. WhatsApp|03 Data and APIs §2]]; Twilio India prohibits loan content and requires DLT sender IDs [[Research Report#^src-53|53]]; commercial CPaaS violates the ₹0 budget.

Sources: [[Research Report#5. Data and APIs|Research Report §5]], [[Research Report#6c. Weighted scoring (top 6)|§6c Checkpoint]], [[Research Report#7a. Requirements coverage (Prescribed mode)|§7a]], [[03 Data and APIs]], [[Decision Log]], [[Research Report#^src-7|7]][[Research Report#^src-50|50]][[Research Report#^src-52|52]]–[[Research Report#^src-54|54]].

**Decision:** not yet recorded in [[Decision Log]].

## 9. Dependencies

_What this needs from other requirements, and what needs this._

- Related requirements: [[R03 Channel Decision|R3]] · [[R09 Payment Collection and Receipt|R9]] · [[R15 Audit and Compliance|R15]]
- Draft features that carry it:
  - F8 Nudge orchestrator ([[01 Product Brief#Features|Product Brief › Features]])
  - F15 Compliance Guard + evidence pack (D1) ([[01 Product Brief#Features|Product Brief › Features]])

## 10. Acceptance criteria

_What a judge can see that proves it works. Each line must be testable._

> **Derived by AI on 2026-12-05 from the decided rules; accepted when the note was locked on 2026-12-06.** (Input to [[PRD]] and [[Traceability Matrix]].) Each line checks the proposed rules in §3 and changes when they change. The ID (`R08-AC1` …) is proposed as the test ID in [[Test Plan]] and [[Traceability Matrix]]. **Live**: shown in the demo; **Test**: automated test; **Slide**: shown as evidence, not run. These replace the draft lines copied from [[01 Product Brief]].

1. **R08-AC1** (Live) A nudge reaches a team phone with a payment link and the grievance footer, in the borrower's language (R08-BR5, R08-BR8).
2. **R08-AC2** (Live) After the window end time is edited to before now, a manual send is blocked with the rule ID, and a scheduled step is `DEFERRED` to the next opening (R08-BR3).
3. **R08-AC3** (Test) The message that would pass the per-borrower daily or weekly cap, counted across all loans and channels, is blocked; blocked attempts do not count toward the cap (R08-BR2, [[R15 Audit and Compliance|R15]]-BR5).
4. **R08-AC4** (Test) With a channel switched off or failing, the same step goes to the next allowed channel and is never sent on two (R08-BR1).
5. **R08-AC5** (Test) Each stop condition in R08-BR6 is checked at send time: a payment confirmed after a step was scheduled stops that step (R08-BR6).
6. **R08-AC6** (Test) Under simulated time, the day 0, 3, 7 and 14 steps and `PTP_DUE` fire as R08-BR4 says, and day 14 with no payment and no promise moves the case to `FIELD` (R08-BR4).
7. **R08-AC7** (Live) A message to a synthetic borrower off the allow-list is recorded as `SIMULATED` in the labelled demo inbox and not sent (R08-BR8).

## 11. Open questions

_Anything unanswered. Tick when answered and move the answer into the section above._

- [x] What are the exact frequency caps and quiet hours, and what is the source for each number?
  - **Decided 2026-12-06:** accepted: Caps: R08-BR2 (the numbers live in R15-BR5, unsourced because the law sets none). Window: R08-BR3, sourced in CR-01.
- [x] Which templates exist per channel and language, and what triggers each?
  - **Decided 2026-12-06:** accepted: R08-BR4, R08-BR5.
- [x] What stops nudges (payment, promise to pay, dispute, opt-out)?
  - **Decided 2026-12-06:** accepted: R08-BR6.
- [x] Does R8 v1 apply [[Compliance Rules Register#CR-18 State coercive-recovery overlays|CR-18]] state overlays and [[Compliance Rules Register#CR-20 Digital-lending pre-contact agent disclosure and data minimisation|CR-20]] first-contact agent disclosure templates automatically (`OQ-16` in [[Open Questions]])?
  - **Decided 2026-12-06:** accepted: R08-BR7.

Vault-wide questions live in [[Open Questions]].

## Sources

- [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]]
- [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope]]
