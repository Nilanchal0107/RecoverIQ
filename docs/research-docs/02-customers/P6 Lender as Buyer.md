---
type: customer
id: P6
status: researching
owner: AI
updated: 2026-12-01
tags: [customer]
---

# P6 Lender as Buyer

> **Status: researching (drafted by AI, pending teammate review).** Expands the stub added on 2026-11-13 (`P1–P4` use RecoverIQ inside a lender, `P5` is the borrower, and `P6` is the regulated lending institution deciding to buy and deploy it). Combines [[Research Report#9. Business and impact case|Research Report §9]], competitor gaps in [[Competitor Matrix]], and RBI outsourcing/recovery mandates.

## 1. Snapshot

- **Who:** Small and mid-size Indian regulated lenders—specifically **middle-layer (`656`) and base-layer (`~8,300+`) [[G2 Who Lends and Who Sets the Rules#NBFC (Non-Banking Financial Company)|NBFCs]]** (out of ~9,000 registered NBFCs) and **1,457 [[G2 Who Lends and Who Sets the Rules#Other Lender Types|Urban Co-operative Banks (UCBs)]]** (led by `458` in Maharashtra, `250` in Karnataka, `211` in Gujarat) with field collections [[Research Report#^src-74|74]][[Research Report#^src-75|75]][[Research Report#9. Business and impact case|Research Report §9]][[Sources#^src-169|169]]. The buying committee spans Head of Collections / COO (business owner), Chief Compliance Officer / Legal (regulatory gatekeeper), Head of IT / CISO (security & outsourcing check), and CFO / Procurement ([[G8 Business and Market Words#ROI (Return on Investment)|ROI]] & pricing sign-off).
- **Situation:** Faces a hard regulatory deadline—**1 January 2027** for RBI's uniform recovery-agent conduct directions [[Research Report#^src-1|1]][[Research Report#^src-2|2]]—alongside RBI's **Managing Risks in Outsourcing Directions, 2025** (`RBI/DOR/2025-26/363`, `293`, `171`, legacy transition **10 April 2026**) [[Sources#^src-168|168]] and **DPDP Rules 2025** (phasing in around May 2027) [[Research Report#^src-9|9]]. Still relies on manual Excel sheets + basic dialers + small 30–100-agent agencies [[Research Report#^src-28|28]][[Sources#^src-139|139]].
- **Current workaround:** Either runs [[Manual Spreadsheets and WhatsApp]] (`no` on 20 of 23 applicable requirements in [[Competitor Matrix]]) or evaluates heavyweight enterprise platforms (`Credgenics`, `Mobicule`, `Spocto X`, `FinnOne Neo`, `CreditNirvana`) whose quote-only pricing and multi-month CBS integration timelines target Tier-1 banks/NBFCs [[Competitor Matrix]][[Research Report#9. Business and impact case|Research Report §9]], or outsourced Collection-as-a-Service (`DPDzero`) that takes over execution rather than equipping the lender's own teams [[DPDzero]].
- **Needs:** *"RBI-2027-ready collections, live in one branch in a week"* [[Research Report#9. Business and impact case|Research Report §9]]—day-1 CSV/JSON intake without waiting months for CBS middleware (`R1`), pre-action Compliance Guard + 1-click audit packs (`D1`, `R15`), India-resident DPDP-compliant hosting (`CR-09`, `CR-10`), direct-to-lender gateway settlement (`CR-08`), verifiable hold-out ROI (`R14`), and transparent per-agent [[G8 Business and Market Words#SaaS and Per-Seat Pricing|SaaS]] pricing (`₹500–₹1,000/agent/month` assumption [[Research Report#9. Business and impact case|Research Report §9]], open question `OQ-03`).

## 2. A day in their work

_Covers the institutional evaluation, due diligence, pilot, and rollout cycle a lender's buying committee executes under RBI rules ([[Research Report#9. Business and impact case|Research Report §9]], [[01 Domain and Regulation#2.4 Outsourcing rules|01 Domain and Regulation §2.4]], [[Sources#^src-168|168]])._

1. **Trigger & problem discovery (Head of Collections / CCO):** Rising unsecured slippage or a compliance gap audit ahead of **1 Jan 2027** forces the team to replace manual agency Excel sheets (`"anywhere from a dozen to hundreds"` of agencies [[Sources#^src-139|139]]). Enterprise RFP quotes and 6-month CBS integration timelines stall smaller lenders [[Enterprise Collections Suites]][[Research Report#9. Business and impact case|Research Report §9]].
2. **Materiality & RBI outsourcing due diligence (Compliance + IT/CISO):** Under RBI's **Managing Risks in Outsourcing Directions, 2025** (`RBI/DOR/2025-26/363` for NBFCs; `293` for UCBs; `171` for Commercial Banks), cloud collections SaaS handling customer PII and field execution undergoes materiality assessment and Board-policy vendor due diligence [[Sources#^src-168|168]]. Compliance & IT verify five hard gates:
   - **Data residency (`CR-09`):** All borrower PII stays strictly in Indian servers (`Digital Lending 2025 para 13(iv)` [[Research Report#^src-8|8]]).
   - **Direct fund flow (`CR-08`):** Payment links/QR settle directly into the lender's own bank/gateway account—never a third-party pool account (`para 9(ii)/(iii)` [[Research Report#^src-8|8]]).
   - **DPDP & security (`CR-10`):** Encryption/masking, 1-year processing logs, 72 h breach reporting, and no unmasked PII sent to external US/cloud AI APIs ([[04 Stress Test]] #12).
   - **Right to audit & exit plan:** RBI/auditor inspection access, tamper-evident exportable audit logs (`R15`), sub-contractor disclosure, BCP, and clean CSV/DB exit portability [[Sources#^src-168|168]].
   - **Channel compliance (`CR-11`, `CR-12`):** Lender registers its own DLT entity/headers/whitelisted URLs, onboarded `1600`-series telephony provider (`TRAI PR 135/2025` [[Research Report#^src-11|11]]), and approved WABA utility templates (with RecoverIQ's WhatsApp policy disclosure [[Decision Log]]).
3. **Commercial & ROI sign-off (CFO / CEO):** Benchmarks transparent SaaS seat fees (`₹500–₹1,000/agent/month` assumption; SOM model uses `₹750` midpoint [[Research Report#9. Business and impact case|Research Report §9]]) against expensive agency commissions (`2–5%` in DPD 7–30 up to `40–60%` in DPD 180+ [[Sources#^src-139|139]]), manual telecaller cost (`₹38–62`/contact [[Sources#^src-140|140]]), and RBI conduct penalties (`₹3.8L–₹2.5 cr` [[01 Domain and Regulation#2.10 Enforcement precedents (RBI)|01 Domain and Regulation §2.10]]).
4. **Phase 0 — 1-branch pilot (4 weeks, `R23`):** Rather than touching core banking APIs on day 1, branch staff export overdue accounts via CSV (`R1`) for ~10 agents in one branch. Success is measured honestly via PTP kept rate and cure rate against the **5% random hold-out** (`R14`) plus internal audit verification of the generated evidence packs (`R15`) [[Research Report#9. Business and impact case|Research Report §9]].
5. **Phases 1–3 — Multi-branch, multi-portfolio rollout (`R22`):** Once pilot exit criteria pass, additional branches, products (`PL`, `TW`, `MFI`), and state rules are enabled by configuration (`lender → portfolio → region → branch`) [[Research Report#9. Business and impact case|Research Report §9]].

## 3. Goals

- **Achieve provable 1 Jan 2027 RBI compliance fast:** Satisfy `CR-01`–`CR-07` (`08:00–19:00` window, `6`-month call recordings, `24 h` visit notice, `IIBF`-certified agents with 1-year grace, published agency website list updated within 7 days, prompt receipts, GRO details) without halting branch recovery [[Research Report#^src-1|1]][[Research Report#^src-2|2]][[01 Domain and Regulation#2.1 RBI recovery-agent directions 2026 (final; effective 1 Jan 2027). THE core rulebook|01 Domain and Regulation §2.1]].
- **Pass RBI Outsourcing & DPDP inspections:** Maintain a compliant Central Register entry, India-hosted encrypted data, full audit trails, and clean exit portability ahead of the **10 Apr 2026** legacy contract deadline and **May 2027** DPDP phase-in [[Sources#^src-168|168]][[Research Report#^src-9|9]].
- **Prove measurable recovery ROI without vendor lock-in:** Lift collection efficiency (vs `12–15%` offline baseline [[Sources#^src-139|139]] and `88%` unsecured pool benchmark [[Research Report#^src-18|18]]) and reduce reliance on high-commission late-bucket agencies while keeping full ownership of borrower data, internal staff, and agency relationships [[DPDzero]][[R21 Shared Case Record|R21]].
- **Adopt without an enterprise IT project:** Launch a branch pilot in days using CSV/JSON exports (`R1`) instead of waiting months for bespoke CBS/LOS API integration [[Manual Spreadsheets and WhatsApp]][[Enterprise Collections Suites]].

## 4. Pains, with evidence

1. **Existential enforcement & license risk:** RBI explicitly holds the Regulated Entity responsible for outsourced agent misconduct (*"you outsource the activity, but not the risk"* [[Sources#^src-168|168]]). Enforcement includes barring Mahindra Finance from third-party recovery agents (Sep 2022–Jan 2023 [[Research Report#^src-16|16]]), fining Bajaj Finance ₹2.5 crore (2021 [[Research Report#^src-81|81]]), RBL Bank ₹2.27 crore (2023), HDFC Bank ₹1 crore (2024), and Navi Finserv (Feb 2026) [[01 Domain and Regulation#2.10 Enforcement precedents (RBI)|01 Domain and Regulation §2.10]].
2. **Enterprise SaaS is priced and architected above small/mid lenders:** Leading vendors (`Credgenics`, `Mobicule`, `Spocto X`, `FinnOne Neo`, `CreditNirvana`) use opaque custom enterprise quotes (`OQ-03`) and heavy CBS deployments aimed at Tier-1 institutions (`150+` lenders / `200+` FIs / `$9B+` portfolios) [[Competitor Matrix]][[Credgenics]][[Enterprise Collections Suites]], while `DPDzero` takes over collections as an outsourced service [[DPDzero]].
3. **High manual agency leakage & commission drain:** Smaller lenders still hand unprotected Excel sheets to small agencies [[Sources#^src-139|139]], spending `2–5%` (early) to `40–60%` (DPD 180+) on commissions for `12–15%` offline efficiency [[Sources#^src-139|139]], with ~60% manual agency workflows [[Research Report#^src-28|28]] and zero proof of conduct or cash attribution (`Collections PWR` ₹39k dispute [[Sources#^src-127|127]]).
4. **Non-transparent vendor metrics & unverified ROI:** Commercial platforms publish self-reported lifts (`Spocto` 60%, `DPDzero` 22%, `Gnani` 63%) without controlled hold-outs [[02 Landscape and Prior Art#6. Could not verify / open items|02 Landscape and Prior Art §6]], making CFO/Board approval harder.
5. **Complex cross-regulator compliance burden:** Lenders must coordinate RBI 2026 recovery rules, RBI 2025 Digital Lending (`para 9(ii)`, `13(iv)`), RBI Nov 2025 Outsourcing (`RBI/DOR/2025-26/363` / `293` / `171`), DPDP Rules 2025 (`Rules 6–8`, up to ₹250 cr security penalty), TRAI `1600`-series voice (`Jan–Mar 2026` deadlines) + DLT URL whitelisting, and state criminal recovery laws (`Karnataka Act 15 of 2025`, `Tamil Nadu 2025`) [[01 Domain and Regulation#2. Regulation that binds the platform|01 Domain and Regulation §2]][[Sources#^src-168|168]].

## 5. What they need from RecoverIQ

While `P6` is the buying organisation rather than an end-user screen role in [[01 Product Brief#Features|Product Brief › Features]], procurement depends directly on [[R01 Case Intake|R1]], [[R08 Digital Nudges|R8]], [[R09 Payment Collection and Receipt|R9]], [[R10 Payment Confirmation|R10]], [[R12 Dashboards|R12]], [[R14 Learning Loop|R14]], [[R15 Audit and Compliance|R15]], [[R16 Security and Privacy|R16]], [[R17 Role Permissions|R17]], [[R21 Shared Case Record|R21]], [[R22 Mobile-First Auditable Scalable|R22]], and [[R23 Prototype and Pilot-to-Scale|R23]]:

- **One-week branch pilot via CSV (`F1`, `F23` · `R1`, `R23`):** Zero-API-wait CSV/JSON import with duplicate protection so a Maharashtra NBFC or UCB can pilot one branch (~10 agents) in days [[Research Report#9. Business and impact case|Research Report §9]].
- **Pre-action Compliance Guard & audit-ready exports (`F15`, `F16`, `F21` · `D1`):** Enforces `CR-01`–`CR-07`, maintains hash-chained logs (`R15`) with RBI inspection/evidence-pack PDF/JSON exports (`O8`), and preserves agency compliance records (`CR-04`). *(Requires lender's own `1600`-series telephony provider, DLT entity/templates, and WABA account in production.)*
- **Direct RE settlement & India data residency (`F9`, `F10`, `F17`, `F22` · `D2`):** Payment links/QR execute on the lender's own gateway credentials (`CR-08`), PII is AES-GCM encrypted with India-region hosting (`CR-09`, `CR-10`—production AI must also run inside India, not over a dev tunnel per [[04 Stress Test]] #12), and `lender_id` multi-tenant isolation supports scale (`R22`).
- **Honest pilot measurement (`F14` · `R14`):** Built-in 5% random hold-out ([[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a R14]]) and configurable unit-cost reporting (`R12`) so the lender verifies real cure uplift before scaling.

## 6. Device, language and working conditions

- **Technical environment:** Many base/middle-layer NBFCs and UCBs run legacy Core Banking Systems (CBS) or Loan Management Systems (LMS) with batch CSV/Excel exports and limited internal IT bandwidth [[Sources#^src-139|139]][[Sources#^src-140|140]].
- **Deployment & compliance posture:** Must support Indian cloud/VM deployment (`Azure India region` / Docker Compose in pilot, horizontally scaled stateless FastAPI + managed PostgreSQL/PostGIS + India-hosted AI/Bhashini in production [[Research Report#9. Business and impact case|Research Report §9]][[04 Stress Test]]), clean data portability (no proprietary lock-in), and documented third-party/open-source licensing (`T&C 06` / [[04 Stress Test]] #21).
- **Geography:** Initial go-to-market target is Maharashtra NBFCs and UCBs (`458` UCBs in Maharashtra—nearly a third of India's `1,457` UCBs [[Sources#^src-169|169]]) accessible near the team's Mumbai base [[Research Report#9. Business and impact case|Research Report §9]], driving Marathi/Hindi/English multi-language requirements (`R20`, `K15`).

## 7. Quotes and evidence

- **Market footprint (`Research Report §9` & PIB 2025):** India has **~9,000 registered NBFCs**, including **656 middle-layer** and **15 upper-layer** NBFCs (2025 approx.) [[Research Report#^src-74|74]][[Research Report#^src-75|75]], plus **1,457 Urban Co-operative Banks** (with **458 in Maharashtra**, **250 in Karnataka**, **211 in Gujarat**) [[Sources#^src-169|169]]. One paid analyst estimates India's debt-collection software market at **USD 190.9 million** in 2025 (⚠ single analyst source [[Research Report#^src-76|76]]).
- **Outsourcing & IT procurement mandate (`RBI/DOR/2025-26/363`, `293`, `171`):** All NBFCs, UCBs, and commercial banks are subject to unified financial + IT outsourcing risk rules effective 28 Nov 2025 (transition ending **10 Apr 2026**), requiring Board policies, vendor due diligence, Central Register logging, RBI audit access, BCP/DR, and exit plans [[Sources#^src-168|168]].
- **Unit-economics & ROI thesis (labelled assumptions in [[Research Report#9. Business and impact case|Research Report §9]]):**
  - Target price assumption: **₹500–₹1,000 per active agent per month** (`₹750` midpoint assumption); Year-1 SOM = `5 small lenders × 50 agents × ₹750 × 12` = **₹22.5 lakh/year** (arithmetic on assumptions; unvalidated by buyer interviews).
  - *"For every ₹750 a lender spends on one agent's RecoverIQ seat in a month, one extra cured EMI (assumption: a typical small-ticket EMI of a few thousand rupees) pays it back several times over. And a single avoided RBI penalty for recovery conduct (the RBI fined Bajaj Finance ₹2.5 crore in 2021 over recovery-agent harassment [[Research Report#^src-81|81]], and barred Mahindra Finance from using third-party recovery agents in 2022 [[Research Report#^src-16|16]]) dwarfs a year of seats."* [[Research Report#9. Business and impact case|Research Report §9]]
- **Evidence gap:** No pilot lender conversation or willingness-to-pay validation has been completed yet (`OQ-03` and `OQ-04` in [[Open Questions]]).

## 8. Open questions

- [ ] Validate realistic per-agent SaaS pricing (`₹500–₹1,000` range assumption) and preferred billing model (per seat vs per active case) with a target buyer (`OQ-03` in [[Open Questions]]).
- [ ] Reach at least one pilot NBFC or Maharashtra UCB through college/alumni networks (`OQ-04` in [[Open Questions]]) to test CSV intake (`R1`), evidence-pack format (`R15`), and outsourcing-checklist friction ([[Sources#^src-168|168]]).
- [ ] Document the standard RBI Outsourcing (`363`/`293`) + DPDP vendor due-diligence pack (data-flow diagram, exit export, sub-processor list, India hosting) for pitch Q&A (`R22`/`R23`).
- [ ] Verify canonical `rbi.org.in` and `pib.gov.in` URLs for [[Sources#^src-168|168]] and [[Sources#^src-169|169]] before locking this note.

## Sources

- [[Research Report#9. Business and impact case|Research Report §9]] · [[Open Questions]] (`OQ-03`, `OQ-04`) · [[Decision Log]]
- [[Competitor Matrix]] · [[Manual Spreadsheets and WhatsApp]] · [[DPDzero]] · [[Enterprise Collections Suites]]
- [[01 Domain and Regulation#2.3 RBI Digital Lending Directions, 2025|01 Domain and Regulation §2.3]] · [[01 Domain and Regulation#2.4 Outsourcing rules|§2.4]] · [[01 Domain and Regulation#2.10 Enforcement precedents (RBI)|§2.10]] · [[01 Domain and Regulation#3. Market size and pain numbers|§3]]
- [[Research Report#^src-1|1]] · [[Research Report#^src-2|2]] · [[Research Report#^src-8|8]] · [[Research Report#^src-9|9]] · [[Research Report#^src-11|11]] · [[Research Report#^src-16|16]] · [[Research Report#^src-18|18]] · [[Research Report#^src-28|28]] · [[Research Report#^src-74|74]]–[[Research Report#^src-76|76]] · [[Research Report#^src-81|81]]
- [[Sources#^src-127|127]] · [[Sources#^src-139|139]] · [[Sources#^src-140|140]] · [[Sources#^src-164|164]] · [[Sources#^src-168|168]] · [[Sources#^src-169|169]]
