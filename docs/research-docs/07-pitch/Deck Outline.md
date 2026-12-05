---
type: pitch
status: draft
owner: Nilanchal Jena
updated: 2026-12-03
tags: [pitch, deck]
---

# Deck Outline

> **Superseded 2026-12-04** ([[Decision Log]]): slide content now lives in [[PP Content Index]]. Keep this note for its layout sketches, cite register and image prompts only.

> **Status: draft, interview-finalised 2026-12-03.** This is the build sheet for the base deck. It fixes **what goes on each slide, where, and from which source**. It is not slide copy: the team writes the final wording (template rule #6, below).

## 1. Ground rules (from the template's instruction slide)

| # | Template rule | What it means for us |
|---|---|---|
| 1 | 5 content slides + Slide 0, no extra slides | No "References" slide (the reference SIH deck had one; we cannot). Cites go inline (§3). |
| 2 | Use the template, keep its layout | Keep the dark background, `Team Name` box (top-left), Quasar logo (top-right), college footer, slide number. Replace only the grey prompt text under each title. |
| 3 | Readable fonts, concise points | Dense **panels** with short labels, never paragraphs. Minimum 9 pt on-slide; 7 pt only for cite markers. |
| 4 | Images, diagrams, flowcharts, screenshots | Diagrams and wireframes are native shapes (editable in Canva). AI images are decorative only (§9). |
| 5 | Genuine info, references | Every number carries a cite marker linked to its public URL (§3). |
| 6 | **AI-generated PPT content strictly prohibited** | The base deck is a skeleton: layout, diagrams and fact bullets. **The team rewrites every text box in its own words** before export. No AI images of UI or diagrams. |
| 7 | File name `teamname_problemstatementnumber_projectname` | `CodeGeass_PS01_RecoverIQ.pptx` |
| 8 | No changes after final submission | Run the §10 checklist before uploading. |
| 9 | Pitch video link on the Business Model slide | Mockup-walkthrough video (§8), link on Slide 05. |
| — | Delete the instruction slide (template slide 7) before export | — |

**Decisions from the 2026-12-03 interview:**
- Submit by **5 Dec 2026** (portal closes 30 Dec [[Rules]]); Round 1 live presentation 1–10 Jan 2027.
- Style: **dense, reference-deck style** (3–4 panels per slide, like `26027 (1).pdf`), on the dark Quasar template.
- Stack on Slide 02: **Expo + React/Vite + FastAPI (API and AI worker) + PostgreSQL/PostGIS, AI on CPU** ([[Decision Log]], 2026-12-04; replaces the 2026-12-03 Next.js + Spring Boot choice).
- UI visuals: **native-shape wireframes** drawn in the pptx (no app yet). Labelled "Concept mockup".
- Video: **1–2 min mockup walkthrough** recorded before 5 Dec.
- Pricing: shown, labelled **"Target, not validated"** (`OQ-03`).
- Slide 01 backbone: **case-lifecycle flow with the four USPs as badges**, plus a thin "23/23 requirements" strip.

## 2. Canvas and grid (applies to Slides 01–05)

Template slide is 16:9, 10 in × 5.63 in. Fixed template elements stay where they are.

```
┌───────────────────────────────────────────────────────────┐
│ [Team Name]   SLIDE TITLE (orange)                  [logo] │ ← keep
│───────────────────────────────────────────────────────────│
│                                                           │
│   content area ≈ x 0.45–8.65 in, y 1.25–5.05 in           │
│   (2–4 panels; rounded rectangles, 1 px orange/grey line) │
│                                                           │
│ [cites, 7 pt]   COLLEGE FOOTER (keep)              [01]   │ ← keep
└───────────────────────────────────────────────────────────┘
```

- Panel style: dark translucent fill, thin border, panel heading in orange caps 10–11 pt, body 9–10 pt white/grey.
- Badge style for USPs: orange pill with code (`D1`, `D5`, `D2`, `D8`).
- Placeholders in the base deck: dashed box with ID (`IMG-xx`, `W-xx`), aspect ratio, and one-line description.

## 3. How claims are cited

- On the slide: short marker after the claim, e.g. `[RBI-1]`, **hyperlinked to the public URL**. A visible marker survives print and screenshots; the link alone does not.
- Never link to files in `references/`; judges only receive the pptx.
- Bottom-left of each slide: one 7 pt line listing that slide's markers (`[RBI-1] RBI/2026-27/230 · [OMB] RBI Ombudsman AR FY25 …`).
- After importing to Canva, click-test every link once.

**Cite register (marker → source → URL):**

| Marker | Source | Research ID | URL |
|---|---|---|---|
| RBI-1 | RBI NBFC Responsible Business Conduct Third Amendment Directions 2026, RBI/2026-27/230 | [[Research Report#^src-1\|1]] | https://www.rbi.org.in/scripts/NotificationUser.aspx?Id=13672 |
| RBI-2 | RBI Commercial Banks recovery amendment, RBI/2026-27/223 | [[Research Report#^src-2\|2]] | https://www.rbi.org.in/scripts/NotificationUser.aspx?Id=13665 |
| OMB | RBI Ombudsman Annual Report 2024-25 | [[Research Report#^src-13\|13]] | https://rbi.org.in/Scripts/PublicationsView.aspx?id=23441 |
| MAH | Tribune: RBI bars Mahindra Finance from third-party recovery | [[Research Report#^src-16\|16]] | https://www.tribuneindia.com/news/business/rbi-bars-mahindra-financial-services-from-loan-recovery-through-third-party-agents-434314 |
| BAJ | RBI press release: penalty on Bajaj Finance (₹2.5 cr) | [[Research Report#^src-81\|81]] | https://rbi.org.in/Scripts/BS_PressReleaseDisplay.aspx?prid=50918 |
| RBL | Business Today: recovery agents (RBL ₹2.27 cr) | [[Research Report#^src-19\|19]] | https://www.businesstoday.in/interactive/longread/loan-recovery-agents-or-bullies-inside-the-dark-underbelly-of-indian-banking-262-01-06-2023 |
| ICRA | Deccan Chronicle citing ICRA: unsecured collection efficiency | [[Research Report#^src-18\|18]] | https://deccanchronicle.com/nation/collection-efficiency-in-unsecured-asset-classes-under-pressure-says-icra-1866748 |
| DPD | Inc42 on DPDzero (~60% manual agency work) | [[Research Report#^src-28\|28]] | https://inc42.com/startups/can-dpdzeros-ai-bet-end-the-fear-around-debt-recovery-collections/ |
| LC | LocalCircles: 61% instant-loan users report harassment | [[Sources#^src-162\|162]] | https://localcircles.com/instant-loan-app-usage-interest-rates-reduced-post-rbi-actions-august-09-2024 |
| EE | FinTech Inside: EightyEight (agency payouts, offline cure rates) | [[Sources#^src-139\|139]] | https://fintechinside.substack.com/p/eightyeight |
| LSQ | LeadSquared: cost per telecalling contact | [[Sources#^src-140\|140]] | https://www.leadsquared.com/debt-collection-platform/ |
| WA | WhatsApp Business Messaging Policy | [[Research Report#^src-7\|7]] | https://business.whatsapp.com/policy |
| TRAI | TRAI Directions, 18 Nov 2025 | [[Research Report#^src-12\|12]] | https://trai.gov.in/sites/default/files/2025-11/Directions_18112025_0.PDF |
| GPL | Engadget: Google bans call-recording apps | [[Research Report#^src-80\|80]] | https://www.engadget.com/google-is-banning-third-party-call-recording-apps-from-the-play-store-093201443.html |
| RZP | Razorpay webhooks FAQ | [[Research Report#^src-83\|83]] | https://razorpay.com/docs/webhooks/faqs.md |
| EXPO | Expo BackgroundTask (15-min Android floor) | [[Research Report#^src-82\|82]] | https://docs.expo.dev/versions/latest/sdk/background-task |
| NBFC | Business Standard: RBI Governor, NBFC counts | [[Research Report#^src-74\|74]] | https://www.business-standard.com/finance/news/rbi-guv-flags-asset-quality-risks-urges-sound-underwriting-at-nbfc-meet-126010501125_1.html |
| CAM | Cyril Amarchand: NBFC layer counts | [[Research Report#^src-75\|75]] | https://corporate.cyrilamarchandblogs.com/2025/03/fig-paper-no-42-series-1-regulatory-trends-in-nbfc-sector/ |
| IMARC | IMARC: India debt-collection software market | [[Research Report#^src-76\|76]] | https://www.imarcgroup.com/india-debt-collection-software-market |
| UCB | PIB/Ministry of Cooperation: 1,457 UCBs, 458 in Maharashtra | [[Sources#^src-169\|169]] | ⚠ direct URL unverified, see §11 |

## 4. Slide 0 — Team Information

Fill the existing template fields only. Do not restyle.

| Field | Value |
|---|---|
| Team Name | Code Geass |
| Project Title | RecoverIQ: compliant, offline-first debt collections |
| PS ID | PS 01 |
| PS Domain | FinTech |
| Country Name | India |
| Team Members | Nilanchal Jena (Leader) · Jamil Khan · Mahipal Singh · Neha Bagal |

## 5. Slide 01 — Proposed Solution

**Job of this slide:** prove we understand the problem, then show how one overdue loan moves through RecoverIQ. Criteria: Problem understanding, Innovation ([[Brief#Judging criteria|Brief › Judging criteria]]).

**Layout (4 zones):**

```
┌──────────────────────────────┬──────────────────────────┐
│ A. THE PROBLEM TODAY         │ B. WHY NOW               │
│ (Today → With RecoverIQ      │ 1 Jan 2027 countdown     │
│  2-column table, 5 rows)     │ + 5 RBI rules as chips   │
├──────────────────────────────┴──────────────────────────┤
│ C. HOW IT WORKS: one case, one trail (6-step flow)       │
│ Intake → Score+Reasons → Route → Guard → Act → Paid+Audit│
│        [D8]                    [D1]  [D5]   [D2]         │
├──────────────────────────────┬──────────────────────────┤
│ D. 23/23 REQUIREMENTS strip  │ IMG-01 (decorative)      │
└──────────────────────────────┴──────────────────────────┘
```

**A. Problem today → with RecoverIQ** (template prompt 1; source [[Manual Spreadsheets and WhatsApp]], [[Competitor Matrix]]):

| Today | With RecoverIQ |
|---|---|
| Cases tracked in Excel + WhatsApp, ~60% manual work `[DPD]` | One de-duplicated case record shared by web + app ([[R01 Case Intake\|R1]], [[R21 Shared Case Record\|R21]]) |
| Agents visit blind; same borrower chased twice | Ranked queue with top-3 plain-language reasons ([[R02 Risk Scoring and Ranked Queue\|R2]], D8) |
| Calls at odd hours, visits without notice | Every action checked against RBI rules before it happens (D1, [[R15 Audit and Compliance\|R15]]) |
| Paid borrowers still get reminders (end-of-day status) | Case closes only on gateway confirmation; reminders stop at once ([[R10 Payment Confirmation\|R10]], D2) |
| No proof when the regulator asks | One-click evidence pack from a tamper-evident log (R15) |

**B. Why now** (template prompt 1):
- New RBI recovery rules for NBFCs and banks take effect **1 Jan 2027** `[RBI-1]` `[RBI-2]`.
- Five rule chips: **08:00–19:00 contact** · **24 h pre-visit notice** · **6-month call recordings** · **certified (IIBF) agents** · **instant receipts**. Rule detail: [[Compliance Rules Register]] (`CR-01`–`CR-07`), [[Rulebook - RBI Recovery Agent Directions 2026]].
- Stakes line: RBI has fined Bajaj Finance ₹2.5 cr `[BAJ]` and RBL ₹2.27 cr `[RBL]`, and barred Mahindra Finance from third-party recovery `[MAH]`.
- Scale line: 13,34,244 Ombudsman complaints in FY25; 29.25% about loans and cards `[OMB]`.

**C. How it works: 6-step flow** (template prompt 2; native shapes, diagram `DG-01`):
1. **Intake:** CSV/API upload, de-duplicated into one case (R1, R21).
2. **Score + reasons:** risk score with top-3 reasons (R2) · badge **D8 Explainable**.
3. **Route:** low risk → digital self-cure, high risk → field ([[R03 Channel Decision|R3]], [[R04 Allocation|R4]]).
4. **Guard:** every call, message or visit is checked before it goes out · badge **D1 Compliance Guard**.
5. **Act:** agent app works with no signal and syncs later ([[R07 Offline Capability|R7]]) · badge **D5 Field-proof app**.
6. **Paid + audit:** gateway webhook marks PAID, receipt sent, reminders cancelled, evidence logged · badge **D2 Payment truth**.

**D. Key features** (template prompt 3):
- Four USP cards are the badges above; one line each is enough ([[Differentiator Register]], [[USP Statement]]).
- Strip: "All 23 required capabilities covered" + ~12 tiny icons (intake, scoring, allocation, offline, maps, nudges, payments, PTP, leaderboard, sentiment map, voice notes, roles). R24 (AI) shown as a bonus tag.

**Visuals:** `DG-01` flow (native) · `IMG-01` decorative, right-bottom (§9).
**Cites footer:** `[DPD] [RBI-1] [RBI-2] [BAJ] [RBL] [MAH] [OMB]`.

## 6. Slide 02 — Technical Approach

**Job:** show it is buildable at ₹0 and how the pieces fit. Criteria: Technical feasibility, Implementation.

**Layout (reference-deck pattern: 3 phase columns + stack bar):**

```
┌──────────────┬───────────────────────┬──────────────────┐
│ 1. CAPTURE   │ 2. DECIDE & GUARD     │ 3. ACT & PROVE   │
│ W-01 agent   │ DG-02 architecture    │ W-02 manager     │
│ offline app  │ (core block diagram)  │ queue + evidence │
├──────────────┴───────────────────────┴──────────────────┤
│ TECH STACK bar: Mobile | Web | Core | Data | AI | Integr.│
└─────────────────────────────────────────────────────────┘
```

**DG-02 architecture** (template prompts 2–3; native shapes):
- Clients: **Agent app** (React Native Expo + SQLite outbox) · **Manager dashboard** (React + Vite).
- Core: **FastAPI** (API and AI worker in one codebase) containing Compliance Guard, role-based access, allocation (OR-Tools), payment ledger.
- Data: **PostgreSQL + PostGIS** (one shared case ledger, geo queries) · append-only hash-chained audit table.
- AI service: **Python FastAPI** (scoring, sentiment, speech-to-text).
- Integrations: Razorpay (test) · Brevo email · Android SMS gateway (demo SIM) · WhatsApp Cloud API (test number) · telephony interface (mock in demo).

**Three methodology points** (one panel each, short):
1. **One shared record** (R21): web and app read the same case; personal data encrypted ([[R16 Security and Privacy|R16]]).
2. **Guard before action** (D1): rules stored as data, copied to the phone, checked offline, re-checked on sync. Line to keep: "enforced online, verified on sync".
3. **Payment truth** (D2): PAID only from a signed webhook or the reconciliation poller; one transaction issues the receipt and cancels reminders.

**Tech stack bar** (template prompt 1; logos are allowed, they are not AI content):

| Layer | Tools |
|---|---|
| Mobile | React Native (Expo), expo-sqlite |
| Web | React + Vite, Leaflet + OpenStreetMap |
| Core | FastAPI (Python), Google OR-Tools |
| Data | PostgreSQL + PostGIS |
| AI / ML ([[R24 AI-Driven Approach\|R24]]) | Rules scorecard v1 → LightGBM + SHAP v2 · XLM-RoBERTa sentiment · IndicConformer speech-to-text (all CPU) |
| Integrations | Razorpay test mode · Brevo · Android SMS gateway · WhatsApp Cloud API · mock telephony |
| Hosting / hardware | Free India-region cloud VM (Docker) · dev laptops · 1–2 budget Android phones |

Detail and fallbacks: [[03 Data and APIs]], [[04 API & Data Brief]], [[04 Stress Test]].

**Wireframes:** `W-01` agent app (offline banner, outbox count "3 visits waiting to sync", today's route list) · `W-02` manager queue (ranked cases with top-3 reasons, a blocked-action toast "Call blocked: outside 08:00–19:00").
**Cites footer:** `[EXPO] [RZP]` + open-source attribution line: "Built with open-source tools: Expo, React, FastAPI, PostgreSQL/PostGIS, OR-Tools, LightGBM, OpenStreetMap."

## 7. Slide 03 — Feasibility & Viability

**Job:** show we know what can break and have a plan. Criteria: Technical feasibility, Problem understanding.

**Layout:**

```
┌───────────────┬───────────────┬───────────────┐
│ TECHNICAL     │ ECONOMIC      │ OPERATIONAL   │  ← 3 pillars
├───────────────┴───────────────┴───────────────┤
│ RISK → MITIGATION matrix (5 rows)             │
├───────────────────────────────┬───────────────┤
│ RESOURCES NEEDED (icon row)   │ HONEST LIMITS │
└───────────────────────────────┴───────────────┘
```

**Pillars** (template prompt 1):
- **Technical:** proven frameworks; every dependency has a fallback (rules scorecard if AI is down, greedy allocation if OR-Tools fails, poller if webhooks stop `[RZP]`).
- **Economic:** ₹0 build on open-source and free tiers ([[Decision Log]]); light CPU models, no paid LLM bills.
- **Operational:** CSV intake means a lender can pilot in **one branch in about a week** with no core-banking integration ([[R23 Prototype and Pilot-to-Scale|R23]]); Hindi/Marathi/English app on budget phones.

**Risk → mitigation matrix** (template prompts 2–3; source [[04 Stress Test]], [[Compliance Rules Register]]):

| Risk | How we handle it |
|---|---|
| WhatsApp policy bans "debt collection" `[WA]` (CR-12) | Opt-in utility reminder only, behind a kill switch; falls back to SMS/email ([[Decision Log]] "build + disclose") |
| Android blocks call recording in apps `[GPL]` (CR-02) | Telephony interface: mock in demo, lender's TRAI 1600-series provider in production `[TRAI]` (CR-22) |
| SMS template rules and data in India (CR-09, CR-11) | Demo uses one allow-listed SIM; production uses the lender's DLT templates and India-region hosting |
| Phone clock tampering offline; Android limits background sync `[EXPO]` | GPS fix time + server re-check on sync; sync immediately on reconnect |
| Model trained on synthetic data | We claim mechanisms, not results; lift measured against a 5% hold-out ([[R14 Learning Loop\|R14]]) |

**Resources needed:** free cloud VM · Razorpay test keys · Brevo free tier · WhatsApp test app · 1–2 Android phones · open datasets (licence check `OQ-01`).
**Honest limits box:** demo data is synthetic and labelled; telephony is mocked; WhatsApp is test-number only.
**Visuals:** pillars + matrix are native shapes; no image needed.
**Cites footer:** `[RZP] [WA] [GPL] [TRAI] [EXPO]`.

## 8. Slide 04 — Impact & Benefits

**Job:** who wins and how it grows. Criterion: Potential impact.

**Layout:**

```
┌───────────────┬───────────────┬───────────────┐
│ LENDER        │ FIELD AGENT   │ BORROWER      │ ← 3 stakeholder cards
│ IMG-02 small  │ IMG-03 small  │ IMG-04 small  │
├───────────────┴───────────────┴───────────────┤
│ SOCIAL | ECONOMIC | ENVIRONMENTAL (3 chips)   │
├───────────────────────────────────────────────┤
│ DG-03 pilot-to-scale chevrons (Phase 0 → 3)   │
│ + target outcomes row                         │
└───────────────────────────────────────────────┘
```

**Stakeholder cards** (template prompt 1; personas [[Customers Index]]):
- **Lender / manager** ([[P2 Level-2 Manager|P2]]–[[P4 Executive|P4]], [[P6 Lender as Buyer|P6]]): live queue and field check-ins instead of spreadsheets; one-click evidence for RBI; lower risk of fines `[BAJ]` `[RBL]`.
- **Field agent** ([[P1 Field Recovery Agent|P1]]): app that works offline, no logout loops, voice notes in local language, fair leaderboard adjusted for case difficulty ([[R13 Agent Leaderboard|R13]], D4). Pain points from [[Field App Review Themes]].
- **Borrower** ([[P5 Borrower|P5]]): no calls outside 08:00–19:00, 24 h notice before visits, reminders in their language, instant receipt, reminders stop once paid.

**Benefit chips** (template prompt 2):
- **Social:** fewer harassment cases (61% of instant-loan users report harassment `[LC]`); borrower's side recorded in their language (CR-15).
- **Economic:** low-risk cases move to digital self-cure instead of telecalling at ₹38–62 per contact `[LSQ]`; field visits go where cure chances are higher (agency payouts reach 40–60% in late buckets `[EE]`).
- **Environmental:** paperless receipts and notices; route clustering by pin code cuts travel (R4).

**DG-03 pilot-to-scale** (template prompt 3; source [[R22 Mobile-First Auditable Scalable|R22]], R23, [[Research Report#9. Business and impact case|Research Report §9]]):
`Phase 0` 1 branch, ~10 agents, 4 weeks → `Phase 1` all branches of the lender → `Phase 2` new loan products by rule configuration, no code change → `Phase 3` multi-lender SaaS.
**Target outcomes row:** 100% of actions inside legal contact windows · 0 duplicate payment postings · promise-kept and cure rate measured against a 5% hold-out (targets, labelled).
**Cites footer:** `[BAJ] [RBL] [LC] [LSQ] [EE]`.

## 9. Slide 05 — Business Model & Market Analysis

**Job:** who pays, who else exists, why us, and the video. Criteria: Potential impact, Innovation, Presentation.

**Layout:**

```
┌───────────────────────────┬───────────────────────────┐
│ BUSINESS MODEL (4 cards)  │ COMPETITOR TABLE (3 rows) │
│ Value · Customers ·       │ Manual / Enterprise SaaS /│
│ Revenue · Cost            │ CaaS & CPaaS              │
├───────────────────────────┼───────────────────────────┤
│ USP row (4 badges)        │ ▶ PITCH VIDEO box + link  │
└───────────────────────────┴───────────────────────────┘
```

**Business model cards** (template prompt 1; [[P6 Lender as Buyer]], [[Research Report#9. Business and impact case|Research Report §9]]):
- **Value:** "Collections that meet the 2027 RBI rules, live in one branch in a week."
- **Customers:** small and mid-size lenders: ~9,000 registered NBFCs (656 middle layer) `[NBFC]` `[CAM]` and 1,457 urban co-operative banks (458 in Maharashtra) `[UCB]`. Market: India debt-collection software ~USD 190.9M (2025) `[IMARC]`.
- **Revenue:** monthly SaaS per active agent, **₹500–1,000 per agent per month (target, not validated, `OQ-03`)**. Example: 5 lenders × 50 agents × ₹750 × 12 = ₹22.5 lakh/yr (illustration).
- **Cost:** India-region server and database per lender; SMS/WhatsApp fees passed through at cost; lightweight self-hosted AI.

**Competitor table** (template prompt 2; [[Competitor Matrix]]):

| Alternative | Who uses it | Gap | RecoverIQ |
|---|---|---|---|
| Excel + WhatsApp | Small NBFCs, agencies | No audit trail, stale payment status, not ready for 2027 rules | Shared case record + guard before action |
| Enterprise SaaS (Credgenics, Mobicule, Vymo, Spocto X) | Large banks and NBFCs | Long rollouts; Play reviews cite logout loops, sync failures, battery drain ([[Field App Review Themes]]) | Offline-first app (D5), 1-week CSV pilot (R23) |
| Collections-as-a-service / CPaaS (DPDzero, Exotel, Gupshup) | Outsourced or channel-only | Lender gives up control, or no case/field layer | Lender keeps data and staff in one platform |

**USP row** (template prompt 3): D1 Compliance Guard · D5 Field-proof offline app · D2 Payment truth · D8 Explainable scoring.

**Pitch video box** (template prompt 4): play-icon card, title "Watch: RecoverIQ in 90 seconds", shareable link (anyone-with-link), plus a QR code. Link text placeholder: `[VIDEO LINK]`.

**Cites footer:** `[NBFC] [CAM] [UCB] [IMARC]`.

### Pitch video plan (1–2 min, mockup walkthrough)

Screen-record the deck's wireframes (or a clickable Canva/Figma version) with voice-over. Label it "concept walkthrough".

| Time | Show | Say (team's own words) |
|---|---|---|
| 0:00–0:20 | IMG-01, Slide 01 zone A | The spreadsheet problem and the 1 Jan 2027 RBI deadline |
| 0:20–0:45 | DG-01 flow | One case, one trail: intake → score → route → guard |
| 0:45–1:25 | W-02 blocked call, W-01 offline outbox, PAID flip | The three "aha" moments: 19:05 call blocked, offline visit syncs, payment stops reminders |
| 1:25–1:45 | DG-03, USP row | One-branch pilot, who benefits, ask |

## 10. Visual register

Every placeholder in the base deck carries one of these IDs.

| ID | Slide | Type | Size / ratio | Content |
|---|---|---|---|---|
| DG-01 | 01 | Native diagram | full width, ~1.1 in tall | 6-step case flow with D-badges |
| DG-02 | 02 | Native diagram | centre column | Architecture blocks |
| DG-03 | 04 | Native diagram | full width chevrons | Phase 0 → 3 |
| W-01 | 02 | Native wireframe | phone, 9:19 | Agent app, offline outbox |
| W-02 | 02 | Native wireframe | web, 16:10 | Manager queue + blocked-action toast |
| IMG-01 | 01 | AI image, decorative | 4:3 | Problem scene |
| IMG-02 | 04 | AI image, decorative | 1:1 | Lender/manager |
| IMG-03 | 04 | AI image, decorative | 1:1 | Field agent |
| IMG-04 | 04 | AI image, decorative | 1:1 | Borrower |
| IMG-05 | 05 | AI image, decorative, optional | 16:9 | Pitch-video thumbnail (slot shows a plain tile until added) |

### Image prompts (ChatGPT / Nano Banana)

Decorative only (rule #6 decision): no text, no UI, no logos in any image. Use the shared style line in every prompt so the set matches.

**Shared style line:** `Flat vector editorial illustration, deep navy-black background (#0B0F1A), warm orange accent (#F28C28) with soft white highlights, subtle grain, clean shapes, Indian setting, no text, no letters, no logos, no UI screens with readable content.`

- **IMG-01 (4:3), problem scene:** `A tired loan-collections manager in a small Indian NBFC branch office at night, surrounded by stacks of paper files, a laptop showing an abstract messy spreadsheet grid, and a phone overflowing with chat bubbles; a wall calendar hints at a deadline. + [style line]`
- **IMG-02 (1:1), lender:** `A confident branch manager at a clean desk looking at a large monitor with abstract ranked bars and a map with glowing pins, calm and in control. + [style line]`
- **IMG-03 (1:1), field agent:** `A field recovery agent on a scooter in a narrow Indian town lane with weak mobile signal, holding a budget Android phone that shows a simple check mark icon, golden-hour light. + [style line]`
- **IMG-04 (1:1), borrower:** `A middle-aged Indian shopkeeper at a small kirana store receiving a polite reminder on their phone, a green check and a receipt icon floating nearby, relieved expression. + [style line]`

- **IMG-05 (16:9), video thumbnail (optional):** `Split scene: on the left a field agent in an Indian street holding a phone, on the right a manager at a dashboard, a glowing orange line connecting the two phones like a shared record, cinematic wide shot. + [style line]`

Base deck v2 (`CodeGeass_PS01_RecoverIQ_base_v2.pptx`) adds stat cards, Lucide icons and Simple Icons tech logos; body text is 7.5–8 pt minimum.

Regenerate any image that shows garbled text; crop to the ratio above before placing.

## 11. Before submitting (5 Dec 2026)

- [ ] Team rewrote **every** text box in its own words (rule #6).
- [ ] All cite markers hyperlinked; links click-tested after Canva import.
- [ ] `[UCB]` URL verified on pib.gov.in, or drop the 458-Maharashtra figure (source marked ⚠ unverified in [[Sources]]).
- [ ] Team details on Slide 0 confirmed by all four members.
- [ ] `Team Name` box shows "Code Geass" on Slides 01–05.
- [ ] Video recorded, link set to "anyone with link", pasted on Slide 05, QR tested.
- [ ] Synthetic data and pricing shown as labelled targets/synthetic.
- [ ] Instruction slide (template slide 7) deleted.
- [ ] Exported as `CodeGeass_PS01_RecoverIQ.pptx`; PDF export checked for shifted fonts and diagrams.

## 12. Review rubric for step 3

When the Canva version comes back, each slide is scored 1–5 on the judging criteria ([[Brief#Judging criteria|Brief › Judging criteria]], [[Judge Lens]]): problem understanding, innovation, technical feasibility, implementation, potential impact, presentation. Plus pass/fail checks: answers all template prompts on that slide · every number cited · readable at 100% zoom · no AI-looking text.

## Open questions

- [ ] `OQ-03`: buyer price validation (pricing stays labelled "target").
- [ ] `OQ-01`: dataset licences for the AI claims on Slide 02.
- [ ] `S2`: telephony bridge scope (Slide 03 says "mock in demo").
- [ ] Is there a public project link (GitHub or landing page) to add, as the reference deck did? None exists yet.
