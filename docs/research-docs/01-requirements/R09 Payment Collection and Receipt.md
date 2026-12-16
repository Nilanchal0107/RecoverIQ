---
type: requirement
id: R09
priority: must
status: locked
owner: AI
updated: 2026-12-16
tags: [requirement]
---

# R09 Payment Collection and Receipt

> **Status: researching (drafted by AI, pending teammate review).** Pre-filled on 2026-11-13 from the frozen [[Research Report]]. The "current plan" below is a draft until this note is `locked`. How to fill it in: [[Conventions]].

## 1. What the problem statement says

> "on-the-spot payment capture or payment links" (Core); "instant digital receipt to the borrower" (Essentials)

Source: [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope]], verbatim text in [[Original-Problem-Statement]].

**Our reading:** An agent can take payment there and then (on the spot) or send the borrower a payment link, and the borrower gets a digital [[G5 Paying Back#Receipt|receipt]] straight away [[Original-Problem-Statement]]. See [[G5 Paying Back#QR Code Payment|QR payment]] and [[G5 Paying Back#Cash Collection Rules|cash rules]]. **Why it matters:** a willing borrower in front of an agent is the best moment to collect. RBI requires a prompt receipt ([[Compliance Rules Register#CR-05 Prompt receipt|CR-05]]), and repayment must land directly in the lender's account, never a third party's ([[Compliance Rules Register#CR-08 Repayment direct to the lender|CR-08]]) [[Research Report#The rules that bind RecoverIQ|Research Report §2 rules table]]. Agent reviews report cash wrongly attributed (a ₹39,000 entry against the wrong agent, ⚠ single review) [[Research Report#Low-star review themes (field-agent apps)|Research Report §4 review themes]]. **Not settled here:** supported modes, receipt content, provisional vs final receipts, and partial payments (section 11). This note covers taking money; [[R10 Payment Confirmation|R10]] covers when it counts as paid.

**Assumptions in force:** [[Assumptions#AS4 Live versus simulated channels|AS4]]

## 2. Users, trigger, inputs, outputs

_Who uses it, what starts it, what goes in, what comes out._

- **Personas:** [[P1 Field Recovery Agent|P1]] displays on-spot QR or records cash on `S19` (`F9`); [[P5 Borrower|P5]] pays on the Razorpay checkout link (`X1`, `J3`) or hands over cash and receives a receipt (`S23`, [[Compliance Rules Register#CR-05 Prompt receipt|CR-05]]); [[P2 Level-2 Manager|P2]] generates links on `S4` (`O7`) and verifies branch cash deposits (`O32`).
- **Trigger:** Agent taps "Collect payment" (`S19`), manager creates a link on `S4` (`O7`), digital nudge embeds a link ([[R08 Digital Nudges|R8]]), or agent records an on-spot cash collection (`S19`, `O30`).
- **Inputs:** `case_id`, due amount and principal/interest/penal breakdown (`CR-16`), unique `reference_id` (≤ 40 chars) for payment-link creation (`E15`), or cash capture fields (amount < ₹2,00,000, GPS stamp, receipt photo, borrower language `E6`).
- **Outputs:** `PaymentLink` (`E15`) with `short_url` / QR payload (`O7`), `PROVISIONAL` cash `Payment` (`E16`) + immediate provisional `Receipt` (`E18`) + immediate nudge pause, or final digital `Receipt` (`E18`) via SMS/email on confirmation ([[R10 Payment Confirmation|R10]]); hard rejection at `>= ₹2,00,000` cash (`CR-19`) ([[Feature Catalogue|F9]], [[04 Stress Test]] #11).

## 3. Business rules

_Number each rule `R09-BR1`, `R09-BR2`, … One rule per line, with exact values._

> **Decided by the owner on 2026-12-05 (wave 3 grilling sitting, [[Decision Log]]).** Every rule below was accepted as written. Numbers marked "a starting point, not sourced" are now decisions; field interviews (`OQ-06`) may revise them through the change process in [[Conventions]] §4.

1. **R09-BR1 Modes.** (a) **QR on the agent's phone**: the case's payment link shown as a QR code; online only. (b) **Link sent to the borrower** by SMS or email, the same link ([[R08 Digital Nudges|R8]]). (c) **Cash**, under R09-BR3. No cheques in v1. Offline, only cash works; the QR button reads "Needs network" ([[R07 Offline Capability|R7]]-BR2). UPI payment links are not supported in test mode, so v1 uses standard links ([[Research Report#^src-45|45]]).
2. **R09-BR2 Links.** Created on the lender's own Razorpay account ([[Compliance Rules Register#CR-08 Repayment direct to the lender|CR-08]]), only when an agent, manager or nudge needs one, because test mode allows 30 links per business ([[Research Report#^src-45|45]]). One active link per case: creating a new one first cancels the old one, which Razorpay allows only while it is in `created` state ([[Sources#^src-211|211]]). `reference_id` = case ID plus an attempt number (≤ 40 characters, [[Research Report#^src-45|45]]). `amount` = the overdue amount by default; the agent or manager may lower it to what the borrower offers, never below ₹1 ([[Research Report#^src-45|45]]) or above the overdue amount. `accept_partial = false` (default, [[Sources#^src-212|212]]), so a link is paid in full or not at all, and the agent makes a smaller link instead. `notify = false`: we send the message ourselves. `expire_by`: **24 h** for an on-the-spot QR, **7 days** for a nudge link and for a link that a manager makes on W04 (decided 2026-12-16) (a starting point, not sourced; minimum 15 min, [[Research Report#^src-45|45]]).
3. **R09-BR3 Cash.** Amount > 0 and at most the overdue amount. Refused at **₹2,00,000 or more**, counted per payment and per borrower per day across all agents ([[Compliance Rules Register#CR-19 Statutory cash-receipt limit|CR-19]]); the phone checks what it knows, and with a network it also asks the server **before** the agent takes the cash ([[API Contracts]] `O107`, decided 2026-12-16). The server checks again at sync. Rejected cash does not count, because the agent records it again. If a cash entry that breaks the limit arrives by sync, it is kept (the money was taken), flagged as a violation and escalated to the L2 manager ([[R15 Audit and Compliance|R15]]-BR5). The GPS fix of R06-BR1 is stored with it. The payment is `PROVISIONAL` until the deposit is confirmed ([[R10 Payment Confirmation|R10]]-BR5).
4. **R09-BR4 Receipt content.** Receipt number (`<portfolio code>-<yyyymm>-<6-digit sequence per lender>`; a provisional receipt made offline carries a number derived from its `client_uuid`: `PROV-` and its first 12 hexadecimal characters in capitals, and the FINAL receipt gets the sequence number; decided 2026-12-07); lender name (the money is owed to the lender, [[Compliance Rules Register#CR-08 Repayment direct to the lender|CR-08]]); borrower name and the last 4 digits of the loan account; amount and mode; date and time; collecting agent's name and ID card number ([[Compliance Rules Register#CR-17 Agent ID, authorisation and customer confidentiality|CR-17]]); for digital payments the gateway payment ID; dues before this payment, split as [[Compliance Rules Register#CR-16 Penal charge transparency and no capitalisation|CR-16]] requires; the label **PROVISIONAL** or **FINAL**; the grievance contact ([[Compliance Rules Register#CR-07 Grievance mechanism|CR-07]]); the borrower's language ([[Compliance Rules Register#CR-15 Vernacular borrower communication|CR-15]]); in the demo, "SYNTHETIC DEMO DATA". How the lender applies the money across principal, interest and charges happens in the lender's books and is not on the receipt.
5. **R09-BR5 Provisional versus final.** Digital payments get only a FINAL receipt, sent when [[R10 Payment Confirmation|R10]] confirms them. Cash gets a PROVISIONAL receipt at hand-over, on screen at once and by SMS or email as soon as the phone is online, stating "Final receipt follows when the lender confirms the deposit"; the FINAL receipt follows the deposit confirmation ([[R10 Payment Confirmation|R10]]-BR5). This is our reading of "promptly" in [[Compliance Rules Register#CR-05 Prompt receipt|CR-05]].
6. **R09-BR6 Partial payments.** Allowed, by cash or by a smaller link. A confirmed amount below the overdue amount lowers it and leaves the status unchanged ([[R21 Shared Case Record|R21]]-BR3); the effect on a promise is [[R11 Promise-to-Pay and Escalation|R11]]-BR3.

## 4. States and transitions

_The statuses this function owns and what moves a record between them. Write "Not applicable" if none._

Proposed (see the banner in §3). Payment link: `CREATED → PAID | CANCELLED | EXPIRED` (Razorpay also has `partially_paid` [[Sources#^src-210|210]], which `accept_partial = false` avoids). Payment: cash `PROVISIONAL → CONFIRMED | REJECTED` ([[R10 Payment Confirmation|R10]]-BR5); digital payments are created `CONFIRMED`.

## 5. Edge cases and failures

_What can go wrong, and what the system does in each case._

1. **Cash payment ambiguity causing attribution disputes or continued harassment:** `Collections PWR` (1★ Sep 2026) documents a field agent disputing *"a ₹39,000 cash payment/collection that has been shown under my name"* [[Sources#^src-127|127]]; leaving cash provisional without pausing nudges harasses paying borrowers, while marking `PAID` without deposit confirmation enables cash leakage ([[04 Stress Test]] #11; [[Field App Review Themes]]).
2. **Cash collection reaching ₹2,00,000 statutory cap:** Merely flagging cash `>= ₹2,00,000` exposes non-exempt NBFCs to a 100% penalty (`CR-19` — Income-tax Act 2025 `s.186`/`s.451` replacing `s.269ST` [[Sources#^src-175|175]], `OQ-05`); app and API must hard-block at the threshold ([[04 Stress Test]] #11).
3. **Offline QR generation failure:** Creating a dynamic Razorpay payment link/QR on `S19` requires network access and fails indoors or offline unless `S19` marks QR unavailable offline and guides to cash provisional capture or online retry ([[02 UX Brief#Screen inventory|02 UX Brief › S19]]).
4. **Duplicate `reference_id` rejection or premature link expiry:** Reusing a `reference_id` (>40 chars or already attempted) returns HTTP `400`/`409` from Razorpay [[Research Report#^src-45|45]], and `expire_by` must sit ≥ 15 min in the future ([[03 Data and APIs#1. Payment gateways (test or sandbox mode)|03 Data and APIs §1]]).
5. **Pooled fund settlement breach & sandbox KYC blockers:** Collecting into a RecoverIQ/LSP pool account breaches `CR-08` [[Research Report#^src-8|8]], while Stripe India (invite-only) and PhonePe/Paytm merchant onboarding block ₹0 student demos compared to Razorpay/Cashfree test modes [[Research Report#^src-44|44]][[Research Report#^src-49|49]] ([[03 Data and APIs#1. Payment gateways (test or sandbox mode)|03 Data and APIs §1]]).

## 6. Compliance rules that apply

_Link each rule in the [[Compliance Rules Register]] and say how this function obeys it._

- [[Compliance Rules Register#CR-05 Prompt receipt|CR-05]]: Issues a provisional receipt immediately on cash capture (pausing nudges) and an instant digital receipt upon confirmed digital/deposit payment [[Research Report#^src-1|1]][[04 Stress Test]].
- [[Compliance Rules Register#CR-08 Repayment direct to the lender|CR-08]]: Generates payment links and QR codes directly on the lender's own gateway/bank account without any intermediary pool account [[Research Report#^src-8|8]].
- [[Compliance Rules Register#CR-15 Vernacular borrower communication|CR-15]]: Sends payment link messages and receipts in the borrower's preferred language [[Research Report#^src-17|17]].
- [[Compliance Rules Register#CR-16 Penal charge transparency and no capitalisation|CR-16]]: Discloses principal, normal interest, and any penal charge quantum/reason cleanly without capitalisation [[Research Report#^src-17|17]].
- [[Compliance Rules Register#CR-19 Statutory cash-receipt limit|CR-19]]: Enforces a hard block in app and API at the configurable statutory cash-receipt threshold (`OQ-05`) [[Sources#^src-175|175]][[04 Stress Test]].

## 7. How competitors do it

_Link notes in `03-competitors`. See [[Competitor Matrix]]._

- [[Manual Spreadsheets and WhatsApp]]: **partly** — Cash and ad-hoc QR screenshots lack standardized instant digital receipts ([[Compliance Rules Register#CR-05 Prompt receipt|CR-05]]) [[Sources#^src-141|141]].
- [[Credgenics]]: **yes** — Digital receipt generation in `CG Collect` and payment links during calls (vendor claim) [[Sources#^src-104|104]][[Sources#^src-105|105]].
- [[Mobicule mCollect]]: **yes** — Dynamic UPI QR, payment links, cash-in-hand limits, and instant PDF/SMS receipts (vendor claim) [[Research Report#^src-23|23]][[Sources#^src-122|122]].
- [[Bank In-House Apps]]: **yes** — Issues digital receipts across payment modes and receipt batches (`IDFC SmartCollect`, `IDBI Collect`) [[Research Report#^src-26|26]][[Sources#^src-126|126]].
- [[DPDzero]]: **partly** — Sends payment links across digital and voice journeys (vendor claim) [[Sources#^src-108|108]]; field-agent cash/QR receipt workflows are `unknown`.
- [[Vymo CollectIQ]]: **yes** — On-the-spot digital payment gateway integration during visits (vendor claim) [[Research Report#^src-29|29]][[Sources#^src-116|116]]; cash receipt flow is `unknown`.
- [[Spocto X]]: **partly** — Supports digital payment links and `Smart Settle` (vendor claim) [[Sources#^src-111|111]]; field-agent cash/receipt handling is `unknown`.
- [[Channel Vendors]]: **yes** — In-call UPI links/collect (`Gnani` + Razorpay) and 1-click chat UPI bill pay (`Gupshup`) (vendor claim) [[Sources#^src-133|133]].
- [[Enterprise Collections Suites]]: **yes** — UPI/QR/payment links, digital receipts, and eNACH representation (`Garner`) (vendor claim) [[Research Report#^src-34|34]][[Sources#^src-136|136]].

See [[Competitor Matrix]].

## 8. Options and chosen approach

_What we considered, what we chose, and why._

**Current plan (draft, from [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]]):**

Razorpay test-mode payment link (`reference_id` = instalment ID) [[Research Report#^src-45|45]], shown as a [[G5 Paying Back#QR Code Payment|QR]] on the agent's phone for on-the-spot payment. **Cash path:** a provisional receipt is issued immediately → nudges paused → the agent's deposit is confirmed by the lender's bank → the case moves to paid. Cash of ₹2 lakh or more is **blocked** (section 269ST; ⚠ the section number may differ under the Income-tax Act 2025). Final receipt sent by SMS/email on confirmation

**In the demo:** Real (test mode)

**External services:** [[Integration - Payments]]

**Options considered:**

1. **Razorpay test mode Payment Links + on-screen dynamic QR + provisional cash path (`< ₹2,00,000` hard block):**
   - *Pros:* Pre-KYC test mode (`rzp_test_`) works at ₹0 [[Research Report#^src-44|44]], unique `reference_id` prevents duplicate link creation [[Research Report#^src-45|45]], settlement flows directly into the lender's gateway (`CR-08`), and the provisional cash flow handles field cash safely (`K8`) [[04 Stress Test]].
   - *Cons:* Test UPI (`success@razorpay`) simulates settlement [[Research Report#^src-48|48]], and Razorpay requires public HTTPS rather than `localhost`/`ngrok` [[Research Report#^src-47|47]].
2. **Cashfree Sandbox or PhonePe/Paytm UAT:**
   - *Pros:* Cashfree provides a pre-KYC sandbox with test VPAs as an easy fallback [[Research Report#^src-49|49]].
   - *Cons:* PhonePe and Paytm UAT sandboxes likely require merchant onboarding, blocking student setups [[03 Data and APIs#1. Payment gateways (test or sandbox mode)|03 Data and APIs §1]].
3. **Static UPI QR (`upi://pay`) or self-built mock gateway only:**
   - *Pros:* Static QR works offline with zero gateway onboarding.
   - *Cons:* Static UPI QRs lack reliable per-instalment webhook confirmation ([[R10 Payment Confirmation|R10]]), and mock-only flows underdeliver against `AS4` real-sandbox goals [[Research Report#5. Data and APIs|Research Report §5]].

Sources: [[Research Report#5. Data and APIs|Research Report §5]], [[Research Report#7a. Requirements coverage (Prescribed mode)|§7a]], [[03 Data and APIs#1. Payment gateways (test or sandbox mode)|03 Data and APIs §1]], [[04 Stress Test]] #11, [[Research Report#^src-44|44]]–[[Research Report#^src-49|49]].

**Decision:** not yet recorded in [[Decision Log]].

## 9. Dependencies

_What this needs from other requirements, and what needs this._

- Related requirements: [[R08 Digital Nudges|R8]] · [[R10 Payment Confirmation|R10]]
- Draft features that carry it:
  - F9 Payment collection and receipts ([[01 Product Brief#Features|Product Brief › Features]])

## 10. Acceptance criteria

_What a judge can see that proves it works. Each line must be testable._

> **Derived by AI on 2026-12-05 from the decided rules; accepted when the note was locked on 2026-12-05.** Each line checks the proposed rules in §3 and changes when they change. The ID (`R09-AC1` …) is proposed as the test ID in [[Test Plan]] and [[Traceability Matrix]]. **Live**: shown in the demo; **Test**: automated test; **Slide**: shown as evidence, not run. These replace the draft lines copied from [[01 Product Brief]].

1. **R09-AC1** (Live) The agent shows a QR for the case's payment link; creating a new link cancels the previous one, so a case has at most one active link (R09-BR1, R09-BR2).
2. **R09-AC2** (Test) A link amount below ₹1 or above the overdue amount is refused; every link has `accept_partial = false` and a unique `reference_id` of at most 40 characters (R09-BR2).
3. **R09-AC3** (Test) Cash of ₹2,00,000 or more, per payment or per borrower per day, is refused on the phone and on the server; one that arrives by sync is kept, flagged and escalated to the L2 manager (R09-BR3).
4. **R09-AC4** (Live) Cash gives a PROVISIONAL receipt on screen at once; the case status does not change and nudges pause ([[R21 Shared Case Record|R21]]-BR4, R09-BR5).
5. **R09-AC5** (Live) A digital payment gets a FINAL receipt within seconds of confirmation, carrying every field in R09-BR4 (R09-BR4, R09-BR5).
6. **R09-AC6** (Test) A confirmed payment below the overdue amount lowers it and leaves the status unchanged (R09-BR6).

## 11. Open questions

_Anything unanswered. Tick when answered and move the answer into the section above._

- [x] Which payment modes are supported on the spot (QR, link, cash)?
  - **Decided 2026-12-05:** accepted as proposed: R09-BR1, R09-BR2, R09-BR3.
- [x] What does a receipt contain, and when is it provisional versus final?
  - **Decided 2026-12-05:** accepted as proposed: R09-BR4, R09-BR5.
- [x] Are partial payments allowed, and how do they change the case?
  - **Decided 2026-12-05:** accepted as proposed: R09-BR6.

Vault-wide questions live in [[Open Questions]].

## Sources

- [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]]
- [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope]]
