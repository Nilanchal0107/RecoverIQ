---
type: customer
id: P4
status: researching
owner: AI
updated: 2026-12-01
tags: [customer]
---

# P4 Executive

> **Status: researching (drafted by AI, pending teammate review).** Expands the stub copied from [[01 Product Brief#Personas|Product Brief › Personas]] using RBI macro asset-quality data, ICRA benchmarks, and RecoverIQ's executive scope in [[04 API & Data Brief#Auth and roles|API & Data Brief › Auth and roles]].

## 1. Snapshot

- **Who:** Executive — Head of Collections, Chief Risk Officer (CRO), Chief Operating Officer, or MD/CXO overseeing all lending regions and loan products [[01 Product Brief#Personas|01 Product Brief]][[04 API & Data Brief#Auth and roles|04 API & Data Brief]].
- **Situation:** Holds enterprise-wide accountability for [[G1 Money and Loans#Portfolio|portfolio]] [[G6 Measuring Collections#Collection Efficiency|collection efficiency]], [[G3 When Payments Stop#Slippage Ratio|slippage]] into [[G3 When Payments Stop#NPA (Non-Performing Asset)|NPA]], [[G6 Measuring Collections#Cost-to-Collect|cost-to-collect]], and regulatory/board governance across states and product lines (personal loans, two-wheelers, microfinance, credit cards) [[01 Domain and Regulation#3. Market size and pain numbers|01 Domain and Regulation §3]][[04 API & Data Brief#Entities (key fields)|04 API & Data Brief › E2]].
- **Current workaround:** Monthly Management Information System (MIS) slide decks compiled manually across branches and external agencies [[01 Product Brief#Personas|01 Product Brief]], backward-looking [[G3 When Payments Stop#GNPA and NNPA|GNPA]]/[[G6 Measuring Collections#PAR (Portfolio at Risk)|PAR]] summaries, and reactive crisis firefighting after regulatory notices or state-level delinquency spikes [[01 Domain and Regulation#3. Market size and pain numbers|01 Domain and Regulation §3]][[01 Domain and Regulation#4. "Why now" (2024–2026)|§4]].
- **Needs:** Glanceable real-time multi-region KPIs (collection rate, [[G3 When Payments Stop#Ageing|ageing]], cost per recovery, agency/agent performance, live field activity), city/state borrower sentiment visibility (`R19`), read-only audit/evidence oversight (`R15`) without raw PII access (`R16`), and a low-friction [[G8 Business and Market Words#Pilot and Rollout|pilot-to-scale]] multi-portfolio path (`R22`, `R23`) [[01 Product Brief#Features|01 Product Brief › Features]][[04 API & Data Brief#Auth and roles|04 API & Data Brief]].

## 2. A day in their work

_Workflow synthesized from [[02 UX Brief#Journeys|02 UX Brief › J1 (step 1)]], [[04 API & Data Brief#Auth and roles|04 API & Data Brief › Auth and roles]], and executive oversight themes in [[01 Domain and Regulation]]._

1. **Morning executive pulse (`S2`):** Opens the executive dashboard ([[R12 Dashboards|R12]]) across all regions and portfolios ([[R22 Mobile-First Auditable Scalable|R22]]) with clear `"synthetic data"` labels during the demo ([[04 Stress Test]] #7/#9). Scans overall [[G6 Measuring Collections#Collection Efficiency|collection rate]], [[G3 When Payments Stop#Ageing|ageing]] distribution across [[G3 When Payments Stop#SMA (Special Mention Account)|SMA-0/1/2]] and [[G3 When Payments Stop#NPA (Non-Performing Asset)|NPA]], [[G6 Measuring Collections#Cost-to-Collect|cost per recovery]], and live field check-in counts without waiting for end-of-month MIS decks.
2. **State stress & sentiment inspection (`S9`):** Checks the city and state borrower sentiment map ([[R19 Sentiment View|R19]], [[Assumptions#AS3 Sentiment source|AS3]]), drilling down from state aggregates to city drivers and sample anonymised reasons (e.g., spotting regional stress analogous to Karnataka's MFI PAR 31–180 jump from `4.5%` to `10.2%` in one quarter [[Research Report#^src-6|6]]) while keeping the map explicitly labelled as demo/sample-grounded rather than statistical population truth ([[04 Stress Test]] #9/#20).
3. **Portfolio cost & agency performance check (`S2`, `S10`):** Compares agency/branch cost per recovery and leaderboard fairness ([[R13 Agent Leaderboard|R13]], `D4`) to see whether digital self-cure is diverting low-risk accounts away from expensive field/late-bucket agency payouts (which run 2–5% in DPD 7–30 and climb to 40–60% in DPD 180+ [[Sources#^src-139|139]]).
4. **Board / Audit Committee assurance (`S11`, `S4` read-only):** Spot-checks hash-chain verification (`O25`) and sample case [[G7 Rules That Protect Borrowers#Audit Trail and Evidence Pack|evidence packs]] (`O8`) to verify compliance with the 1 Jan 2027 RBI directions and Nov 2025 Outsourcing Directions [[Research Report#^src-1|1]][[Sources#^src-168|168]]. Per [[04 API & Data Brief#Auth and roles|04 API & Data Brief]], `EXEC` scope enforces least-privilege privacy ([[R16 Security and Privacy|R16]]): the executive inspects portfolio KPIs and audit proofs but **cannot** unmask individual borrower phone numbers (`O9` restricted to L2/L1).
5. **Expansion & rollout sign-off (`R22`, `R23`):** Evaluates 4-week branch pilot exit criteria (PTP kept rate and cure rate vs the 5% hold-out group, plus audit-pack pass [[Research Report#9. Business and impact case|Research Report §9]]) before configuring additional regions, branches, or loan products without code rebuilds.

## 3. Goals

- **Contain credit cost, slippage, and provisioning:** RBI's June 2026 Financial Stability Report puts Scheduled Commercial Bank GNPA at `1.8%` (slippage `1.2%`, PCR `75.6%`) projected to edge up to `1.9%` (`3.8–4.1%` adverse) by Mar 2028, while NBFC GNPA (sample of 174 UL+ML NBFCs holding ₹34.45 lakh crore advances) stands at `2.4%` and is projected at `2.8%` by Mar 2027 [[Research Report#^src-5|5]][[01 Domain and Regulation#3. Market size and pain numbers|01 Domain and Regulation §3]]. Preventing accounts from crossing 90+ DPD directly avoids mandatory [[G3 When Payments Stop#Provisioning|provisioning]] hits.
- **Protect unsecured collection efficiency:** ICRA-rated unsecured pools (MFI, personal loans, unsecured SME) fell from `92%` collection efficiency in Mar 2024 to `88%` in Dec 2024 (vs `>95%` for secured SME) [[Research Report#^src-18|18]], while retail unsecured credit totals ~₹15.1 lakh crore (Mar 2025) [[01 Domain and Regulation#3. Market size and pain numbers|01 Domain and Regulation §3]].
- **Reduce Cost-to-Collect across buckets:** Vendor CEO/industry estimates put annual Indian bank+NBFC collection spend at roughly ₹40,000–42,000 crore order of magnitude (⚠ vendor estimates [[01 Domain and Regulation#3. Market size and pain numbers|01 Domain and Regulation §3]]), with offline portfolio collection efficiency around `12–15%` and late-bucket agency commissions reaching `40–60%` [[Sources#^src-139|139]]. Shifting low-risk cases to digital nudges protects margins.
- **Zero existential regulatory or reputational shocks:** Safeguard the licence and board standing under RBI Governor Sanjay Malhotra's Jan 2026 NBFC oversight message on sound underwriting, asset quality, customer centricity, and fair recovery [[Research Report#^src-74|74]], plus RBI's 1 Jan 2027 conduct rules [[Research Report#^src-1|1]][[Research Report#^src-2|2]] and Nov 2025 Outsourcing Directions [[Sources#^src-168|168]].

## 4. Pains, with evidence

1. **Delayed monthly MIS hiding intra-month deterioration:** Executive visibility relies on lagging monthly MIS decks assembled from fragmented branch/agency spreadsheets [[01 Product Brief#Personas|01 Product Brief]][[Sources#^src-140|140]], delaying corrective action when a region or product spikes (as seen when microfinance PAR 31–180 tripled nationally from `2.1%` in Mar 2024 to `6.4%` in Dec 2024 [[Research Report#^src-6|6]]).
2. **Board-level liability for unmonitored third-party conduct:** Under RBI outsourcing and 2026 recovery rules, *"you outsource the activity, but not the risk"* [[Sources#^src-168|168]][[01 Domain and Regulation#2.4 Outsourcing rules|01 Domain and Regulation §2.4]]. A single systemic recovery failure can trigger multi-crore fines (`Bajaj Finance` ₹2.5 cr, `RBL` ₹2.27 cr) or a halt to third-party recovery (`Mahindra Finance` ban [[Research Report#^src-16|16]][[Research Report#^src-81|81]]), plus criminal liability under state statutes (`Karnataka Act 15 of 2025`, `Tamil Nadu 2025` [[Research Report#^src-14|14]][[Research Report#^src-15|15]]).
3. **Lack of honest, controlled measurement of recovery ROI:** Commercial collections vendors quote headline lifts (`Spocto X` 60% recovery boost / SMA 8%→3% [[Research Report#^src-30|30]]; `DPDzero` 22% NPA cut [[Research Report#^src-28|28]]; `Gnani.ai` 63% collection efficiency [[02 Landscape and Prior Art]]) without randomised hold-out controls [[02 Landscape and Prior Art#6. Could not verify / open items|02 Landscape and Prior Art §6]], leaving executives unable to separate genuine uplift from self-cure.
4. **Heavy enterprise deployment timelines vs urgent Jan 2027 compliance:** Legacy enterprise suites require custom multi-month CBS integrations and infrequent release cycles (e.g., Nucleus twice-yearly releases [[02 Landscape and Prior Art]]), leaving mid-tier executives exposed ahead of the 1 Jan 2027 deadline [[Research Report#9. Business and impact case|Research Report §9]].
5. **No state/city borrower-mood signal:** Executives track hard delinquency numbers (`DPD`, `PAR`) but lack aggregated borrower repayment sentiment across cities and states explaining *why* distress is rising locally (job loss, crop/climate shock, over-leveraging—e.g. `6.6%` PAR 31–180 for MFI borrowers with >3 lenders [[Sources#^src-165|165]]) [[Original-Problem-Statement]].

## 5. What they need from RecoverIQ

Requirements whose draft features in [[01 Product Brief#Features|Product Brief › Features]] name this persona: [[R12 Dashboards|R12]] · [[R17 Role Permissions|R17]] · [[R19 Sentiment View|R19]] · [[R22 Mobile-First Auditable Scalable|R22]] · [[R23 Prototype and Pilot-to-Scale|R23]] *(plus read-only audit/evidence visibility under [[R15 Audit and Compliance|R15]] and privacy enforcement under [[R16 Security and Privacy|R16]])*.

- **Glanceable multi-region executive dashboard (`F12` · `S2`):** Real-time collection rate, bucket ageing, cost per recovery (with configurable unit cost assumptions `A8` in [[01 Product Brief#Assumptions and open questions|01 Product Brief]]), agent performance, and live field activity filtered by `lender → portfolio → region → branch` (`F22`).
- **City & state sentiment choropleth (`F19` · `S9`):** Person → city → state sentiment aggregation (`R19`, [[Assumptions#AS3 Sentiment source|AS3]]) showing plain-language drivers (`n` counts and sample reasons displayed honestly, seeded from cited state priors and labelled demo data per [[04 Stress Test]] #9/#20).
- **Least-privilege oversight without PII exposure (`F16`, `F17` · `S1`, `S11`):** `EXEC` role sees portfolio metrics, leaderboard (`S10`), hash-chain audit verification (`S11`), and evidence packs (`O8`), while individual borrower unmasking remains blocked (`O9` = `✗` in [[04 API & Data Brief#Auth and roles|04 API & Data Brief]]).
- **Credible pilot-to-scale path (`F22`, `F23` · `R22`, `R23`):** Start in 1 branch (~10 agents, 4 weeks) via CSV intake (`R1`), measure cure/PTP kept against the 5% hold-out (`R14`), then expand across branches, products (`PL`, `TW`, `MFI`), and regions via configuration only [[Research Report#9. Business and impact case|Research Report §9]].

## 6. Device, language and working conditions

- **Device:** Laptop or tablet in office, boardroom, or travel settings [[02 UX Brief#Personas recap (UX traits)|02 UX Brief]].
- **Language:** English UI, standard Indian banking/NBFC metric vocabulary (`DPD`, `SMA-0/1/2`, `NPA`, `Collection Efficiency`, `Roll Rate`, `Cost-to-Collect`) [[02 UX Brief#Personas recap (UX traits)|02 UX Brief]][[Research Report#2. Domain in 60 seconds|Research Report §2]].
- **Bandwidth & workspace:** Office/executive broadband; short attention window requiring glanceable KPIs, regional drill-downs, and clean compliance status rather than operational row-level queues [[02 UX Brief#Personas recap (UX traits)|02 UX Brief]].

## 7. Quotes and evidence

- **Executive voice on digital collections impact (Central Bank of India GM, *The Tribune* / *Business Standard*, Apr 2025, vendor/press context):** *"After integrating Spocto X's AI-driven solutions, our SMA ratio dropped from 8% in 2024 to just 3% as of February 2025. This underscores the transformative potential of digital tools in reshaping debt recovery."* — Shri Sanju Mangrulkar, General Manager (Credit Monitoring & Policy), Central Bank of India [[Research Report#^src-30|30]] *(Note: press-event quote without independent controlled trial [[02 Landscape and Prior Art]].)*
- **RBI Governor oversight message (Jan 2026 NBFC CEOs meet):** RBI Governor Sanjay Malhotra urged NBFC and HFC MDs/CEOs (representing ~53% of NBFC sector assets) to maintain sound underwriting, closely monitor asset quality, and prioritise customer-centricity, fair recovery, and prompt grievance redressal [[Research Report#^src-74|74]].
- **Macro portfolio benchmarks:** SCB GNPA `1.8%` (projected `1.9%` baseline / `3.8–4.1%` adverse by Mar 2028) and NBFC GNPA `2.4%` (projected `2.8%` by Mar 2027) [[Research Report#^src-5|5]]; ICRA unsecured collection efficiency `88%` (Dec 2024 vs `92%` Mar 2024) [[Research Report#^src-18|18]]; MFI PAR 31–180 `2.1%` (Mar 2024) → `6.4%` (Dec 2024) → `1.6%` (Sep 2026) [[Research Report#^src-6|6]][[Sources#^src-165|165]].
- **Evidence gap:** Primary interviews with NBFC CROs / Heads of Collections have not yet been conducted; `"cost per recovery"` unit-cost defaults (`A8` in [[01 Product Brief#Assumptions and open questions|01 Product Brief]]) remain unvalidated assumptions.

## 8. Open questions

- [ ] Validate default unit-cost assumptions (`A8` in [[01 Product Brief#Assumptions and open questions|01 Product Brief]]) for SMS, WhatsApp, tele-calling, and field visits used in the `"cost per recovery"` dashboard metric (`R12`).
- [ ] Confirm which exact executive KPIs (`Collection Efficiency`, `Roll Rate`, `Cure Rate`, `PAR`, `Ageing`) should sit above the fold on screen `S2` (feeds [[R12 Dashboards]]).
- [ ] Confirm owner claim policy `S4` in [[Open Questions]] (showing mechanisms only vs any synthetic-data KPIs in executive views `S2` and `S9`).

## Sources

- [[Assumptions#AS3 Sentiment source|AS3]] · [[Open Questions]] (`S4`)
- [[01 Product Brief#Personas|Product Brief › Personas]] · [[02 UX Brief#Personas recap (UX traits)|UX Brief › Personas recap]] · [[04 API & Data Brief#Auth and roles|API & Data Brief › Auth and roles]] · [[04 Stress Test]]
- [[01 Domain and Regulation#3. Market size and pain numbers|01 Domain and Regulation §3]] · [[01 Domain and Regulation#4. "Why now" (2024–2026)|§4]]
- [[Research Report#9. Business and impact case|Research Report §9]] (`^src-1`, `^src-2`, `^src-5`, `^src-6`, `^src-14`–`^src-16`, `^src-18`, `^src-28`, `^src-30`, `^src-74`, `^src-81`)
- [[Sources#^src-139|139]] · [[Sources#^src-140|140]] · [[Sources#^src-165|165]] · [[Sources#^src-168|168]]
