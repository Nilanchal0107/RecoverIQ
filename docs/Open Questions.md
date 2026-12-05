---
type: register
updated: 2026-12-05
tags: [register, questions]
---

# Open Questions

Everything unanswered that affects more than one note. Questions about a single requirement stay in that requirement's own "Open questions" section. When a question is answered, write the answer in the last column, record any decision in [[Decision Log]], and update the notes it affects.

## For the organisers

Copied from [[Brief#Flags|Brief › Flags]] on 2026-11-13. Contact details are in [[Rules#Contacts|Rules › Contacts]].

| ID  | Question                                                                                                  | Related                                                                               | Status | Answer                                                                                                         |
| --- | --------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------- | ------ | -------------------------------------------------------------------------------------------------------------- |
| Q1  | Is ₹30,000 per track for first place only, or split?                                                      |                                                                                       | close  | first place only                                                                                               |
| Q2  | Are there judging weights, and what format will the finals submission take?                               | [[Pitch Index]]                                                                       | open   |                                                                                                                |
| Q3  | Where is the official PPT template?                                                                       | [[Pitch Index]] · [[Rulebook - Hackathon Rules]]                                      | close  | https://quasar-vppcoe.vercel.app/api/assets/quasar/templates/quasar-5-0-idea-submission-template-ab39fd11.pptx |
| Q4  | Are sandbox or mock SMS, WhatsApp and payment integrations acceptable?                                    | [[Assumptions#AS4 Live versus simulated channels\|AS4]]                               | open   |                                                                                                                |
| Q5  | Which manager level is senior, L1 or L2?                                                                  | [[Assumptions#AS2 Manager seniority\|AS2]]                                            | open   |                                                                                                                |
| Q6  | Can a prototype built before the event be used and extended at the finals? (most important)               | [[R23 Prototype and Pilot-to-Scale]] · [[Rulebook - Hackathon Rules]]                 | open   |                                                                                                                |
| Q7  | Is the event offline only?                                                                                | [[Rulebook - Hackathon Rules]]                                                        | open   | Vybe Driven / Unstop listings state Round 0 (PPT) & Round 1 (presentations) are online, while the 36 h finale (23–24 Jan 2027) is offline at VPPCOE [[Sources#^src-178\|178]] (confirm in portal) |
| Q8  | Is allocation by pin code and DPD, or by proximity, performance and risk? What data should sentiment use? | [[Assumptions#AS1 Allocation basis\|AS1]] · [[Assumptions#AS3 Sentiment source\|AS3]] | open   |                                                                                                                |

## For the owner

Copied from [[Research Report#11. Go/No-Go and open questions|Research Report §11]] on 2026-11-13.

| ID | Decision needed | Related | Status | Answer |
|---|---|---|---|---|
| S1 | Send Q6 to the organisers, then choose the finals plan (a) or (b) | [[R23 Prototype and Pilot-to-Scale]] | open | |
| S2 | Confirm the telephony bridge as how call recording and masked calling are met | [[R15 Audit and Compliance]] | closed | Confirmed 2026-12-04 ([[Decision Log]]) |
| S3 | Confirm the re-baselined schedule: a minimal version of every requirement by 7 Dec, depth afterwards | | closed | Confirmed 2026-12-04; prototype by 21 Dec ([[Decision Log]]) |
| S4 | Confirm the claim policy: show mechanisms, not results, from synthetic data | [[R14 Learning Loop]] · [[R19 Sentiment View]] | closed | Confirmed 2026-12-04 ([[Decision Log]]) |

## Research questions

Facts the frozen research marked as unverified.

| ID | Question | Related | Status | Answer |
|---|---|---|---|---|
| OQ-01 | Do the Kaggle L&T and Home Credit dataset licences allow our use? | [[Integration - Risk Model Training Data]] | open | Kaggle pages render only with JavaScript; licence wording not readable on 2026-12-05. A teammate must copy it from the Rules tab while logged in |
| OQ-02 | Is IndicConformer fast enough on a laptop CPU, and is the int8 community repack trustworthy? | [[Integration - Speech-to-Text]] | open | No CPU figure published for IndicConformer; benchmark method proposed in [[Integration - Speech-to-Text#9. Open questions]] (2026-12-05) |
| OQ-03 | What per-agent price range is realistic? | [[Pitch Index]] | open | |
| OQ-04 | Can we reach a pilot lender through a college or alumni network? | [[P6 Lender as Buyer]] | open | |
| OQ-05 | Is the cash-limit section still 269ST under the Income-tax Act 2025? | [[R09 Payment Collection and Receipt]] · [[Compliance Rules Register#CR-19 Statutory cash-receipt limit\|CR-19]] | open | Secondary sources indicate **Section 186** (penalty **Section 451**) replaces s.269ST/271DA effective 1 Apr 2026 (`s.186(2)` exempts banks/co-ops, not NBFCs) [[Sources#^src-175\|175]]; confirm against official Gazette PDF |
| OQ-06 | What do 3–5 field agents, 2–3 branch managers, 1–2 compliance managers and one buyer say about visit counts, handsets, span of control, approval workflows, multi-loan reminders and price? | [[P1 Field Recovery Agent]] · [[P2 Level-2 Manager]] · [[P3 Level-1 Manager]] · [[P5 Borrower]] · [[USP Statement]] · [[Field App Review Themes]] · [[Manual Spreadsheets and WhatsApp]] | open | |
| OQ-07 | Did RBI's Aug 2026 NBFC amendments align microfinance calling hours (09:00–18:00) with the general 08:00–19:00 window? | [[P3 Level-1 Manager]] · [[Compliance Rules Register#CR-01 Contact window\|CR-01]] · [[Rulebook - RBI Recovery Agent Directions 2026]] | open | |
| OQ-08 | What are the canonical `rbi.org.in` and `pib.gov.in` URLs for sources 167–171? | [[Sources]] · [[P3 Level-1 Manager]] · [[P6 Lender as Buyer]] · [[USP Statement]] · [[Rulebook - Fair Practices Code]] | open | Verified circular IDs `DOR.ORG.REC.No.90/21-04-158/2025-26` (`171`), `282` (`363`), and `DOR.MCS.REC.No.89/01-01-032/2025-26` (`170`); raw `rbi.org.in`/`pib.gov.in` URLs still needed |
| OQ-09 | What unit costs (SMS, WhatsApp, tele-call, field visit) should the "cost per recovery" metric default to? | [[P2 Level-2 Manager]] · [[P4 Executive]] · [[R12 Dashboards]] · [[Rulebook - WhatsApp Business Messaging Policy]] · [[Rulebook - TRAI SMS and DLT Rules]] | open | Wave 4 (2026-12-05): [[R12 Dashboards\|R12]]-BR1 makes unit costs a per-lender setting with no default until this is answered; decided 2026-12-06: demo values from published list prices, field visit unsourced |
| OQ-10 | What does a lender's vendor due-diligence pack under RBI outsourcing rules and DPDP require (data-flow diagram, exit export, sub-processors, India hosting)? | [[P6 Lender as Buyer]] · [[R22 Mobile-First Auditable Scalable]] · [[R23 Prototype and Pilot-to-Scale]] · [[Compliance Rules Register#CR-24 RBI outsourcing due-diligence and exit portability\|CR-24]] | open | Draft pack contents in [[R16 Security and Privacy\|R16]]-BR6 (wave 3, 2026-12-05); the RBI outsourcing text is still unread |
| OQ-11 | Where does Meta draw the line between banned "debt collection" and allowed utility EMI reminders on WhatsApp for NBFCs? | [[Channel Vendors]] · [[Compliance Rules Register#CR-12 WhatsApp debt-collection ban\|CR-12]] · [[R08 Digital Nudges]] · [[Rulebook - WhatsApp Business Messaging Policy]] | open | Policy updated 2026-09-23 lists "debt collection" under §4 Prohibited Organizations [[Sources#^src-195\|195]]; no line drawn for utility reminders (2026-12-05); Meta's template rules call a payment reminder utility only if non-promotional and user-specific, and list `PAYMENT_DUE_REMINDER` as a utility use case [[Sources#^src-215\|215]]; the ban still names the category, so the line stays undrawn (wave 4); decided 2026-12-06: WhatsApp switch off by default until answered ([[R08 Digital Nudges\|R8]]-BR1) |
| OQ-12 | Are the Hindi and Marathi UI strings and borrower templates correct, checked by native speakers? | [[P1 Field Recovery Agent]] · [[P5 Borrower]] · [[R05 Agent Mobile App]] | open | |
| OQ-13 | Do post-disbursal collections platforms used for offline-originated loans trigger `LSP`/`DLA` CIMS reporting under Digital Lending Directions 2025 `para 17`? | [[Rulebook - RBI Digital Lending Directions 2025]] · [[Compliance Rules Register#CR-20 Digital-lending pre-contact agent disclosure and data minimisation\|CR-20]] | open | |
| OQ-14 | What are the exact Fair Practices Code paragraph numbers in Commercial Banks RBC Directions 2025 (`RBI/DOR/2025-26/170`) matching NBFC `paras 10, 20, 30, 92, 95–99`? | [[Rulebook - Fair Practices Code]] · [[Compliance Rules Register#CR-15 Vernacular borrower communication\|CR-15]]–[[Compliance Rules Register#CR-17 Agent ID, authorisation and customer confidentiality\|CR-17]] | open | |
| OQ-15 | What auto-dialer silent-call caps and financial disincentive tiers are specified in the OCR text of TRAI `PR 11/2025` (`Regulation_12022025.pdf`)? | [[Rulebook - TRAI SMS and DLT Rules]] · [[Compliance Rules Register#CR-22 TRAI 1600-series BFSI calling and UCC enforcement\|CR-22]] | open | |
| OQ-16 | Which candidate regulatory additions in [[Feature Catalogue]] (`CR-13` 7-day published agency list, `CR-14` MFI designated-place miss gate, `CR-18` state coercive overlays) are required in v1 vs later rollout? | [[Feature Catalogue]] · [[R04 Allocation\|R4]] · [[R06 Visit and Location Tracking\|R6]] · [[R08 Digital Nudges\|R8]] · [[R15 Audit and Compliance\|R15]] · [[R22 Mobile-First Auditable Scalable\|R22]] | answered | Decided 2026-12-05 ([[Decision Log]]): CR-14 as a hard gate, CR-13 as agency table + CSV + 7-day reminder, CR-18 as state tag + warning ([[R15 Audit and Compliance\|R15]]-BR6, R15-BR10). For R8, decided 2026-12-06: CR-20 disclosure automatic as `AGENT_ASSIGNED`, CR-18 as tag + warning, nudges not blocked by state ([[R08 Digital Nudges\|R8]]-BR7) |
| OQ-17 | How is on-device SQLite cached PII encrypted, where are mobile keys held, and how are lost agent devices remotely revoked? | [[R05 Agent Mobile App\|R5]] · [[R07 Offline Capability\|R7]] · [[R16 Security and Privacy\|R16]] · [[R17 Role Permissions\|R17]] | answered | Decided 2026-12-05 ([[Decision Log]], wave 3): SQLCipher database, key in the Android Keystore via SecureStore, not biometric-bound; a revoked device wipes its database and key on next contact ([[R07 Offline Capability\|R7]]-BR4); R7 added to CR-01, CR-03, CR-10 (R07-BR10) |
| OQ-18 | How does RBI count DPD (day-end processing of the due date) and when may an NPA account be upgraded to standard? Source: IRACP clarification circular of 12 Nov 2021 or the current IRACP Master Direction | [[R01 Case Intake\|R1]] · [[R18 Default Classification\|R18]] | answered | Circular `RBI/2021-2022/125` (12 Nov 2021) read on 2026-12-05 [[Sources#^src-214\|214]]: overdue from the day-end of the due date (so the due date is day 1), NPA upgraded only when all arrears are paid. Decided 2026-12-06 in [[R18 Default Classification\|R18]]-BR1–BR3 (and R01-BR4 on 2026-12-05). Still to check: the NBFC-specific NPA norm the circular's footnote points to |

New research questions take the next free `OQ-` number.
