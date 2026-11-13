---
type: register
updated: 2026-11-13
tags: [register, differentiator]
---

# Differentiator Register

Ideas that go beyond what the problem statement asks for. Copied on 2026-11-13 from [[Research Report#6b. Differentiator candidates (impact × effort)|Research Report §6b]]; the choice of D1 and D5 is recorded in [[Decision Log]].

## D1 Compliance Guard

- **Idea:** **Compliance Guard**: a rules engine for the RBI 2026 directions (08:00–19:00 window, 24 h notice before the first visit, recording [[G7 Rules That Protect Borrowers#Consent and Opt-In|consent]] and 6-month retention, IIBF-only allocation, receipt, grievance footer) + a one-click **evidence pack per case** for audit
- **Evidence it answers:** New rules in force 1 Jan 2027 [[Research Report#^src-1|1]]; the RBI has penalised lenders for recovery conduct (e.g. barred Mahindra Finance from using third-party agents [[Research Report#^src-16|16]])
- **Impact / effort:** High / Med
- **Status:** chosen (headline differentiator)
- **Requirements it shapes:** [[R08 Digital Nudges|R8]] · [[R15 Audit and Compliance|R15]]

## D2 Payment Truth

- **Idea:** **Payment truth**: gateway-only "paid", deduplicated webhooks, instant receipt, nudges auto-stopped after payment, [[G5 Paying Back#Reconciliation|reconciliation]] view
- **Evidence it answers:** Stale payment status and cash-attribution reviews [[Research Report#^src-24|24]]; borrower harassed after paying (in notes)
- **Impact / effort:** High / Low
- **Status:** adopted as how we build R10
- **Requirements it shapes:** [[R10 Payment Confirmation|R10]]

## D3 Uplift Targeting

- **Idea:** **Uplift targeting + permanent hold-out** as the learning loop
- **Evidence it answers:** Tala write-up [[Research Report#^src-43|43]]; uplift literature
- **Impact / effort:** Med–High / High (no real treatment data; must be simulated)
- **Status:** scored, not chosen
- **Requirements it shapes:** none

## D4 Fair Leaderboard

- **Idea:** **Fair leaderboard**: difficulty-adjusted recovery, harsh-action and complaint penalties
- **Evidence it answers:** [[Research Report#7a. Requirements coverage (Prescribed mode)|R13]] "no fabricated rankings"; Yang et al. [[Research Report#^src-41|41]]; RBI para 100Z [[Research Report#^src-1|1]]
- **Impact / effort:** Med / Low
- **Status:** adopted as how we build R13
- **Requirements it shapes:** [[R13 Agent Leaderboard|R13]]

## D5 Field-Proof App

- **Idea:** **Field-proof app**: airplane-mode demo, visible outbox and sync state, device-bound session (no OTP loops), battery-aware GPS, works on a ₹8k phone
- **Evidence it answers:** Low-star review themes [[Research Report#^src-22|22]][[Research Report#^src-24|24]]–[[Research Report#^src-27|27]]
- **Impact / effort:** High / Med
- **Status:** chosen (headline differentiator)
- **Requirements it shapes:** [[R05 Agent Mobile App|R5]] · [[R07 Offline Capability|R7]]

## D6 Borrower Self-Cure Page

- **Idea:** **Borrower self-cure page in the borrower's language**: pay, set a PTP, raise a dispute, see the grievance officer
- **Evidence it answers:** Fair Practices Code vernacular rule [[Research Report#^src-17|17]]; the self-cure track in [[Research Report#7a. Requirements coverage (Prescribed mode)|R3]]
- **Impact / effort:** High / Med
- **Status:** scored, not chosen
- **Requirements it shapes:** none

## D7 LLM Voice Negotiator

- **Idea:** **LLM voice negotiator bot**
- **Evidence it answers:** Vaani-type projects [[Research Report#^src-38|38]]
- **Impact / effort:** Med / High
- **Status:** cut
- **Requirements it shapes:** none

## D8 Plain-Language Reason Codes

- **Idea:** **Plain-language reason codes** on every score, in the agent's language
- **Evidence it answers:** Only Lejit does this among open-source projects [[Research Report#^src-37|37]]; [[Research Report#7a. Requirements coverage (Prescribed mode)|R2]] "with reasons"
- **Impact / effort:** Med / Low
- **Status:** adopted as how we build R2
- **Requirements it shapes:** [[R02 Risk Scoring and Ranked Queue|R2]]

## D9 Visit Authenticity Check

- **Idea:** **Visit authenticity check**: check-in distance from the borrower's pin code, flagged when far
- **Evidence it answers:** [[Research Report#7a. Requirements coverage (Prescribed mode)|R6]] "so managers can verify field activity"
- **Impact / effort:** Med / Low
- **Status:** adopted as how we build R6
- **Requirements it shapes:** [[R06 Visit and Location Tracking|R6]]

## D10 Pre-Delinquency Early Warning

- **Idea:** **[[G3 When Payments Stop#Pre-Delinquency|Pre-delinquency]] early warning** (before the due date)
- **Evidence it answers:** —
- **Impact / effort:** Low (outside the "overdue accounts" scope) / Med
- **Status:** cut
- **Requirements it shapes:** none
