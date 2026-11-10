---
type: build-pack
event: Quasar 5.0 2027
doc: 02 UX Brief
feeds: UI/UX, wireframes
status: draft
created: 2026-11-09
tags: [hackathon, build-pack, ux]
---

# 02 UX Brief: RecoverIQ

> 📖 New to a finance term? Linked words open the [[Glossary]].

> RecoverIQ turns each [[G3 When Payments Stop#Due Date and Overdue|overdue]] loan into one scored case. [[G4 Collecting the Money#Field Agent|Field agents]] work cases on an offline-first Android app. Managers and executives use a role-restricted web app. Borrowers get compliant [[G4 Collecting the Money#Nudge|nudges]] with a [[G5 Paying Back#Payment Link|payment link]]. IDs are shared with docs 01, 03 and 04.

## Personas recap (UX traits)
| ID | Device | Language | Literacy / skill | Bandwidth | Accessibility / context |
|---|---|---|---|---|---|
| P1 Agent | Low-cost Android (design target ~₹8k phone, assumption) | Hindi / Marathi / English UI (K15) | Comfortable with WhatsApp-level apps (assumption) | Weak or none indoors | Outdoors, one hand, sunlight; battery matters |
| P2 L2 Manager | Laptop + phone | English (+ Hindi labels optional) | Spreadsheet-fluent | Office broadband | Many cases at once: dense tables |
| P3 L1 Manager | Laptop | English | Policy-minded | Broadband | Needs [[G7 Rules That Protect Borrowers#Audit Trail and Evidence Pack\|audit]] trails and explanations |
| P4 Executive | Laptop / tablet | English | Metrics-focused | Broadband | Glanceable KPIs |
| P5 Borrower | Any phone | Their own language ([[G7 Rules That Protect Borrowers#Fair Practices Code\|Fair Practices Code]]) | Varied | Varied | Receives messages only; pays on the [[G5 Paying Back#Payment Gateway\|Razorpay]]-hosted page |

## Journeys
**J1, golden demo path** (target ≤ 5 min; ★ = aha)
| # | Actor → action | System response | Screen |
|---|---|---|---|
| 1 | P4 opens the dashboard | KPIs for 2,000 synthetic cases, 3 states; "synthetic data" badge | S2 |
| 2 | P2 re-imports the same file | "0 new · 2,000 updated" | S12 |
| 3 | P2 opens the queue → top case | Score 82 + 3 reasons; routed Field | S3 → S4 |
| 4 ★ (≤ 60 s) | Digital case → nudges sent; P3 edits the [[G7 Rules That Protect Borrowers#Contact Window\|contact-window]] rule to end now → resend | Messages arrive on a team phone; resend **blocked: "Outside permitted contact window ([[G2 Who Lends and Who Sets the Rules#RBI (Reserve Bank of India)\|RBI]] para 100Y(4))"**; rule edit shown in the audit log | S4 → S7 → S4 |
| 5 | Judge pays with test [[G5 Paying Back#UPI (Unified Payments Interface)\|UPI]] | Case → PAID live; [[G5 Paying Back#Receipt\|receipt]] sent; pending nudges cancelled | S4 (live) |
| 6 ★ | P1: airplane mode on → check in, voice note, [[G4 Collecting the Money#PTP (Promise to Pay)\|PTP]] | Saved locally; outbox shows 3 pending | S14 → S15 → S16 → S18 → S20 → S21 |
| 7 | Airplane mode off | Syncs; transcript appears; manager view updates | S21 → S4 |
| 8 | `simulated_now` past the PTP date (visible banner) | PTP → Broken → L2 [[G4 Collecting the Money#Escalation\|escalation]] | S6 |
| 9 | P2 downloads the evidence pack | PDF/JSON with every contact + its check result + hash verification | S4 |
| 10 | Close: sentiment map, [[G6 Measuring Collections#Agent Performance and Fair Leaderboards\|leaderboard]], learning-loop proposal | | S9, S10, S8 |

**J2, agent's offline day:** S13 login (device-bound) → S14 worklist (cached) → S15 case → S17 call via bridge (online only; offline → "call when online" queued reminder) → S16 check-in (blocked locally if outside the window or before "visitable from") → S19 payment ([[G5 Paying Back#QR Code Payment|QR]] needs network; cash → provisional receipt) → S20 PTP → S21 sync.

**J3, borrower [[G4 Collecting the Money#Self-Cure|self-cure]]:** nudge (S23 template) → Razorpay-hosted payment page (X1) → receipt message (S23) → no further nudges.

**J4, manager [[G4 Collecting the Money#Allocation|allocation]] and escalation:** S5 allocation board → run allocation → review → bulk reassign → S6 escalations (broken PTPs, [[G4 Collecting the Money#Dispute|disputes]]) → assign the next action.

**J5, L1 governance:** S7 compliance rules → S8 [[G3 When Payments Stop#Default and Default Classification|default rule]] + learning-loop proposal → approve or reject → S11 audit log verify.

## Screen inventory
| S-id | Name | Purpose | Journeys | Key elements | Data (E) | Actions → F | States |
|---|---|---|---|---|---|---|---|
| S1 | Web login | Role sign-in | all web | Email/password, role badge | E4 | auth → F17 | error: locked/invalid |
| S2 | Executive dashboard | [[G1 Money and Loans#Portfolio\|Portfolio]] KPIs | J1 | [[G6 Measuring Collections#Collection Efficiency\|Collection rate]], [[G3 When Payments Stop#Ageing\|ageing]] by [[G3 When Payments Stop#Bucket\|bucket]], [[G6 Measuring Collections#Cost-to-Collect\|cost per recovery]], agent performance, live field map, synthetic badge | E8, E12, E16, E26 | filter by region/portfolio → F12, F22 | empty: "no cases imported" · loading skeleton |
| S3 | Case queue | Ranked work | J1, J4 | Score, top reason, [[G3 When Payments Stop#DPD (Days Past Due)\|DPD]] bucket, channel, owner, status; [[G7 Rules That Protect Borrowers#Data Masking\|masked]] borrower | E8, E9 | sort/filter; open case → F2, F3 | empty · loading |
| S4 | Case detail | One case record | J1, J4 | Score + reasons; timeline (calls, visits, nudges, payments, PTPs, notes + transcripts); compliance check results; evidence pack button; live status | E8, E9, E11–E16, E18, E19, E27 | override channel → F3 · send nudge → F8 · create payment link → F9 · download evidence pack → F15 · unmask (logged) → F17 · confirm cash deposit → F9, F10 (live PAID status comes from F10) | live update · blocked-action banner with reason |
| S5 | Allocation board | Assign / rebalance | J4 | Agents with load/capacity/[[G7 Rules That Protect Borrowers#IIBF Certificate\|IIBF]] status; unassigned cases; run allocation; bulk reassign | E5, E8, E10 | run allocation, reassign → F4 | infeasible: "no certified agent in pin cluster" |
| S6 | Escalations and disputes | Broken PTPs, disputes | J1, J4 | Queue with reason, age, owner | E14, E19, E20 | assign next action, resolve → F11 | empty: "no escalations" |
| S7 | Compliance rules | Configure the Guard | J1, J5 | Window per product, [[G7 Rules That Protect Borrowers#Frequency Cap\|caps]] per borrower, notice hours, [[G7 Rules That Protect Borrowers#Data Retention\|retention]], channel kill switches; each rule cites its RBI paragraph | E21 | edit rule (audited) → F15, F8 | validation errors |
| S8 | Scoring and learning loop | Default rule + model governance | J5 | Default rule editor; [[G4 Collecting the Money#Risk Score and Scorecard\|scorecard]] weights; proposals with before/after and reasons; [[G4 Collecting the Money#Uplift and Hold-Out Group\|hold-out]] size | E24, E25 | approve/reject → F14 · edit default rule → F18 | "no pending proposals" |
| S9 | Sentiment map | Mood by state/city/person | J1 | Choropleth (Leaflet + OSM attribution), drill-down, sample reasons, "demo data" label | E26, E13 | drill-down → F19 | empty · loading |
| S10 | Leaderboard (web) | Fair rankings | J1 | Rank, adjusted recovery, [[G7 Rules That Protect Borrowers#Harsh Methods\|harsh]]-action count, link to events | E5, E16, E11 | drill-down → F13 | — |
| S11 | Audit log | Tamper-evident trail | J5 | Event list, filters, verify-chain button | E22 | verify → F16 | verification failed: highlighted row |
| S12 | Import and demo controls | Case intake; seed; scoped simulated time | J1 | File upload, mapping, result counts; "generate synthetic portfolio"; `simulated_now` control with banner | E7, E8, E22 | import → F1 · generate seed / set simulated time → F23 | errors per row |
| S13 | Agent login | Device-bound session | J2 | PIN/biometric after first OTP | E4 | login → F17 | offline: cached session |
| S14 | Worklist | Today's cases | J1, J2 | Ordered by score and distance; sync badge; "visitable from" chips | E8, E9, E10 | open case → F5 | offline banner · empty |
| S15 | Case (mobile) | Act on a case | J1, J2 | Masked borrower, amount due, reasons, timeline, action buttons | E8, E11–E14 | call, check in, note, pay, PTP → F21, F6, F20, F9, F11 | read-only if reassigned |
| S16 | Visit check-in | GPS stamp | J1, J2 | Map pin, accuracy, time, distance flag, [[G7 Rules That Protect Borrowers#Consent and Opt-In\|consent]] for visit [[G7 Rules That Protect Borrowers#Call Recording Rule\|recording]] | E12, E27 | check in → F6, F15 | no GPS fix: last known + flag · blocked: window/notice |
| S17 | Call | Bridged call | J2 | "Recorded call" consent notice; outcome form | E11, E27 | call → F21; log outcome → F5 | offline: queue reminder |
| S18 | Borrower note | Text/voice note | J1, J2 | Record button, language picker, text field | E13 | save → F20 | offline: queued audio · transcript pending |
| S19 | Collect payment | QR / cash | J2 | Razorpay QR, cash amount → provisional receipt | E15, E16, E18 | create link → F9 · record cash → F9 | ≥ ₹2 lakh blocked · offline: QR unavailable |
| S20 | PTP | Promise capture | J1, J2 | Amount, date, borrower's words | E14 | save → F11 | validation: date in the future |
| S21 | Sync status | Outbox visibility | J1, J2 | Pending, sent, failed counts; last sync; retry | E23 | sync now → F7 | conflict notice: "case reassigned" |
| S22 | My progress | Agent leaderboard + targets | J2 | Own rank, adjusted score, history | E5 | — → F13 | — |
| S23 | Nudge templates | Borrower-facing SMS/WA/email + receipt | J3 | Language variants, payment link, [[G7 Rules That Protect Borrowers#Grievance Redressal and GRO\|grievance]]-officer footer | E28 | — → F8, F9 | channel disabled |

## Navigation map
```mermaid
flowchart LR
  S1 --> S2 & S3
  S2 --> S3 --> S4
  S4 --> S6 & S11
  S2 --> S5 & S9 & S10
  S1 --> S7 & S8 & S12
  S13 --> S14 --> S15
  S15 --> S16 & S17 & S18 & S19 & S20
  S14 --> S21 & S22
```

## UX principles
| Principle | Basis |
|---|---|
| Local first: never block the agent on the network; always show sync state | Low-star review themes (RR §4 [22][24]–[27]) |
| No OTP loops: a device-bound session after first login | Login complaints (RR §4) |
| Every block explains itself with the rule and its RBI paragraph | D1 · RR §2 rules table |
| Masked by default; the agent never sees a raw number | R16 · K1 |
| Vernacular: agent UI in Hindi/Marathi/English; borrower messages in their language | Fair Practices Code (RR [17]) · K15 |
| Honesty badges: "synthetic data", "[[G5 Paying Back#Test Mode and Sandbox\|test mode]]", "simulated time" visible wherever they apply | RR §7, K5, K7 |
| Light screens for cheap phones: no heavy maps on mobile except the check-in pin | Performance complaints (RR §4) · assumption |

## Competitor UX lessons
- **Copy:** [[G8 Business and Market Words#Incumbent and Vendor|Mobicule]]'s offline-first and geo-tagging concept [23]; Credgenics' reasons-on-score idea [20].
- **Avoid:** sync failures with no visible state, logout loops, heavy apps that heat the phone [22][24]–[27]; [[G3 When Payments Stop#SMA (Special Mention Account)|SMA]]/[[G3 When Payments Stop#NPA (Non-Performing Asset)|NPA]] lists split across tabs (Canara review); reminders after payment (Capital Float review).

## Demo constraints
- **Must look polished:** S2, S4, S14–S16, S21, the evidence pack.
- **Can stay rough:** S8, S11, S12, S22.
- **Mocked or simulated, and labelled on screen:** borrower data (synthetic); payments (Razorpay test mode); WhatsApp (test number); SMS (team SIM, not [[G7 Rules That Protect Borrowers#DLT (Distributed Ledger Technology)|DLT]]); telephony bridge (mock recording); `simulated_now` for the PTP step.
