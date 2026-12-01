---
type: register
updated: 2026-12-01
tags: [register, differentiator]
---

# Differentiator Register

> **Updated 2026-12-01 (AI synthesis, pending teammate review).** Ideas beyond the problem statement (`D1`–`D10`), originally copied on 2026-11-13 from [[Research Report#6b. Differentiator candidates (impact × effort)|Research Report §6b]]. The selection of **D1 + D5** and adoption of **D2, D4, D8, D9** as implementation choices are recorded in [[Decision Log]]. This update ties each entry to [[Customers Index|persona research]], [[Competitor Matrix|competitor gaps]], [[Compliance Rules Register]], and [[04 Stress Test|stress-test fixes]].

## Summary and disposition

Weighted scores come from [[Research Report#6c. Weighted scoring (top 6)|Research Report §6c]] (six equal-weight criteria from [[Brief#Judging criteria|Brief › Judging criteria]]).

| ID                                          | Differentiator                   | Impact / effort | Weighted (/5) | Disposition ([[Decision Log]])                | Requirements & draft features                                                                                            | Competitor & prior-art gap                                                                                                                                                                                                                                        |
| ------------------------------------------- | -------------------------------- | --------------- | ------------- | --------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| [[#D1 Compliance Guard\|D1]]                | Compliance Guard + evidence pack | High / Med      | **4.67**      | **Chosen (headline)**                         | [[R04 Allocation\|R4]], [[R08 Digital Nudges\|R8]], [[R15 Audit and Compliance\|R15]] · F4, F8, F15, F16, F21            | Manual spreadsheets have zero proof; commercial suites often frame compliance as reporting/monitoring rather than pre-action + sync enforcement ahead of [[G7 Rules That Protect Borrowers#RBI Recovery-Agent Directions 2026\|1 Jan 2027]] [[Competitor Matrix]] |
| [[#D5 Field-Proof App\|D5]]                 | Field-proof app                  | High / Med      | **4.17**      | **Chosen (headline)**                         | [[R05 Agent Mobile App\|R5]], [[R07 Offline Capability\|R7]], [[R21 Shared Case Record\|R21]] · F5, F7                   | Play Store reviews show OTP logout loops, daily sync errors, heating, and battery/memory bloat on `CG Collect`, `mCollect`, `Vymo`, and bank apps [[Field App Review Themes]]                                                                                     |
| [[#D6 Borrower Self-Cure Page\|D6]]         | Borrower self-cure page          | High / Med      | 4.00          | Scored, not chosen (runner-up)                | — (candidate for [[R03 Channel Decision\|R3]] / `S1` plan (a))                                                           | Links inside nudges (`F8`/`F9`) stay active; a dedicated vernacular borrower portal is deferred unless `S1` selects plan (a) [[04 Stress Test]]                                                                                                                   |
| [[#D2 Payment Truth\|D2]]                   | Payment truth                    | High / Low      | 4.00          | **Adopted inside R10**                        | [[R09 Payment Collection and Receipt\|R9]], [[R10 Payment Confirmation\|R10]], [[R21 Shared Case Record\|R21]] · F9, F10 | `Collections PWR` ₹39k cash dispute, `IDFC SmartCollect` stale balances, `CF Collections` post-auto-debit calls, and `unknown` webhook truth in enterprise SaaS [[Competitor Matrix]]                                                                             |
| [[#D4 Fair Leaderboard\|D4]]                | Fair leaderboard                 | Med / Low       | 3.83          | **Adopted inside R13**                        | [[R13 Agent Leaderboard\|R13]] · F13                                                                                     | Bank apps & OSS lack leaderboards; `Mobicule Neeti` tracks KPIs/streaks without documented difficulty or harsh-action adjustments [[Mobicule mCollect]]                                                                                                           |
| [[#D3 Uplift Targeting\|D3]]                | Uplift targeting + hold-out      | Med–High / High | 3.33          | Scored, not chosen *(5% hold-out inside R14)* | — *(hold-out mechanism in [[R14 Learning Loop\|R14]] · F14)*                                                             | Vendor ROI lifts (`Spocto`, `DPDzero`, `Gnani`) lack control groups [[02 Landscape and Prior Art]]; full uplift cut because simulated outcomes make lift circular [[04 Stress Test]]                                                                              |
| [[#D8 Plain-Language Reason Codes\|D8]]     | Plain-language reason codes      | Med / Low       | —             | **Adopted inside R2**                         | [[R02 Risk Scoring and Ranked Queue\|R2]] · F2                                                                           | Among OSS only `Lejit` explains scores [[Past Hackathon and Open-Source Projects]]; commercial AI scores lack published plain-language reason codes [[Competitor Matrix]]                                                                                         |
| [[#D9 Visit Authenticity Check\|D9]]        | Visit authenticity check         | Med / Low       | —             | **Adopted inside R6**                         | [[R06 Visit and Location Tracking\|R6]] · F6                                                                             | Answers [[P2 Level-2 Manager\|P2]] blind field ops without `Vymo`-style continuous `"Always Allow"` GPS battery/privacy complaints [[Vymo CollectIQ]]                                                                                                             |
| [[#D7 LLM Voice Negotiator\|D7]]            | LLM voice negotiator bot         | Med / High      | —             | Cut                                           | none                                                                                                                     | Obvious hackathon add-on (`Vaani`); raises `CR-02` call-recording and `CR-06` harsh-conduct concerns [[Research Report#6b. Differentiator candidates (impact × effort)\|Research Report §6b]]                                                                     |
| [[#D10 Pre-Delinquency Early Warning\|D10]] | Pre-delinquency early warning    | Low / Med       | —             | Cut                                           | none                                                                                                                     | Outside the problem statement's overdue-accounts scope (covered by incumbents like `FinnOne Neo` / `CreditNirvana`) [[Enterprise Collections Suites]]                                                                                                             |

---

## D1 Compliance Guard

- **Idea:** **Compliance Guard**: a rules engine for the [[G7 Rules That Protect Borrowers#RBI Recovery-Agent Directions 2026|RBI 2026 directions]] ([[Compliance Rules Register#CR-01 Contact window|CR-01]] 08:00–19:00 window, [[Compliance Rules Register#CR-03 Pre-visit notice|CR-03]] 24 h notice before the first visit with `"visitable from"`, [[Compliance Rules Register#CR-02 Call recording and retention|CR-02]] recording consent and 6-month retention, [[Compliance Rules Register#CR-04 Certified agents only|CR-04]] IIBF-only allocation with 1-year grace, [[Compliance Rules Register#CR-05 Prompt receipt|CR-05]] prompt receipt, [[Compliance Rules Register#CR-06 No harsh methods|CR-06]] per-borrower frequency caps, [[Compliance Rules Register#CR-07 Grievance mechanism|CR-07]] grievance footer) + a one-click **evidence pack per case** (PDF/JSON with hash-chain verification) for audit.
- **Evidence it answers:** New rules in force **1 Jan 2027** [[Research Report#^src-1|1]][[Research Report#^src-2|2]]; the RBI has penalised lenders for recovery conduct (barred Mahindra Finance from third-party agents [[Research Report#^src-16|16]], fined Bajaj Finance ₹2.5 cr [[Research Report#^src-81|81]], plus RBL Bank ₹2.27 cr, HDFC Bank ₹1 cr, and Navi Finserv [[01 Domain and Regulation#2.10 Enforcement precedents (RBI)|01 Domain and Regulation §2.10]]); lenders also face RBI Outsourcing (`RBI/DOR/2025-26/363`, `293`, `171`) [[Sources#^src-168|168]], DPDP Rules 2025 (`CR-10` [[Research Report#^src-9|9]]), and state coercive-recovery laws (`Karnataka Act 15 of 2025`, `Tamil Nadu 2025` [[Research Report#^src-14|14]][[Research Report#^src-15|15]]).
- **Competitor & prior-art gap:** [[Manual Spreadsheets and WhatsApp]] cannot prove calling hours, notices, or recordings (`no` on `R15`); [[Past Hackathon and Open-Source Projects]] enforce none of these rules; commercial vendors largely market post-hoc monitoring (`Vigil`, `CG Collect` logs) or run as an outsourced service (`DPDzero`), while automated 24 h pre-visit blocks (`CR-03`) and tamper-evident evidence packs remain `unknown` across [[Competitor Matrix]].
- **Impact / effort:** High / Med (`4.67/5`, highest-scoring candidate [[Research Report#6c. Weighted scoring (top 6)|Research Report §6c]]).
- **Status:** chosen (headline differentiator, [[Decision Log]]).
- **Requirements & draft features:** [[R04 Allocation|R4]] · [[R08 Digital Nudges|R8]] · [[R15 Audit and Compliance|R15]] · [[R22 Mobile-First Auditable Scalable|R22]] · [[Feature Catalogue|F4, F8, F15, F16, F21]] · [[P1 Field Recovery Agent|P1]], [[P2 Level-2 Manager|P2]], [[P3 Level-1 Manager|P3]], [[P5 Borrower|P5]], [[P6 Lender as Buyer|P6]].
- **Stress-test refinements ([[04 Stress Test]]):** Pitch and enforce as **"enforced online, verified on sync"** (`K2`: rule table replicates to the phone, stamps GPS fix time, and re-checks on `/sync/push` raising `FLAGGED_VIOLATION`); route calls via `TelephonyProvider` (`F21` mock bridge in demo, `1600`-series in production; pending owner decision `S2` in [[Open Questions]]); count caps per borrower across loans (`K14`); use tombstones on retention purges (`K17`); honour the 1-year IIBF grace period and show `"visitable from"` (`K18`); demo the 19:05 block by live rule editing rather than clock spoofing (`K7`).

## D2 Payment Truth

- **Idea:** **Payment truth**: gateway-only `"PAID"` state (`reference_id` + HMAC-verified webhook + `processed_events` deduplication + reconciliation poller), instant receipt (`CR-05`), nudges auto-stopped after payment, cash provisional-receipt path (`< ₹2,00,000`) requiring branch deposit confirmation before `PAID`, and [[G5 Paying Back#Reconciliation|reconciliation]] view.
- **Evidence it answers:** Play Store complaints on stale payment status (`Collections PWR` [[Sources#^src-127|127]], `IDFC SmartCollect` balance not auto-zeroing [[Research Report#^src-26|26]]), disputed cash attribution (`₹39,000` review in `Collections PWR` [[Sources#^src-127|127]]), and borrower harassment after successful auto-debit (`CF Collections` [[Sources#^src-128|128]]); manual EOD spreadsheet lag [[Sources#^src-141|141]]; statutory direct-to-RE settlement (`CR-08` [[Research Report#^src-8|8]]).
- **Competitor & prior-art gap:** `R10` (`Payment Confirmation`) is `no` for `Manual` and `Bank In-House Apps`, `partly` for `Channel Vendors`, and `unknown` (strict webhook-only idempotency undocumented) across `Credgenics`, `Mobicule`, `DPDzero`, `Vymo`, `Spocto X`, and `Enterprise Collections Suites` [[Competitor Matrix]]. Student/OSS builds omit webhook reconciliation [[Past Hackathon and Open-Source Projects]].
- **Impact / effort:** High / Low (`4.00/5` [[Research Report#6c. Weighted scoring (top 6)|Research Report §6c]]).
- **Status:** adopted as how we build R10 ([[Decision Log]]).
- **Requirements & draft features:** [[R09 Payment Collection and Receipt|R9]] · [[R10 Payment Confirmation|R10]] · [[R21 Shared Case Record|R21]] · [[Feature Catalogue|F9, F10]] · [[P1 Field Recovery Agent|P1]], [[P2 Level-2 Manager|P2]], [[P5 Borrower|P5]], [[P6 Lender as Buyer|P6]].
- **Stress-test refinements ([[04 Stress Test]]):** Cash provisional path pauses nudges immediately and transitions to `PAID` only after bank/branch deposit confirmation (`K8`, `O32` in [[04 API & Data Brief#Operations|04 API & Data Brief]]); reconciliation poller recovers missed webhooks after Razorpay's 24 h retry disablement (`K13` [[Research Report#^src-83|83]]).

## D3 Uplift Targeting

- **Idea:** **Uplift targeting + permanent hold-out** as the learning loop (contacting borrowers whose repayment probability rises due to outreach, rather than raw default risk).
- **Evidence it answers:** Tala practitioner write-up (top 10% by uplift captured >50% incremental revenue; only top 50% profitable to call; 5% permanent hold-out) [[Research Report#^src-43|43]]; uplift literature ([[02 Landscape and Prior Art#4. Research papers|02 Landscape and Prior Art §4]]).
- **Competitor & prior-art gap:** Commercial vendors quote headline recovery lifts (`Spocto` 60%, `DPDzero` 22%, `Gnani` 63%) with no randomized hold-out control groups [[02 Landscape and Prior Art#6. Could not verify / open items|02 Landscape and Prior Art §6]]; OSS projects predict default risk rather than intervention uplift [[Past Hackathon and Open-Source Projects]].
- **Impact / effort:** Med–High / High (`3.33/5`; no real treatment data in hackathon, must be simulated [[Research Report#6c. Weighted scoring (top 6)|Research Report §6c]]).
- **Status:** scored, not chosen in full; **its cheap half (the 5% permanent random hold-out) is built into [[R14 Learning Loop|R14]]** (`F14`) while full uplift modelling stays out of scope / stretch ([[01 Product Brief#Out of scope (Won't, this hackathon)|Out of scope]]).
- **Requirements & draft features:** none as a standalone differentiator (5% hold-out design shapes `F14` inside [[R14 Learning Loop|R14]] · [[P3 Level-1 Manager|P3]], [[P4 Executive|P4]], [[P6 Lender as Buyer|P6]]).
- **Stress-test constraint ([[04 Stress Test]]):** Under `K5` / `S4`, the prototype demonstrates the hold-out **mechanism** only and claims no uplift percentage from synthetic outcomes [[Research Report#10. Judge prep|Research Report §10]].

## D4 Fair Leaderboard

- **Idea:** **Fair leaderboard**: difficulty-adjusted recovery computed solely from confirmed ledger events, with penalties for harsh actions and borrower complaints (`CR-06`) and click-through links to underlying events (`"no fabricated rankings"`).
- **Evidence it answers:** [[Research Report#7a. Requirements coverage (Prescribed mode)|R13]] `"no fabricated rankings"`; Yang et al. (2023) deep-RL study showing 49–60% fewer harsh actions can still optimise recovery [[Research Report#^src-41|41]]; RBI para 100Z [[Research Report#^src-1|1]] and 2022 service-satisfaction framing (`Sources#^src-141|141`); [[P1 Field Recovery Agent|P1]] & [[P2 Level-2 Manager|P2]] pain over raw-rupee cherry-picking.
- **Competitor & prior-art gap:** `Manual`, `Bank In-House Apps`, `Channel Vendors`, and OSS projects have no leaderboard (`no`), while `Mobicule mCollect` (`Neeti` badges/streaks/KPIs) and `Credgenics` (`partly`) do not document difficulty adjustment or harsh-action penalties (`unknown`) [[Competitor Matrix]].
- **Impact / effort:** Med / Low (`3.83/5` [[Research Report#6c. Weighted scoring (top 6)|Research Report §6c]]).
- **Status:** adopted as how we build R13 ([[Decision Log]]).
- **Requirements & draft features:** [[R13 Agent Leaderboard|R13]] · [[Feature Catalogue|F13]] · [[P1 Field Recovery Agent|P1]], [[P2 Level-2 Manager|P2]], [[P4 Executive|P4]].

## D5 Field-Proof App

- **Idea:** **Field-proof app**: local-first SQLite cache + visible outbox (`pending` / `sent` / `failed`) with client UUIDs and idempotency keys, airplane-mode operation, device-bound session unlocked via PIN/biometric (no offline OTP loops), check-in-time battery-aware GPS (never blocking indoors), unified SMA+NPA worklist, and lightweight UI tuned for a ~₹8k Android phone (unverified design target [[02 UX Brief#Personas recap (UX traits)|02 UX Brief]]).
- **Evidence it answers:** Play Store low-star themes across Indian field apps [[Research Report#^src-22|22]][[Research Report#^src-24|24]]–[[Research Report#^src-27|27]][[Sources#^src-118|118]][[Sources#^src-127|127]] (summarised in [[Field App Review Themes]]); sub-₹10,000 smartphone price inflation (`+32%`, `-65%` shipments H1 2026 [[Sources#^src-164|164]]) keeping older budget handsets in field service longer; ~98% Indic content usage [[Sources#^src-170|170]].
- **Competitor & prior-art gap:** Every commercial field app reviewed (`Credgenics`, `Mobicule`, `Vymo`, `Bank In-House Apps`) scores `partly` or `no` on `R7` and `R21` due to daily sync errors, OTP logout loops, slowness/heating/battery drain, and stale status; `DPDzero` and `Spocto Field Plus` lack public Play apps; OSS projects skip offline field tooling entirely [[Competitor Matrix]][[Past Hackathon and Open-Source Projects]].
- **Impact / effort:** High / Med (`4.17/5` [[Research Report#6c. Weighted scoring (top 6)|Research Report §6c]]).
- **Status:** chosen (headline differentiator, [[Decision Log]]).
- **Requirements & draft features:** [[R05 Agent Mobile App|R5]] · [[R07 Offline Capability|R7]] · [[R21 Shared Case Record|R21]] · [[R22 Mobile-First Auditable Scalable|R22]] · [[Feature Catalogue|F5, F7]] · [[P1 Field Recovery Agent|P1]].
- **Stress-test refinements ([[04 Stress Test]]):** Sync runs immediately in foreground on reconnect (`Expo` background tasks have a `≥ 15 min` Android floor [[Research Report#^src-82|82]]); cases reassigned offline mark the stale copy read-only (`REJECTED_REASSIGNED`) while preserving and routing captured notes (`K12`); audio blobs upload separately with content-hash idempotency (`K12`); heavy AI inference runs off the handset (`K11`); Hindi/Marathi UI via i18n (`K15`) + 3–5 outside testers before freeze (`K15`, [[04 Stress Test]] #20).

## D6 Borrower Self-Cure Page

- **Idea:** **Borrower self-cure page in the borrower's language**: view dues, pay, set a PTP, raise a dispute, and see the grievance officer details.
- **Evidence it answers:** [[G7 Rules That Protect Borrowers#Fair Practices Code|Fair Practices Code]] vernacular rule (`¶10` [[Research Report#^src-17|17]]); the digital self-cure track in [[R03 Channel Decision|R3]]; [[P5 Borrower|P5]] need for transparent dues/dispute handling without voice harassment.
- **Competitor & prior-art gap:** Communication-layer players (`Gupshup` 1-Click Bill Pay [[Sources#^src-133|133]]) embed UPI links in chat, while `D6` would extend links into a multi-action borrower portal.
- **Impact / effort:** High / Med (`4.00/5` runner-up [[Research Report#6c. Weighted scoring (top 6)|Research Report §6c]]).
- **Status:** scored, not chosen ([[Decision Log]]). Borrowers currently self-cure via vernacular nudges (`F8`), Razorpay-hosted links (`F9`), and instant receipts (`F10`); `D6` is flagged as a top 36-hour finals depth candidate if `S1` selects plan (a) [[04 Stress Test]][[P5 Borrower]].
- **Requirements it shapes:** none currently (would extend [[R03 Channel Decision|R3]], [[R08 Digital Nudges|R8]], [[R11 Promise-to-Pay and Escalation|R11]] for [[P5 Borrower|P5]] if promoted under `S1`).

## D7 LLM Voice Negotiator

- **Idea:** **LLM voice negotiator bot**.
- **Evidence it answers:** `Vaani`-type open-source projects [[Research Report#^src-38|38]] and commercial voicebot players (`Credgenics Swara` [[Sources#^src-105|105]], `Gnani.ai` [[Research Report#^src-32|32]], `Spocto YuVoice` [[Sources#^src-111|111]]).
- **Impact / effort:** Med / High.
- **Status:** cut ([[Research Report#6b. Differentiator candidates (impact × effort)|Research Report §6b]], [[01 Product Brief#Out of scope (Won't, this hackathon)|Out of scope]]): common hackathon add-on that raises call-recording (`CR-02`), harsh-conduct (`CR-06`), and `1600`-series telephony compliance concerns while falling outside the prompt's requirements.
- **Requirements it shapes:** none.

## D8 Plain-Language Reason Codes

- **Idea:** **Plain-language reason codes** on every score, in the agent's language (top-3 human-readable reasons from scorecard rules v1 or SHAP v2, with location/pin-code features excluded from scoring).
- **Evidence it answers:** Only `Lejit` does this among open-source projects [[Research Report#^src-37|37]]; [[Research Report#7a. Requirements coverage (Prescribed mode)|R2]] `"with reasons"`; [[P2 Level-2 Manager|P2]] and [[P3 Level-1 Manager|P3]] need auditable, defensible scoring.
- **Competitor & prior-art gap:** All commercial AI platforms in [[Competitor Matrix]] (`Credgenics`, `Mobicule`, `DPDzero`, `Vymo`, `Spocto X`, `Enterprise Collections Suites`) advertise ML/AI prioritization, yet plain-language reason codes visible to agents and auditors are `unknown` across every commercial note.
- **Impact / effort:** Med / Low (unscored; adopted as implementation choice [[Research Report#6b. Differentiator candidates (impact × effort)|Research Report §6b]]).
- **Status:** adopted as how we build R2 ([[Decision Log]]).
- **Requirements & draft features:** [[R02 Risk Scoring and Ranked Queue|R2]] · [[R24 AI-Driven Approach|R24]] · [[Feature Catalogue|F2]] · [[P1 Field Recovery Agent|P1]], [[P2 Level-2 Manager|P2]], [[P3 Level-1 Manager|P3]].
- **Stress-test refinements ([[04 Stress Test]]):** Pin-code/city features excluded from the ML score to prevent caste/community proxy bias (`K20`); v2 trained on `Home Credit` instalment lateness rather than `L&T` origination defaults (`K9`).

## D9 Visit Authenticity Check

- **Idea:** **Visit authenticity check**: capture GPS lat/long, accuracy, and fix time **at check-in** (never continuous background tracking), compute distance from the borrower's pin-code centroid, and flag far check-ins for manager review (`S6`); indoor no-fix uses last-known location with an explicit accuracy flag rather than blocking or faking.
- **Evidence it answers:** [[Research Report#7a. Requirements coverage (Prescribed mode)|R6]] `"so managers can verify field activity"`; note that final 6 Aug 2026 RBI directions do **not** legally mandate geo-tagging [[Research Report#^src-1|1]], making this a voluntary proof-of-conduct feature rather than a statutory rule [[Research Report#The rules that bind RecoverIQ|Research Report §2]].
- **Competitor & prior-art gap:** Answers [[P2 Level-2 Manager|P2]] field-visibility pain while avoiding `Vymo` `"Always Allow"` background GPS battery/privacy complaints [[Sources#^src-118|118]] and `mCollect` indoor GPS freezes [[Mobicule mCollect]].
- **Impact / effort:** Med / Low (unscored; adopted as implementation choice [[Research Report#6b. Differentiator candidates (impact × effort)|Research Report §6b]]).
- **Status:** adopted as how we build R6 ([[Decision Log]]).
- **Requirements & draft features:** [[R06 Visit and Location Tracking|R6]] · [[Feature Catalogue|F6]] · [[P1 Field Recovery Agent|P1]], [[P2 Level-2 Manager|P2]].

## D10 Pre-Delinquency Early Warning

- **Idea:** **[[G3 When Payments Stop#Pre-Delinquency|Pre-Delinquency]] early warning** (before the due date).
- **Evidence it answers:** Covered by enterprise suites such as `Nucleus FinnOne Neo 9.0` and `CreditNirvana EWS` [[Enterprise Collections Suites]].
- **Impact / effort:** Low (outside the problem statement's `"overdue accounts"` scope [[Original-Problem-Statement]]) / Med.
- **Status:** cut ([[Research Report#6b. Differentiator candidates (impact × effort)|Research Report §6b]], [[01 Product Brief#Out of scope (Won't, this hackathon)|Out of scope]]).
- **Requirements it shapes:** none.

---

## Open questions (no decision made here)

- [ ] Does `S1` ([[Open Questions]]) select finals plan (a), promoting runner-up [[#D6 Borrower Self-Cure Page|D6]] into the 36-hour finals scope?
- [ ] Confirm owner decision `S2` ([[Open Questions]]) formalising `TelephonyProvider` (`F21`) as the `D1` answer to `CR-02` call recording and `R16` phone masking.
- [ ] Confirm owner decision `S4` ([[Open Questions]]) locking mechanism-only claims for `D3`'s 5% hold-out inside `R14` and synthetic sentiment views.
- [ ] Validate `D5` cheap-phone (~₹8k) and `D9` check-in assumptions with 3–5 local field agents ([[04 Stress Test]] item #20).
