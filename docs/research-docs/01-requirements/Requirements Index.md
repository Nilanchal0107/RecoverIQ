---
type: index
updated: 2026-12-01
tags: [index]
---

# Requirements Index

One note per requirement in the problem statement. `R1–R20` are functions; `R21–R24` are qualities the whole product must have. "What it is" is a one-line summary; the full explanation is the **Our reading** paragraph in section 1 of each note. Each note's `status` field says whether it is safe to build from (see [[Conventions]]).

| ID | Note | What it is | Priority | Draft features |
|---|---|---|---|---|
| R1 | [[R01 Case Intake]] | Load overdue accounts with their DPD; one case per account, re-imports update instead of duplicating | must | F1 |
| R2 | [[R02 Risk Scoring and Ranked Queue]] | Score every case with reasons; rank the work queue by that score | must | F2 |
| R3 | [[R03 Channel Decision]] | Route high-risk cases to field agents and low-risk cases to digital self-cure | must | F3 |
| R4 | [[R04 Allocation]] | Assign field cases to eligible agents by pin code, bucket, proximity, performance and risk; reassign and balance load | must | F4, F15 |
| R5 | [[R05 Agent Mobile App]] | Agent phone app with prioritised worklist, case history, and call and visit log | must | F5 |
| R6 | [[R06 Visit and Location Tracking]] | Stamp each visit check-in with time and GPS so managers can verify it | must | F6 |
| R7 | [[R07 Offline Capability]] | App works without signal; cached data and queued actions sync safely when it returns | must | F7 |
| R8 | [[R08 Digital Nudges]] | SMS, WhatsApp and email reminders with payment links, within frequency caps and quiet hours | must | F8, F15 |
| R9 | [[R09 Payment Collection and Receipt]] | Collect on the spot or by payment link; borrower gets an instant digital receipt | must | F9 |
| R10 | [[R10 Payment Confirmation]] | Mark paid only on gateway confirmation; never post the same payment twice | must | F10 |
| R11 | [[R11 Promise-to-Pay and Escalation]] | Track every promise to pay; broken promises trigger next action or escalation; disputes go to their owner | must | F11 |
| R12 | [[R12 Dashboards]] | Role-restricted live dashboards: collection rate, ageing, cost per recovery, agent performance, field activity | must | F12 |
| R13 | [[R13 Agent Leaderboard]] | Agent leaderboard and progress view built only from real outcomes | must | F13 |
| R14 | [[R14 Learning Loop]] | Feed outcomes back into scores and next-best actions, explainably, with manager approval | must | F14 |
| R15 | [[R15 Audit and Compliance]] | Log every action; enforce contact-time and fair-practice rules in the system | must | F15, F16, F21 |
| R16 | [[R16 Security and Privacy]] | Least-privilege access, encryption, masked personal data, and a retention policy | must | F17, F21 |
| R17 | [[R17 Role Permissions]] | Four role-based views (Agent, L2, L1, Executive) with masked customer data | must | F12, F17 |
| R18 | [[R18 Default Classification]] | Flag a borrower as default by a configurable missed-EMI rule | must | F18 |
| R19 | [[R19 Sentiment View]] | Borrower sentiment by person, city and state | must | F19 |
| R20 | [[R20 Borrower Note Capture]] | Capture the borrower's own words by typing or multilingual voice, time-stamped on the case | must | F20 |
| R21 | [[R21 Shared Case Record]] | One shared case record; same status in every agent, manager and executive session | must | F5, F7 |
| R22 | [[R22 Mobile-First Auditable Scalable]] | Whole product is mobile-first, auditable, compliance-aware and scales branch → multi-region | must | F1, F15, F16, F22 |
| R23 | [[R23 Prototype and Pilot-to-Scale]] | Working demonstrable prototype plus a credible pilot-to-scale path | must | F22, F23 |
| R24 | [[R24 AI-Driven Approach]] | Bonus: an AI-driven approach is encouraged; rule-based logic is equally acceptable | bonus | F2, F14 |
