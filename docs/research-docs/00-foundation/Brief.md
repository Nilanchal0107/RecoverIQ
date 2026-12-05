---
type: brief
event: Quasar 5.0 2027
status: ready
created: 2026-11-09
tags: [hackathon, brief]
---

# Quasar 5.0 2027: Brief

> 📖 New to a finance term? Linked words open the [[Glossary]].

## Problem statement
Track: **FINTECH**, problem statement t-1. The text below is verbatim from [[Original-Problem-Statement]], matched against the official PDF.

<details><summary>Full problem statement (verbatim)</summary>

## DOMAIN **FINTECH** 

AI-Powered Debt Collections Platform for Banks and [[G2 Who Lends and Who Sets the Rules#NBFC (Non-Banking Financial Company)|NBFCs]] 

###### **PS DEFINITION:** 

Recover-IQ offers a single, mobile-first platform that converts [[G3 When Payments Stop#Due Date and Overdue|overdue]]-account data and field activity into actionable priorities ([[G4 Collecting the Money#Risk Score and Scorecard|Risk Scoring]]) and coordinated recovery actions (Field and Digital Channels), offering true visibility at scale

###### **SHORT DESCRIPTION:** 

- Lenders still chase overdue accounts using spreadsheet-based [[G4 Collecting the Money#Allocation|allocation]], delayed updates, limited visibility into field activity, inefficient field efforts, and poorly maintained data. These gaps result in slow recovery, high [[G6 Measuring Collections#Cost-to-Collect|cost-to-collect]], and compliance that is difficult to prove, while every [[G3 When Payments Stop#Delinquency|delinquent]] account is treated alike. 

- The RecoverIQ platform addresses these challenges through a unified, real-time approach that supports [[G4 Collecting the Money#Field Agent|field agents]], managers, and executives. By maintaining one shared case record per delinquent account, RecoverIQ ensures that an agent, a [[G4 Collecting the Money#Tele-Calling, IVR and Voice Bots|call centre]], or a digital [[G4 Collecting the Money#Nudge|nudge]] can act on a case from any channel, and the case belongs to the [[G1 Money and Loans#Portfolio|portfolio]], not to a device or an agent. 

###### **RecoverIQ integrates three core functional pillars:** 

- Risk-Based Prioritisation & [[G4 Collecting the Money#Channel Decision|Channel Decision]]: Scores each overdue account, ranks the work queue by priority, and sends high-risk cases to skilled field agents and lower-risk cases to automated digital [[G4 Collecting the Money#Self-Cure|self-cure]]. 

- Field Enablement & Digital Self-Cure: Equips agents with a mobile-first worklist and case history, while SMS, WhatsApp, and email nudges with secure [[G5 Paying Back#Payment Link|payment links]] resolve lower-risk cases without a visit. 

- Manager & Executive Visibility: Gives managers and executives one live view of recovery, with promise-to-pay tracking, [[G4 Collecting the Money#Escalation|escalation]], and a complete [[G7 Rules That Protect Borrowers#Audit Trail and Evidence Pack|audit trail]]. 

By unifying case data, field activity, digital engagement, and [[G5 Paying Back#Payment Confirmation|payment confirmation]], RecoverIQ converts fragmented collections inputs into actionable intelligence, enabling evidence-based decisions and scalable, auditable recovery. 

###### **BUSINESS REQUIREMENT:** 



The business requirements for RecoverIQ must emphasize the combined value of integrating risk-based prioritisation, field and digital recovery, and manager-level visibility into one auditable system. The solution must be mobile-first, auditable, compliance-aware, and scalable from a branch [[G8 Business and Market Words#Pilot and Rollout|pilot]] to a multi-region, multi-portfolio rollout. An AI-driven approach is encouraged, but rule-based logic is equally acceptable. 

###### **CORE FEATURES:** 

- Case Intake: The platform must load overdue accounts, including how long each has been overdue, into the system and create exactly one case per account without duplicates. 

- Risk Scoring: The system must calculate a dynamic score for every case, with reasons, using rulebased logic or AI, and rank the work queue by priority. 

- Channel Decision: The system must route high-risk cases to a field agent and low-risk cases to the digital self-cure track. 

- Allocation: The system must assign cases to agents based on agent proximity, performance, and risk, with support for reassignment and workload balancing. 

###### **Field & Digital Engagement** 

- Agent Mobile App: The application must give agents a prioritised worklist, full case history, and call and visit logs, with safe offline synchronisation for weak connectivity. 

- Digital Nudges: The platform must send SMS, WhatsApp, and email nudges with secure payment links while enforcing [[G7 Rules That Protect Borrowers#Frequency Cap|frequency caps]] and [[G7 Rules That Protect Borrowers#Contact Window|quiet hours]]. 

- Payments: The system must support on-the-spot payment capture or payment links and mark a case as paid only after confirmation from the [[G5 Paying Back#Payment Gateway|payment gateway]], preventing [[G5 Paying Back#Double Posting and Idempotency|duplicate posting]]. Promise-to-Pay + Escalation: The system must track every [[G4 Collecting the Money#PTP (Promise to Pay)|promise to pay]], automatically flag broken promises with the next action or manager escalation, and route [[G4 Collecting the Money#Dispute|disputes]] to the appropriate owner. 

###### **Visibility, Motivation & Learning** 

- Dashboards: The system must provide role-restricted dashboards showing [[G6 Measuring Collections#Collection Efficiency|collection rate]], [[G3 When Payments Stop#Ageing|ageing]], cost per recovery, [[G6 Measuring Collections#Agent Performance and Fair Leaderboards|agent performance]], and live field activity. 

- Agent Motivation: The platform must offer a leaderboard and progress view for agents, with no fabricated rankings. 

- Learning Loop: The system must feed outcomes back into risk scores and [[G4 Collecting the Money#Next-Best Action|next-best actions]] while remaining explainable and subject to manager review. 

###### **Compliance, Security & Audit** 

- Compliance + Audit: The platform must log every action and enforce contact-time and [[G7 Rules That Protect Borrowers#Fair Practices Code|fairpractice]] rules. 

- Security + Privacy: The platform must apply least-privilege role-based access, encryption, [[G7 Rules That Protect Borrowers#Data Masking|masked]] customer data, and a data-retention policy. 

###### **Streamlined Recovery Execution** 

The application must maintain a single shared case record that both agents and managers can retrieve from separate sessions, with consistent status across agent, manager, and executive views. A case must never be shown as paid or closed until the payment system confirms the transaction. 

###### **EXPECTED OUTCOME:** 



A working, demonstrable prototype of a mobile-first recovery application that gives lenders, managers and field agents one trustworthy, auditable view of every overdue account, and shows how overdue cases can be prioritised, acted on and tracked from start to resolution. Teams should show a credible path from a small pilot to large-scale rollout, and how the solution builds trust, accountability and compliance into every step of the recovery process. One case. One trail. Full visibility. 

###### **PS :- FINTECH ESSENTIAL REQUIREMENTS** 



|**Essential**<br>**Requirements**|**Description**|
|---|---|
|**Case Intake**|Overdue accounts loaded into the system; exactly one case per<br>account, no duplicates.|
|**Risk Scoring**|Every case gets a score with reasons, using rule-based logic or AI,<br>and the queue is ranked by priority.|
|**Channel Decision**|High-risk cases go to field agents; low-risk cases go to the digital<br>self-care track.|
|**Case Allocation**|Cases allocated to agents by pin code and [[G3 When Payments Stop#DPD (Days Past Due)\|DPD]] (days past due) [[G3 When Payments Stop#Bucket\|bucket]], with reassignment and workload balance.|
|**Agent Mobile App**|Mobile-first app with a prioritised worklist, full case history, and a<br>call and visit log.|
|**Visit & Location Tracking**|Each visit is stamped with time and GPS location at check-in, so managers can verify field activity.|
|**Digital Nudges**|SMS, WhatsApp and email reminders with secure payment links,<br>plus frequency caps and quiet hours.|
|**Payment Collection**|On-spot capture or secure payment link, with an instant digital [[G5 Paying Back#Receipt\|receipt]] to the borrower.|
|**Payment Confirmation**<br>|A case is marked paid only after the gateway confirms, with no double posting.|
|**Promise-to-Pay & Escalation**|Every promise tracked; a broken promise auto-flags the next action or the manager, and overdue promises are routed.|
|**Manager &**<br>**Executive Dashboards**|Live view of collection rate, ageing, cost per recovery, agent performance and field activity|
|**Offline Capability**|Works with weak connectivity; data is cached and syncs safely<br>when the signal returns.|
|**Simple**<br>**Permissions**|Role-based views (Agent vs Level-2 Manager vs Level-1 Manager vs<br>Executive) with masked customer data to prevent unauthorised<br>access.|
|**Audit &**<br>**Compliance**|Every action logged, with contact-time and fair-practice rulesenforced.|
|**Default**<br>**Classification**|A borrower with more amount of missed [[G1 Money and Loans#EMI (Equated Monthly Instalment)\|EMIs]] is flagged as a<br>default, and the rule is configurable.|
|**City & State Sentiment View**|Sentiment is aggregated by city and by state as well the<br>individual person, showing whether the full state’s repayment mood is positive or negative.|
|**Borrower Note**<br>**Capture**|The agent records the borrower’s actual statement (reason for non-payment, promised date, circumstances) in the borrower’s<br>own words, by typing or by voice. Speech-to-text works in<br>multiple local languages, and the note is saved to the case<br>with a time stamp.|


</details>

**One-line restatement:** Banks and NBFCs chase overdue loans with spreadsheets and have little visibility into field work. Build a mobile-first, auditable platform where each overdue account becomes one case. Each case is scored by risk and routed to a field agent or a digital nudge. The payment is confirmed through the gateway, and managers and executives watch it all live.

**Possible misreadings:**
- **Allocation basis:** Core Features says "agent proximity, performance, and risk"; the Essentials table says "pin code and DPD (days past due) bucket". Reading A: these are two alternatives. Reading B: both apply (pin code and DPD as hard filters, then proximity, performance and risk as the ranking). Reading B satisfies both.
- **Roles:** "Level-2 Manager vs Level-1 Manager" does not say which level is more senior.
- **Sentiment source:** the problem statement doesn't say what data the city and state sentiment is computed from. Reading A: borrower notes and agent call notes. Reading B: replies to digital nudges as well.
- **Live vs simulated channels:** it's unclear whether SMS, WhatsApp, email and the payment gateway must be live or whether [[G5 Paying Back#Test Mode and Sandbox|sandbox]]/test modes are enough for the prototype.
- **Promise-to-pay routing:** Core Features says "route disputes to the appropriate owner"; the Essentials table says "overdue promises are routed". These may be two different flows.
- "self-care" in the Essentials table is a typo for "self-cure".

## Scope (confirmed by owner, 2026-11-09)
**Mode:** Prescribed. Owner: "R1-R24 lock all the features." The problem statement lists every feature with "must". AI is "encouraged, but rule-based logic is equally acceptable" (Business Requirement).

| ID | Requirement | Type | Source quote |
|---|---|---|---|
| R1 | Case intake | must | "load overdue accounts, including how long each has been overdue … create exactly one case per account without duplicates" (Core) |
| R2 | Risk scoring and ranked queue | must | "calculate a dynamic score for every case, with reasons, using rulebased logic or AI, and rank the work queue by priority" (Core) |
| R3 | Channel decision | must | "route high-risk cases to a field agent and low-risk cases to the digital self-cure track" (Core) |
| R4 | Allocation | must | "assign cases to agents based on agent proximity, performance, and risk, with support for reassignment and workload balancing" (Core) + "allocated to agents by pin code and DPD (days past due) bucket" (Essentials) |
| R5 | Agent mobile app | must | "prioritised worklist, full case history, and call and visit logs" (Core) |
| R6 | Visit and location tracking | must | "Each visit is stamped with time and GPS location at check-in" (Essentials) |
| R7 | Offline capability | must | "safe offline synchronisation for weak connectivity" (Core); "data is cached and syncs safely when the signal returns" (Essentials) |
| R8 | Digital nudges | must | "SMS, WhatsApp, and email nudges with secure payment links while enforcing frequency caps and quiet hours" (Core) |
| R9 | Payment collection and receipt | must | "on-the-spot payment capture or payment links" (Core); "instant digital receipt to the borrower" (Essentials) |
| R10 | Gateway-confirmed payment, no double posting | must | "mark a case as paid only after confirmation from the payment gateway, preventing duplicate posting" (Core) |
| R11 | Promise-to-pay and escalation | must | "track every promise to pay, automatically flag broken promises with the next action or manager escalation, and route disputes to the appropriate owner" (Core) |
| R12 | Manager and executive dashboards | must | "role-restricted dashboards showing collection rate, ageing, cost per recovery, agent performance, and live field activity" (Core) |
| R13 | Agent leaderboard and progress view | must | "leaderboard and progress view for agents, with no fabricated rankings" (Core) |
| R14 | Learning loop | must | "feed outcomes back into risk scores and next-best actions while remaining explainable and subject to manager review" (Core) |
| R15 | Audit and compliance | must | "log every action and enforce contact-time and fairpractice rules" (Core) |
| R16 | Security and privacy | must | "least-privilege role-based access, encryption, masked customer data, and a data-retention policy" (Core) |
| R17 | Four-role permissions | must | "Agent vs Level-2 Manager vs Level-1 Manager vs Executive" (Essentials) |
| R18 | [[G3 When Payments Stop#Default and Default Classification\|Default classification]] | must | "A borrower with more amount of missed EMIs is flagged as a default, and the rule is configurable" (Essentials) |
| R19 | City and state sentiment view | must | "Sentiment is aggregated by city and by state as well the individual person" (Essentials) |
| R20 | Multilingual borrower note capture | must | "by typing or by voice. Speech-to-text works in multiple local languages … saved to the case with a time stamp" (Essentials) |
| R21 | One shared case record with consistent status | must | "single shared case record that both agents and managers can retrieve from separate sessions, with consistent status" (Streamlined Recovery) |
| R22 | Mobile-first, auditable, scalable | must | "mobile-first, auditable, compliance-aware, and scalable from a branch pilot to a multi-region, multi-portfolio rollout" (Business Req.) |
| R23 | Working prototype and pilot-to-scale path | must | "A working, demonstrable prototype … Teams should show a credible path from a small pilot to large-scale rollout" (Expected Outcome) |
| R24 | AI-driven approach | bonus | "An AI-driven approach is encouraged, but rule-based logic is equally acceptable" (Business Req.) |

**Open space for AI ideation:** how to implement each requirement (scoring model, allocation algorithm, offline-sync design, sentiment method), the UX, the tech stack, differentiators on top of the requirements, and the pilot-to-scale story.

**Fit check: at risk, mitigated by the owner's plan.** Owner: "we will need to build all the 23 features ready before the presentation round." Build window by the owner's plan: about 9 Nov 2026 to Round 1 (presentations 1–10 Jan 2027; deck due 30 Dec), roughly 7 weeks, then the 36-hour finals on 23–24 Jan. The heaviest items are offline sync (R7), multilingual speech-to-text (R20), live messaging channels (R8) and gateway webhooks (R10). All 23 must ship. Ordering and depth go to /hackathon-research (MVP plan).

## Working assumptions (delegated by owner)
The owner said: "All points are unclear, so make the assumptions which can give us the upper edge compare to our competitors." So these readings are chosen to satisfy **both** readings where possible (a superset), so no judge can mark a requirement as missed. Each one is also logged in [[Decision Log]] and listed in Flags as a question to send the organisers.

| # | Ambiguity | Assumption taken | Why it gives an edge |
|---|---|---|---|
| AS1 | Allocation basis | Both: pin code and DPD bucket are hard eligibility filters, then candidates are ranked by proximity, performance and risk, with reassignment and workload caps | Meets both the Core and Essentials wording |
| AS2 | L1 vs L2 manager seniority | Seniority rises in the table's order: Agent < **L2 Manager** (branch/team, supervises agents) < **L1 Manager** (regional, escalation target) < Executive. Role hierarchy is configurable | Follows the problem statement's own ordering; configurability covers the opposite reading |
| AS3 | Sentiment source | Every borrower signal: agent-captured borrower notes (R20, text/voice), call and visit outcomes, nudge replies, and [[G6 Measuring Collections#PTP Kept Rate\|PTP kept]]/broken. Aggregated per person → city → state, with the drivers shown | Richer and explainable; ties R19 to R20 and R14 |
| AS4 | Live vs simulated channels and payments | **Live wherever a free tier exists**: payment gateway in test mode with real webhooks, real email, WhatsApp Cloud API test number, SMS via an Android phone used as a gateway, with a simulator fallback for each. All test/sandbox use is labelled honestly in the demo | A real end-to-end loop beats mocks; ₹0 budget kept |
| AS5 | Promise-to-pay routing | Two flows: broken or overdue PTP → next action or escalation to the manager; dispute → routed to the dispute owner (configurable) | Covers both wordings |
| AS6 | Data | Synthetic but realistic overdue-account dataset (Indian pin codes, DPD buckets, EMIs), clearly labelled synthetic; no real customer data | Avoids privacy/IP issues (T&C 06) |

The tools named in AS4 are candidates only. `/hackathon-research` picks and verifies the actual tools.

## Event
| Field | Value | Source |
|---|---|---|
| Organiser & their goal | VPPCOE & VA, Mumbai (engineering college). Goal *(assumption)*: reputation and student outreach; no hiring or product-adoption angle is stated | [[Rules]] |
| Stage & deliverable | **Now: Round 1, idea PPT on the official template** (submissions 1–30 Dec 2026; shortlisted teams present 1–10 Jan 2027). Finals (23–24 Jan 2027): "final submissions, live demos, judging"; final deliverable format not published | [[Rules]] §Timeline, T&C 02 |
| Timeline | Register by 25 Dec (hero says 31 Dec) · PPT closes 30 Dec · results 11 Jan · 36-hour build 23–24 Jan 2027 | [[Rules]] |
| Format / pitch length | Offline *(inferred)* at VPPCOE campus, Sion, Mumbai. Pitch and Q&A length not published | [[Rules]] |
| Constraints | Team of 2–4 · original work, third-party resources acknowledged · permission needed to use third-party code, datasets and APIs · no stated rule on pre-existing code or tech stack | T&C 01, 03, 06 |

## Judging criteria
| Criterion | Weight | Notes |
|---|---|---|
| Innovation | not published | T&C 04 |
| Problem understanding | not published | |
| Technical feasibility | not published | |
| Implementation | not published | likely mostly a finals criterion |
| Potential impact | not published | |
| Presentation quality | not published | |

Weights are not published, so the fallback is equal weights, informed by [[Judge Lens]] defaults.

## Sponsors & prize tracks
| Sponsor | What they sell / their tech | Track & prize | First-pass fit with this PS |
|---|---|---|---|
| none named | n/a | ₹30,000 per problem statement (₹1,50,000 pool across 5); unclear whether this is per track or per winner | No sponsor fit to assess. Natural tech fits *(not sponsors)*: payment-gateway sandboxes (Razorpay/Cashfree test mode), [[G7 Rules That Protect Borrowers#WhatsApp Business Policy\|WhatsApp]] Business API, India-language speech-to-text (Bhashini / AI4Bharat) |

## Team (this event)
Owner = **Nilanchal Jena** (owner: "Nilanchal is mine github id"). Team of 3, within the 2–4 limit (T&C 01). The skills below come from public GitHub repos; the owner did not correct them. Stack preference was not given, so `/hackathon-research` proposes a stack for the owner to approve.

| Member | Skills (inferred from GitHub) | Stack preference |
|---|---|---|
| Jamil ([Viverun](https://github.com/Viverun)) | Python, ML/DL (graph autoencoder anomaly detection, fraud-detection notebook), agentic/computer-use tooling, data pipelines, TypeScript, n8n, learning Kubernetes | ? |
| **Nilanchal Jena (owner)** ([Nilanchal0107](https://github.com/Nilanchal0107)) | Full-stack: Java Spring Boot + JPA + MySQL, React, TypeScript, Python; stated interest in fintech | ? |
| Mahipal Singh Solanki ([Mahi-singh-solanki](https://github.com/Mahi-singh-solanki)) | TypeScript, JavaScript, Java Spring Boot, microservices, Docker/Jenkins, Python RAG, basic CNN | ? |

Hardware/access: Android phones; "decent laptops with 3050 gpu" [owner] (the chosen stack no longer uses the GPU: AI runs on CPU, [[Decision Log]] 2026-12-04) · Budget/credits: **₹0**: "zero budget, we will use open-source and free tech only, we have student id" (student packs such as GitHub Student Developer Pack are usable) [owner] · Domain familiarity: **none**: "We don't have domain expertise but will start from scratch" [owner] → research must write a full domain primer (rule 5)

## Owner's goal & preferences
Goal: **win the fintech track** [owner] · Ideas in mind: none ("No Pre Ideas") [owner] · Avoid: nothing stated · Report style: **narrative** [owner]

## Flags
- **Owner plan vs event format (needs an organiser check):** the owner plans to build all 23 features *before* Round 1. The site frames 23 Jan as "The build begins … the clock starts", and the T&C say nothing about pre-existing code. If the finals require code to be written during the 36 hours, a pre-built app could be disqualified or penalised. Recommendation, not a change: ask the organisers (Q6 below) before the deck is submitted. Meanwhile keep a clean public commit history, and be ready to demo the pre-built prototype openly as Round 1 work. The owner's plan stands unless the owner decides otherwise.
- **Contradiction:** registration closes 25 Dec 2026 (timeline) vs "Closes 31 December 2026" (hero). Register before 25 Dec.
- **Contradiction:** allocation by "proximity, performance, and risk" (Core) vs "pin code and DPD bucket" (Essentials).
- **Hidden constraint:** "fair-practice rules" and "contact-time" likely refer to [[G2 Who Lends and Who Sets the Rules#RBI (Reserve Bank of India)|RBI]]'s recovery-agent norms; to verify in research.
- **Hidden constraint:** T&C 06 requires permission to use third-party APIs and datasets. Check that sandbox APIs and synthetic data are acceptable.
- Unstop page could not be fetched; it may hold round details or the PPT template.
- **Open questions for organisers** (quasar@pvppcoe.ac.in or Instagram):
  1. Is ₹30,000 per track for the 1st place only, or split?
  2. Are there judging weights, and what format will the finals submission take?
  3. Where is the official PPT template?
  4. Are sandbox or mock SMS, WhatsApp and payment integrations acceptable? (assumption AS4 used meanwhile)
  5. Which manager level is senior, L1 or L2? (AS2 used meanwhile)
  6. **Can a prototype built before the event be used and extended at the finals?** (most important)
  8. Is allocation by pin code and DPD or by proximity, performance and risk? (AS1) What data should sentiment use? (AS3)
  7. Is the event offline only?

## Readiness
- [x] A1 problem statement · [x] A2 judging criteria (weights not published) · [x] A3 stage · [x] A4 timeline · [x] A5 team (owner identified; skills from GitHub, not corrected) · [x] A6 confirmed by owner (R1–R24 locked)
- Partial B fields: stack preference, organiser answers to Q1–Q8.
- Verdict: **READY for /hackathon-research**
