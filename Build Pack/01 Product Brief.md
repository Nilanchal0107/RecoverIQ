---
type: build-pack
event: Quasar 5.0 2027
doc: 01 Product Brief
feeds: PRD
status: draft
created: 2026-11-09
tags: [hackathon, build-pack, prd]
---

# 01 Product Brief: RecoverIQ

> 📖 New to a finance term? Linked words open the [[Glossary]].

> Build chosen by the owner (Decision Log, 2026-11-09). Everything here comes from the Brief, the Research Report (RR) and the Decision Log. Gaps are marked `TBD — owner decision needed`.

## Context
- **Event:** Quasar 5.0, fintech track. Round 1 is the PPT (due 30 Dec 2026; presentations 1–10 Jan 2027). Finals are a 36-hour build on 23–24 Jan 2027. Prize: ₹30,000 per problem statement.
- **Restatement:** lenders chase [[G3 When Payments Stop#Due Date and Overdue|overdue]] loans with spreadsheets and blind field work. RecoverIQ makes each overdue account one scored case, routes it to a [[G4 Collecting the Money#Field Agent|field agent]] or a digital [[G4 Collecting the Money#Nudge|nudge]], and tracks it until the [[G5 Paying Back#Payment Gateway|gateway]] confirms payment, with every action [[G7 Rules That Protect Borrowers#Audit Trail and Evidence Pack|auditable]].
- **Bleeding point:** the [[G2 Who Lends and Who Sets the Rules#NBFC (Non-Banking Financial Company)|NBFC]] branch collections manager who can't prioritise, can't see field work, and from [[G7 Rules That Protect Borrowers#RBI Recovery-Agent Directions 2026|1 Jan 2027]] must prove [[G2 Who Lends and Who Sets the Rules#RBI (Reserve Bank of India)|RBI]]-compliant conduct (RR §1). Also the field agent whose app fails in weak signal (RR §4).
- **Root cause:** a coordination and evidence gap. Case, field, digital and payment data live in separate places.
- **Why now:** RBI recovery-conduct directions take effect on 1 Jan 2027 (RBI/2026-27/230, /223).

## Goals
| For | Goal |
|---|---|
| Users | One trustworthy case record; a prioritised queue; field work that survives no signal; provable compliance |
| Judges (equal weights, fallback) | Innovation (D1, D5) · Problem understanding (RBI paragraph mapping) · Technical feasibility (₹0 stack with fallbacks) · Implementation (all 23 musts live) · Potential impact (compliance deadline + [[G8 Business and Market Words#Pilot and Rollout\|pilot]] path) · Presentation (J1 in 5 min, aha within 60 s) |

## Personas
| ID | Who | Situation | Current workaround | Needs |
|---|---|---|---|---|
| P1 | Field [[G4 Collecting the Money#Collection Agency and DRA\|recovery agent]] (agency, [[G7 Rules That Protect Borrowers#IIBF Certificate\|IIBF-certified]]) | Visits 10–20 borrowers a day (assumption) on a low-cost Android phone; weak signal indoors | Lender app with sync failures and logout loops (RR §4 reviews), or WhatsApp | A worklist that works offline; one-tap logging; safe calling; quick payment capture |
| P2 | Level-2 Manager (branch/team; supervises agents) (A2) | [[G4 Collecting the Money#Allocation\|Allocates]] and reassigns cases; chases broken [[G4 Collecting the Money#PTP (Promise to Pay)\|PTPs]] | Excel + phone calls | A ranked queue, live field activity, an [[G4 Collecting the Money#Escalation\|escalation]] inbox |
| P3 | Level-1 Manager (regional; escalation target) (A2) | Owns rules, defaults and model approvals for a region | Emailed reports | Rule configuration, learning-loop approvals, audit/evidence packs |
| P4 | Executive | [[G1 Money and Loans#Portfolio\|Portfolio]] view across regions | Monthly MIS decks | [[G6 Measuring Collections#Collection Efficiency\|Collection rate]], [[G3 When Payments Stop#Ageing\|ageing]], [[G6 Measuring Collections#Cost-to-Collect\|cost per recovery]], sentiment by state |
| P5 | Borrower | Missed [[G1 Money and Loans#EMI (Equated Monthly Instalment)\|EMIs]]; receives nudges; may pay, promise or [[G4 Collecting the Money#Dispute\|dispute]] | Calls at odd hours, repeated reminders even after paying (RR §4) | Respectful, in-hours, in-language contact; easy payment; instant [[G5 Paying Back#Receipt\|receipt]] |

## Requirements (locked, verbatim from the Brief)
| ID | Requirement | Type | Source quote |
|---|---|---|---|
| R1 | Case intake | must | "load overdue accounts, including how long each has been overdue … create exactly one case per account without duplicates" (Core) |
| R2 | [[G4 Collecting the Money#Risk Score and Scorecard\|Risk scoring]] and ranked queue | must | "calculate a dynamic score for every case, with reasons, using rulebased logic or AI, and rank the work queue by priority" (Core) |
| R3 | [[G4 Collecting the Money#Channel Decision\|Channel decision]] | must | "route high-risk cases to a field agent and low-risk cases to the digital [[G4 Collecting the Money#Self-Cure\|self-cure]] track" (Core) |
| R4 | Allocation | must | "assign cases to agents based on agent proximity, performance, and risk, with support for reassignment and workload balancing" (Core) + "allocated to agents by pin code and [[G3 When Payments Stop#DPD (Days Past Due)\|DPD]] (days past due) [[G3 When Payments Stop#Bucket\|bucket]]" (Essentials) |
| R5 | Agent mobile app | must | "prioritised worklist, full case history, and call and visit logs" (Core) |
| R6 | Visit and location tracking | must | "Each visit is stamped with time and GPS location at check-in" (Essentials) |
| R7 | Offline capability | must | "safe offline synchronisation for weak connectivity" (Core); "data is cached and syncs safely when the signal returns" (Essentials) |
| R8 | Digital nudges | must | "SMS, WhatsApp, and email nudges with secure [[G5 Paying Back#Payment Link\|payment links]] while enforcing [[G7 Rules That Protect Borrowers#Frequency Cap\|frequency caps]] and [[G7 Rules That Protect Borrowers#Contact Window\|quiet hours]]" (Core) |
| R9 | Payment collection and receipt | must | "on-the-spot payment capture or payment links" (Core); "instant digital receipt to the borrower" (Essentials) |
| R10 | Gateway-confirmed payment, no [[G5 Paying Back#Double Posting and Idempotency\|double posting]] | must | "mark a case as paid only after [[G5 Paying Back#Payment Confirmation\|confirmation from the payment gateway]], preventing duplicate posting" (Core) |
| R11 | Promise-to-pay and escalation | must | "track every promise to pay, automatically flag broken promises with the next action or manager escalation, and route disputes to the appropriate owner" (Core) |
| R12 | Manager and executive dashboards | must | "role-restricted dashboards showing collection rate, ageing, cost per recovery, [[G6 Measuring Collections#Agent Performance and Fair Leaderboards\|agent performance]], and live field activity" (Core) |
| R13 | Agent leaderboard and progress view | must | "leaderboard and progress view for agents, with no fabricated rankings" (Core) |
| R14 | Learning loop | must | "feed outcomes back into risk scores and [[G4 Collecting the Money#Next-Best Action\|next-best actions]] while remaining explainable and subject to manager review" (Core) |
| R15 | Audit and compliance | must | "log every action and enforce contact-time and [[G7 Rules That Protect Borrowers#Fair Practices Code\|fairpractice]] rules" (Core) |
| R16 | Security and privacy | must | "least-privilege role-based access, encryption, [[G7 Rules That Protect Borrowers#Data Masking\|masked]] customer data, and a data-retention policy" (Core) |
| R17 | Four-role permissions | must | "Agent vs Level-2 Manager vs Level-1 Manager vs Executive" (Essentials) |
| R18 | [[G3 When Payments Stop#Default and Default Classification\|Default classification]] | must | "A borrower with more amount of missed EMIs is flagged as a default, and the rule is configurable" (Essentials) |
| R19 | City and state sentiment view | must | "Sentiment is aggregated by city and by state as well the individual person" (Essentials) |
| R20 | Multilingual borrower note capture | must | "by typing or by voice. Speech-to-text works in multiple local languages … saved to the case with a time stamp" (Essentials) |
| R21 | One shared case record with consistent status | must | "single shared case record that both agents and managers can retrieve from separate sessions, with consistent status" (Streamlined Recovery) |
| R22 | Mobile-first, auditable, scalable | must | "mobile-first, auditable, compliance-aware, and scalable from a branch pilot to a multi-region, multi-portfolio rollout" (Business Req.) |
| R23 | Working prototype and pilot-to-scale path | must | "A working, demonstrable prototype … Teams should show a credible path from a small pilot to large-scale rollout" (Expected Outcome) |
| R24 | AI-driven approach | bonus | "An AI-driven approach is encouraged, but rule-based logic is equally acceptable" (Business Req.) |

## Features
| F-id | Feature | Description | Traces to | Priority | Persona | Acceptance criteria |
|---|---|---|---|---|---|---|
| F1 | Case intake | CSV/JSON import; upsert on (lender, loan account no.); DPD from the oldest unpaid due date | R1, R22 | Must | P2 | Re-importing the same file creates 0 new cases · DPD correct against fixtures · rejected rows reported |
| F2 | Risk scoring with reasons | v1 scorecard → v2 LightGBM + SHAP; top-3 plain-language reasons; location features excluded; ranked queue | R2, R24 | Must | P2, P1 | Every case has a score + ≥ 1 reason · the queue is sorted by score · the score updates on case events |
| F3 | Channel decision | Threshold per portfolio → Field or Digital; manager override logged | R3 | Must | P2 | Above threshold → Field; below → Digital · an override creates an audit event |
| F4 | Allocation and reassignment | Filters (pin-code cluster, DPD bucket, IIBF incl. 1-year grace, capacity) → greedy → OR-Tools min-cost; bulk reassignment | R4 | Must | P2 | No case goes to an uncertified or over-capacity agent · reassignment moves open work and notifies both agents · per-agent load stays within capacity |
| F5 | Agent worklist and case timeline | Mobile worklist ordered by score and distance; full event timeline per case | R5, R21 | Must | P1 | Same status in the app and on the web within one sync · timeline shows calls, visits, nudges, payments, PTPs |
| F6 | GPS visit check-in | Fix + accuracy + GPS time at check-in; distance from the pin-code centroid flagged | R6 | Must | P1, P2 | Check-in stores lat/long/accuracy/time · above the threshold → flagged on the manager view |
| F7 | Offline outbox sync (D5) | SQLite cache, outbox with UUID + idempotency key, push/pull with cursor, visible sync state, reassignment rule | R7, R21 | Must | P1 | Airplane-mode actions sync with no duplicates after reconnect · retrying a push doesn't duplicate · a reassigned case becomes read-only |
| F8 | Nudge orchestrator | SMS / WhatsApp / email with payment link; templates; caps per borrower; quiet hours via F15; per-channel kill switch | R8 | Must | P5 | A cap or window breach is blocked with a reason · each channel can be toggled · [[G7 Rules That Protect Borrowers#Grievance Redressal and GRO\|grievance]] footer present |
| F9 | Payment collection and receipts | Razorpay link/[[G5 Paying Back#QR Code Payment\|QR]]; cash provisional path; ≥ ₹2 lakh cash blocked; receipts | R9 | Must | P1, P5 | Receipt within seconds of confirmation · cash never makes a case PAID by itself · nudges pause on provisional cash |
| F10 | Gateway confirmation and [[G5 Paying Back#Ledger\|ledger]] | HMAC-verified webhook, event dedupe, one-transaction ledger post, nudge auto-stop, [[G5 Paying Back#Reconciliation\|reconciliation]] poller | R10 | Must | P2, P5 | A duplicate webhook posts once · an invalid signature is rejected · PAID only via webhook or poller |
| F11 | PTP, escalation and disputes | PTP state machine; scheduler flags broken PTPs → next action / L2 escalation; dispute queue | R11 | Must | P1, P2 | A missed PTP becomes Broken and is escalated · a dispute is routed to its owner and pauses nudges |
| F12 | Role dashboards | Collection rate, ageing, cost per recovery, agent performance, live field map | R12, R17 | Must | P2, P3, P4 | Each role sees only its scope · metrics match fixtures |
| F13 | Fair leaderboard and progress (D4) | Difficulty-adjusted recovery; [[G7 Rules That Protect Borrowers#Harsh Methods\|harsh]]-action and complaint penalties; drill-down to events | R13 | Must | P1, P2 | Every rank links to the confirmed events behind it · no manual rank edits possible |
| F14 | Learning loop | Nightly predicted-vs-actual; proposals for weights/model; manager approval; 5% [[G4 Collecting the Money#Uplift and Hold-Out Group\|hold-out]] | R14, R24 | Must | P3 | No model or weight change goes live without approval · the hold-out is excluded from treatment · the proposal shows its reasons |
| F15 | Compliance Guard + evidence pack (D1) | Rule engine on server and device: 08:00–19:00 window, 24 h first-visit notice with "visitable from", IIBF gate, caps, grievance footer, [[G7 Rules That Protect Borrowers#Call Recording Rule\|recording]] [[G7 Rules That Protect Borrowers#Data Retention\|retention]]; re-check on sync; evidence pack PDF/JSON | R15, R8, R4, R22 | Must | P3, P2 | An out-of-window action is blocked online and flagged on sync if done offline · the evidence pack lists every contact with its check result |
| F16 | Hash-chained audit log | Append-only events with a previous-hash; tombstones on purge; verify endpoint | R15, R22 | Must | P3 | Tampering with a row breaks verification · a purge keeps the chain valid |
| F17 | RBAC, masking, encryption, retention | 4 roles (A2 order); AES-GCM PII with an HMAC blind index; masked by default; logged unmask; retention jobs | R16, R17 | Must | all | An agent never receives a raw phone number · unmasking creates an audit event · retention jobs run |
| F18 | Default classification rule | Configurable rule (e.g. ≥ 3 missed EMIs or DPD > 90), versioned | R18 | Must | P3 | Changing the rule reclassifies cases and logs the version |
| F19 | Sentiment pipeline + map | Batch LLM labels on notes, call outcomes and replies → person / city / state aggregates; choropleth with reasons | R19 | Must | P4, P3 | Each label has a reason · aggregates recompute on schedule · the map is labelled "demo data" |
| F20 | Borrower note capture + STT | Typed or voice (offline-queued) → IndicConformer → transcript + language + timestamp | R20 | Must | P1 | A Hindi or Marathi note produces a transcript on the case · WER reported on ~50 real samples |
| F21 | Telephony bridge | `TelephonyProvider`: in-app call without revealing the number; [[G7 Rules That Protect Borrowers#Consent and Opt-In\|consented]] recording; 6-month retention; mock in the demo | R15, R16 | Must | P1, P3 | Agent never sees the number · recording exists for each bridged call in the demo · **TBD — owner decision needed (S2)** |
| F22 | Multi-tenant hierarchy + deployment | Lender → portfolio → region → branch; Docker Compose on Oracle ([[G7 Rules That Protect Borrowers#Data Localisation\|India region]]) | R22, R23 | Must | P4 | A second portfolio is added by configuration only |
| F23 | Seed data + demo controls | Faker `en_IN` generator seeded from cited state figures; scoped, logged `simulated_now` | R23 | Must | team | Data labelled synthetic · simulated time is visible and logged next to real time |

## Out of scope (Won't, this hackathon)
[[G7 Rules That Protect Borrowers#DLT (Distributed Ledger Technology)|DLT]]-registered production SMS · production [[G7 Rules That Protect Borrowers#WhatsApp Business Policy|WhatsApp]] Business account · a real [[G7 Rules That Protect Borrowers#1600 and 140 Number Series|1600]]-series telephony provider (mock bridge only) · integration with a lender's loan system · full uplift modelling (stretch goal) · LLM voice negotiator (cut: RR §6b D7) · [[G3 When Payments Stop#Pre-Delinquency|pre-delinquency]] early warning (cut: D10).

## Success metrics
| Demo-time (judges see) | Real-world (pilot, RR §9) |
|---|---|
| J1 runs end to end in ≤ 5 min with aha #1 within 60 s · 0 duplicate cases on re-import · 0 duplicate postings on a replayed webhook · offline actions sync with no loss · the 19:05-style block shown with its RBI paragraph · STT WER on real samples reported | [[G6 Measuring Collections#PTP Kept Rate\|PTP kept rate]] and [[G6 Measuring Collections#Cure Rate\|cure rate]] vs the 5% hold-out · cost per recovery · % contacts inside the window (target 100%) · complaints per 1,000 contacts |

## Sponsor alignment
None. No sponsors are published (RR §3). If a payments sponsor is announced, F9/F10 already use a gateway meaningfully. `TBD — owner decision needed` if one appears.

## Assumptions and open questions
| ID | Assumption / question |
|---|---|
| A1 | Allocation: pin code + DPD filters, then proximity/performance/risk (Brief AS1) |
| A2 | Seniority: Agent < L2 < L1 < Executive; hierarchy configurable (AS2) |
| A3 | Sentiment comes from notes, call outcomes, nudge replies and PTP outcomes (AS3) |
| A4 | Live channels on free tiers + mocks, disclosed (AS4) |
| A5 | Broken/overdue PTP → escalation; dispute → dispute owner (AS5) |
| A6 | Synthetic, labelled data only (AS6) |
| A7 | Price ₹500–1,000 [[G8 Business and Market Words#SaaS and Per-Seat Pricing\|per agent per month]] (RR §9) |
| A8 | Unit costs for "cost per recovery" are configurable per action type |
| A9 | P1 handles about 10–20 visits a day (unverified, used only for UI density) |
| TBD | S1 finals plan · S2 telephony bridge · S3 schedule re-baseline · S4 claim policy: **owner decisions needed** (RR §11) |
