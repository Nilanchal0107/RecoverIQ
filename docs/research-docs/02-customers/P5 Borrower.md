---
type: customer
id: P5
status: researching
owner: AI
updated: 2026-12-01
tags: [customer]
---

# P5 Borrower

> **Status: researching (drafted by AI, pending teammate review).** Expands the stub copied from [[01 Product Brief#Personas|Product Brief › Personas]] using RBI Ombudsman data, borrower-app reviews, LocalCircles survey findings, NPCI/IAMAI usage data, and statutory borrower protections.

## 1. Snapshot

- **Who:** Overdue retail, two-wheeler, personal-loan, credit-card, or [[G2 Who Lends and Who Sets the Rules#Microfinance|microfinance]] borrower (drawn from bases such as India's `6.4 crore` live MFI borrowers [[Sources#^src-165|165]] or `10.7 crore` credit cards [[01 Domain and Regulation#3. Market size and pain numbers|01 Domain and Regulation §3]])—or their [[G1 Money and Loans#Guarantor|guarantor]], who is the only other person an agent may legally contact [[Compliance Rules Register#CR-01 Contact window|CR-01]].
- **Situation:** Missed one or more [[G1 Money and Loans#EMI (Equated Monthly Instalment)|EMIs]] (often starting as a "technical" [[G3 When Payments Stop#Bounce|auto-debit bounce]] from insufficient balance on debit day [[01 Domain and Regulation#1.1 The delinquency lifecycle (plain language)|01 Domain and Regulation §1.1]], temporary income/medical disruption, or multi-loan stress—CRIF notes `6.6%` PAR 31–180 among MFI borrowers with `>3` lenders vs `1.6%` overall in Sep 2026 [[Sources#^src-165|165]]). Receives nudges, calls, or field visits; may pay, give a [[G4 Collecting the Money#PTP (Promise to Pay)|PTP]], or raise a [[G4 Collecting the Money#Dispute|dispute]].
- **Current workaround:** Endures repeated calls at odd hours, unidentifiable 10-digit personal numbers, reminder calls continuing after auto-debit or cash payment succeeds (`CF Collections` reviews [[Sources#^src-128|128]]), English-only legal/fee messages, and unprotected personal loan data circulated across third-party agencies [[Sources#^src-139|139]].
- **Needs:** Respectful contact strictly inside permitted hours (`08:00–19:00` [[Compliance Rules Register#CR-01 Contact window|CR-01]]), identifiable lender/agent details (`24 h` pre-visit notice [[Compliance Rules Register#CR-03 Pre-visit notice|CR-03]] and `1600`-series numbers [[Research Report#^src-11|11]]), vernacular clarity (`Fair Practices Code ¶10` [[Research Report#^src-17|17]]), frictionless [[G5 Paying Back#UPI (Unified Payments Interface)|UPI]]/[[G5 Paying Back#Payment Link|payment link]] payment settling directly to the lender (`CR-08`), instant [[G5 Paying Back#Receipt|receipt]] (`CR-05`), and immediate stop to reminders once paid (`D2`) [[Decision Log]].

## 2. A day in their work

_Note: `P5` is the borrower receiving recovery communications rather than a logged-in RecoverIQ app user (`D6 Borrower self-cure page` was scored but not selected in [[Decision Log]]). The flow below traces how `P5` experiences RecoverIQ via nudges, calls, visits, and payment links (draft journey `J3` in [[02 UX Brief#Journeys|02 UX Brief › Journeys]])._

1. **EMI bounce & early digital self-cure (`S23`, `R8`):** After an EMI [[G3 When Payments Stop#Bounce|bounce]] puts the loan into `1+ DPD` (`SMA-0`), a low-risk borrower enters the digital [[G4 Collecting the Money#Self-Cure|self-cure]] track ([[R03 Channel Decision|R3]]) instead of an immediate threatening call. Only between `08:00–19:00` ([[Compliance Rules Register#CR-01 Contact window|CR-01]], or `09:00–18:00` for microfinance if configured per [[01 Domain and Regulation#2.1 RBI recovery-agent directions 2026 (final; effective 1 Jan 2027). THE core rulebook|01 Domain and Regulation §2.1]]), and subject to per-borrower cross-loan [[G7 Rules That Protect Borrowers#Frequency Cap|frequency caps]] ([[04 Stress Test]] #18), `P5` receives a polite vernacular SMS, email, or opted-in utility reminder (`CR-12` disclosed in [[Decision Log]]) stating clear dues/penal-charge reasons (`FPC ¶30` [[Research Report#^src-17|17]]), a Razorpay payment link ([[R08 Digital Nudges|R8]]), and mandatory [[G7 Rules That Protect Borrowers#Grievance Redressal and GRO|grievance officer]] details ([[Compliance Rules Register#CR-07 Grievance mechanism|CR-07]]).
2. **One-tap payment & instant quiet (`X1`, `R9`, `R10`):** Taps the payment link and pays via familiar [[G5 Paying Back#UPI (Unified Payments Interface)|UPI]] apps on the Razorpay-hosted page ([[02 UX Brief#Personas recap (UX traits)|02 UX Brief]]) directly into the lender's bank account ([[Compliance Rules Register#CR-08 Repayment direct to the lender|CR-08]]). Upon webhook confirmation (`R10`), `P5` receives an instant digital receipt ([[Compliance Rules Register#CR-05 Prompt receipt|CR-05]]) and all pending reminders/calls stop immediately ([[Differentiator Register#D2 Payment Truth|D2]]).
3. **If unable to pay immediately — pre-visit notice & masked call (`CR-03`, `CR-02`):** If escalated to field (`R3`), `P5` receives an automatic SMS/email **at least 24 hours prior** naming the recovery agency and contact ([[Compliance Rules Register#CR-03 Pre-visit notice|CR-03]]) before any visit can check in. Incoming bridged calls carry the lender's identifiable `1600`-series number ([[Research Report#^src-11|11]]), announce call recording ([[Compliance Rules Register#CR-02 Call recording and retention|CR-02]]), and avoid exposing `P5`'s raw phone number on an agent's personal dialer ([[R16 Security and Privacy|R16]]).
4. **In-person conversation, honest note capture, or dispute (`R20`, `R11`, `R9`):** During an in-hours visit, the agent records `P5`'s actual reason (e.g., medical expense, delayed wages, crop cycle) in `P5`'s local language ([[R20 Borrower Note Capture|R20]]), logs an agreed [[G4 Collecting the Money#PTP (Promise to Pay)|PTP]] date, or collects via dynamic UPI QR / provisional cash receipt (pausing nudges immediately while deposit clears, [[04 Stress Test]] #11). If `P5` asserts they already paid or disputes the charge, the case routes to a dispute owner while reminders pause ([[Assumptions#AS5 Promise-to-pay routing|AS5]]).

## 3. Goals

- **Resolve overdue EMIs without humiliation or privacy loss:** Pay or restructure dues calmly without calls to relatives, workplace shaming, or exposure of personal phone/loan details [[Compliance Rules Register#CR-06 No harsh methods|CR-06]][[01 Domain and Regulation#2.1 RBI recovery-agent directions 2026 (final; effective 1 Jan 2027). THE core rulebook|01 Domain and Regulation §2.1]].
- **Clear, vernacular proof of dues and payment:** Understand the exact overdue amount and any penal charges in a language they read (`FPC ¶10, ¶30` [[Research Report#^src-17|17]]) and receive immediate payment acknowledgement (`CR-05`) that actually stops further recovery calls [[Sources#^src-128|128]].
- **Fair treatment during genuine distress or disputes:** Have their actual circumstances recorded (`R20`) and disputes investigated rather than facing automated repeated calls [[Original-Problem-Statement]][[Assumptions#AS5 Promise-to-pay routing|AS5]].

## 4. Pains, with evidence

1. **Relentless harassment even after payment / active auto-debit:** Borrower-facing Play Store reviews on Capital Float's `CF Collections` (`com.capitalfloat.collections`, 2.9★, 219 reviews) complain: *"Repeated phone calls early morning every day… they call 3 times everyday until you pick up… auto debit… executed successfully every month. Why can't they just send a sms."* [[Sources#^src-128|128]][[Field App Review Themes]]
2. **Odd-hour calls, extortion, contact-list misuse, and coercive recovery:** LocalCircles' Aug 2024 survey found **61%** of instant-loan-app users (up from `54%` in 2022) reported extortion, data misuse, or harassment during recovery—including abusive calls and contacting phone-book relatives [[Sources#^src-162|162]]. Extreme physical/mental coercion led to the 2022 Hazaribagh incident (`Mahindra Finance` ban [[Research Report#^src-16|16]]) and criminal anti-coercion laws in Karnataka (Act 15 of 2025) and Tamil Nadu (2025) [[Research Report#^src-14|14]][[Research Report#^src-15|15]].
3. **High volume of loan-related grievances:** RBI received **13,34,244** Ombudsman complaints in FY 2024–25 (`+13.55%` YoY), with **Loans and Advances forming the largest share at 29.25%** [[Research Report#^src-13|13]][[Research Report#^src-78|78]], following ~12,903 Ombudsman complaints specifically tied to digital lending apps and recovery harassment during Apr 2021–Nov 2022 [[Sources#^src-166|166]].
4. **Unidentified 10-digit callers and multi-loan bombardment:** Borrowers receive calls from random personal numbers rather than TRAI-mandated `1600`-series banking lines [[Research Report#^src-11|11]], and multi-loan borrowers (`6.6%` PAR 31–180 when holding `>3` loans [[Sources#^src-165|165]]) suffer multiplied contact attempts when lenders count caps per account instead of per borrower ([[04 Stress Test]] #18).
5. **Unprotected PII leakage across external agencies:** Manual workflows distribute borrower names, phones, and addresses in unprotected Excel sheets across dozens or hundreds of small agencies [[Sources#^src-139|139]].
6. **Language and fee-opacity friction:** Communication in English-only legalese obscures overdue breakdowns and penal charges despite RBI's Fair Practices Code requiring vernacular communication (`¶10`) and explicit penal-charge disclosure (`¶30`) [[Research Report#^src-17|17]].

## 5. What they need from RecoverIQ

Requirements whose draft features in [[01 Product Brief#Features|Product Brief › Features]] name this persona: [[R08 Digital Nudges|R8]] · [[R09 Payment Collection and Receipt|R9]] · [[R10 Payment Confirmation|R10]] *(plus borrower-protection impacts from [[R11 Promise-to-Pay and Escalation|R11]], [[R15 Audit and Compliance|R15]], [[R16 Security and Privacy|R16]], and [[R20 Borrower Note Capture|R20]])*.

- **Respectful, compliant, vernacular nudges (`F8`, `F15` · `D1` · `S23`):** Delivery strictly inside `08:00–19:00` (`CR-01`), cross-loan frequency caps counted **per borrower** ([[04 Stress Test]] #18, `CR-06`), borrower-language message templates (`FPC ¶10`), mandatory grievance officer footer (`CR-07`), and `24 h` prior notice naming the agency before any first visit (`CR-03`). *(WhatsApp uses opted-in utility reminders behind a kill switch with policy limits disclosed per [[Decision Log]].)*
- **Frictionless UPI / link payment & instant receipt (`F9` · `S19`, `S23`):** Direct-to-lender Razorpay payment links (`CR-08`) and on-spot QR, with instant digital receipt (`CR-05`)—or provisional cash receipt with immediate nudge pause ([[04 Stress Test]] #11).
- **Gateway-confirmed auto-stop (`F10` · `D2`):** Pending reminders and dialer queues cancel automatically the moment the gateway webhook confirms payment (`R10`) or a dispute opens (`R11`, [[Assumptions#AS5 Promise-to-pay routing|AS5]]).
- **Voice captured in their own words & PII protection (`F17`, `F20`, `F21`):** Multilingual speech-to-text (`R20`) preserves the borrower's actual explanation accurately, while agent-side phone masking (`R16`), AES-GCM encryption, and `1600`-series bridged calling (`F21`, pending `S2`) protect borrower privacy (`CR-10`).

## 6. Device, language and working conditions

- **Device & connectivity:** Any phone—ranging from basic feature/voice phones receiving SMS and `1600`-series calls to budget Android smartphones (`02 UX Brief`) opening Razorpay UPI checkout links [[02 UX Brief#Personas recap (UX traits)|02 UX Brief]]. Counterpoint Research (H1 2026) highlights sharp affordability pressure on sub-₹10,000 smartphones (`+32%` price hike, `-65%` shipments [[Sources#^src-164|164]]), reinforcing why SMS/voice-first fallbacks remain essential alongside smartphone UPI links.
- **Digital payment readiness:** NPCI data for October 2026 records **25.47 billion UPI transactions** worth **₹31.53 lakh crore** across **758 live banks** (exceeding `24,162 crore` transactions in FY 2025–26) [[Sources#^src-163|163]], showing high baseline UPI familiarity—though cash collection persists in Tier-2/3 and rural pockets (`R9`).
- **Language & rural reach:** IAMAI & Kantar's *Internet in India 2025* report counts **958 million** active internet users—**548 million (~57%) in rural India**—with roughly **98%** consuming content in Indic languages [[Sources#^src-170|170]]. RBI Fair Practices Code `¶10` explicitly mandates borrower communications in vernacular language understood by the borrower [[Research Report#^src-17|17]].
- **Literacy & accessibility:** Wide variance in financial and digital literacy [[02 UX Brief#Personas recap (UX traits)|02 UX Brief]]; borrower messages and Razorpay payment pages must stay concise, jargon-free, and avoid forcing app downloads.

## 7. Quotes and evidence

- **Borrower review (`CF Collections`, `com.capitalfloat.collections`, 2.9★, 219 reviews, 1★ Apr 2020):** *"Repeated phone calls early morning every day… they call 3 times everyday until you pick up… auto debit… executed successfully every month. Why can't they just send a sms."* [[Sources#^src-128|128]]
- **LocalCircles borrower survey (Aug 2024):** **61%** of instant-loan-app users (or household/staff borrowers) reported experiencing extortion, data misuse, or harassment during recovery (up from `54%` in 2022), even as overall app usage fell from `14%` to `9%` post-RBI intervention [[Sources#^src-162|162]].
- **RBI Integrated Ombudsman Scheme (FY 2024–25):** **13,34,244** complaints (`+13.55%` YoY), with **Loans and Advances representing 29.25%**—the largest category [[Research Report#^src-13|13]][[Research Report#^src-78|78]]. Earlier digital-lending Ombudsman complaints reached **~12,903** between Apr 2021 and Nov 2022 [[Sources#^src-166|166]].
- **Statutory borrower rights:** Fair Practices Code `¶10` requires communications *"in the vernacular language or a language as understood by the borrower"* [[Research Report#^src-17|17]]; RBI 2026 directions mandate `08:00–19:00` hours (`para 100Y(4)`), contact restricted to borrower/guarantor (`para 100Y(1)`), 1-day prior visit notice (`para 100L`), prompt receipt (`para 100Y(9)`), and grievance officer contact (`para 100AA`) [[Research Report#^src-1|1]].
- **Evidence gap:** Direct interviews with overdue retail/MFI borrowers on preferred nudge channel/wording and whether a dedicated self-cure web portal (`D6`, currently unchosen in [[Decision Log]]) is needed over payment links alone have not been conducted.

## 8. Open questions

- [ ] Evaluate after Round 1 / for the 36-hour finals (`S1` plan (a) in [[Research Report#7e. Build order (owner plan, everything working before Round 1)|Research Report §7e]]) whether to promote `D6` ([[Differentiator Register#D6 Borrower Self-Cure Page|Borrower Self-Cure Page]]) so `P5` can also view dues, request a PTP, or file a dispute directly in their language without speaking to an agent.
- [ ] Validate how `P5` borrowers with multiple loans across one lender prefer bundled vs per-loan reminders when per-borrower frequency caps ([[04 Stress Test]] #18) throttle contacts.
- [ ] Check borrower-facing template translations (`S23`) in Hindi, Marathi, and English with native speakers before the 21 Dec freeze ([[04 Stress Test]] #20).

## Sources

- [[Decision Log]] · [[Assumptions#AS5 Promise-to-pay routing|AS5]] · [[Differentiator Register#D2 Payment Truth|D2]] · [[Differentiator Register#D6 Borrower Self-Cure Page|D6]]
- [[01 Product Brief#Personas|Product Brief › Personas]] · [[02 UX Brief#Journeys|UX Brief › J3]] · [[04 Stress Test]]
- [[Compliance Rules Register]] · [[01 Domain and Regulation#1.1 The delinquency lifecycle (plain language)|01 Domain and Regulation §1.1]] · [[01 Domain and Regulation#2. Regulation that binds the platform|§2]]
- [[Field App Review Themes]]
- [[Research Report#^src-1|1]] · [[Research Report#^src-11|11]] · [[Research Report#^src-13|13]]–[[Research Report#^src-17|17]] · [[Research Report#^src-78|78]]
- [[Sources#^src-128|128]] · [[Sources#^src-139|139]] · [[Sources#^src-162|162]]–[[Sources#^src-166|166]] · [[Sources#^src-170|170]]
