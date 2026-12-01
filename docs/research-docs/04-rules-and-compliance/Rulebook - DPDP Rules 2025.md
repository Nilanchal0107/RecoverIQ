---
type: rulebook
status: researching
owner: AI
updated: 2026-12-01
tags: [compliance, rulebook]
---

# Rulebook - DPDP Rules 2025

> **Status: researching (drafted by AI on 2026-12-01, pending teammate review).** India's statutory data-protection regime governing borrower PII masking, encryption, 1-year processing logs, 72-hour breach reporting, erasure notices, and default-recovery exemptions. First pass: [[01 Domain and Regulation#2.5 DPDP Act 2023 + DPDP Rules 2025|01 Domain and Regulation §2.5]].

## 1. What it is

- **Issuer:** Ministry of Electronics and Information Technology (`MeitY`), Government of India [[Research Report#^src-9|9]][[Research Report#^src-10|10]].
- **Official titles & references:**
  - *The Digital Personal Data Protection Act, 2023* (`Act No. 22 of 2023`, enacted 11 Aug 2023) [[Research Report#^src-10|10]].
  - *The Digital Personal Data Protection Rules, 2025*, notified via Gazette Notification **`G.S.R. 846(E)`** on **13 November 2025** (PIB backgrounder 14/17 Nov 2025) [[Research Report#^src-9|9]][[Sources#^src-173|173]].
- **Phased commencement (`Rule 1`):**
  - **Immediate (13 Nov 2025):** `Rules 1, 2, 17–21` (definitions and Data Protection Board setup) [[01 Domain and Regulation#2.5 DPDP Act 2023 + DPDP Rules 2025|01 Domain §2.5]][[Sources#^src-173|173]].
  - **12 months (13 Nov 2026 — already active):** `Rule 4` (Consent Managers registration & framework) [[01 Domain and Regulation#2.5 DPDP Act 2023 + DPDP Rules 2025|01 Domain §2.5]][[Sources#^src-173|173]].
  - **18 months (13 May 2027):** `Rules 3, 5–16, 22, 23` — notice, security safeguards, breach reporting, retention/erasure, Data Principal rights, and cross-border/SDF duties [[01 Domain and Regulation#2.5 DPDP Act 2023 + DPDP Rules 2025|01 Domain §2.5]][[Sources#^src-173|173]].
- **Who it binds:** Every **Data Fiduciary** (the lender determining purpose and means of processing digital personal data) and **Data Processor** (vendors such as RecoverIQ acting on the fiduciary's behalf under contract) [[G7 Rules That Protect Borrowers#Data Fiduciary and Data Principal|G7]].
- **Statutory penalties (Act Schedule):** Up to **₹250 crore** for breach of security safeguards (`s.8(5)`), up to **₹200 crore** for failure to notify a personal data breach (`s.8(6)`) or children's-data violations (`s.9`), and up to **₹50 crore** for other contraventions [[01 Domain and Regulation#2.5 DPDP Act 2023 + DPDP Rules 2025|01 Domain §2.5]].
- **Official text links:** [DPDP Rules 2025 Gazette PDF](https://www.meity.gov.in/static/uploads/2025/11/53450e6e5dc0bfa85ebd78686cadad39.pdf) [[Research Report#^src-9|9]] · [DPDP Act 2023 PDF](https://www.meity.gov.in/static/uploads/2024/06/2bf1f0e9f04e6fb4f8fef35e82c42aa5.pdf) [[Research Report#^src-10|10]].

## 2. Clauses that affect us

Authoritative rule statements and exact configurable values live in [[Compliance Rules Register]]; below are the governing statutory rules and exemptions:

- **Reasonable security safeguards & 1-year log retention (`Act s.8(5)`; `Rule 6(1)`):** Requires technical safeguards including **encryption, obfuscation, masking, or virtual tokens**, strict access control, monitoring/review logs, backups, binding Data Fiduciary–Processor contracts, and retaining security logs and associated personal data for a **minimum of 1 year** (`Rule 6(1)(e)`) [[01 Domain and Regulation#2.5 DPDP Act 2023 + DPDP Rules 2025|01 Domain §2.5]][[Sources#^src-173|173]]. Directly justifies RecoverIQ's AES-GCM PII encryption + HMAC blind indexes, masked agent views, `TelephonyProvider` proxy calling, and RBAC (`R16`, `R17`). See [[Compliance Rules Register#CR-10 Masking, logs and breach reporting|CR-10]].
- **Personal data breach reporting (`Act s.8(6)`; `Rule 7`):** Requires notifying affected Data Principals *without delay* in plain language, plus notifying the Data Protection Board *without delay* initially and filing a detailed breach report **within 72 hours** of awareness [[01 Domain and Regulation#2.5 DPDP Act 2023 + DPDP Rules 2025|01 Domain §2.5]][[Sources#^src-173|173]]. See [[Compliance Rules Register#CR-10 Masking, logs and breach reporting|CR-10]].
- **General 1-year log/data retention & erasure rules (`Act s.8(7)`; `Rule 8(1)–(3)` & `Third Schedule`):**
  - **`Rule 8(3)` applies to ALL Data Fiduciaries** (verified 2026-12-01 against `G.S.R. 846(E)` summaries): personal data, traffic data, and processing logs must be retained for **at least 1 year** from the date of processing [[Sources#^src-173|173]].
  - `Rule 8(1)–(2)` & `Third Schedule` require 3-year inactivity erasure with **48 hours' advance notice** for specified large e-commerce, online-gaming, and social-media intermediaries (not banks/NBFCs directly, though RecoverIQ's retention engine supports pre-erasure notification where configured) [[01 Domain and Regulation#2.5 DPDP Act 2023 + DPDP Rules 2025|01 Domain §2.5]][[Sources#^src-173|173]].
  - `Act s.8(7)` requires erasure once consent is withdrawn or the specified purpose is no longer served, **unless retention is necessary for compliance with any law** (e.g., RBI 6-month recording rule `CR-02`, PMLA/tax record-keeping, or pending legal holds) [[01 Domain and Regulation#2.5 DPDP Act 2023 + DPDP Rules 2025|01 Domain §2.5]]. See [[Compliance Rules Register#CR-21 DPDP purpose notice, erasure and 90-day rights SLA|CR-21]].
- **Standalone notice & 90-day rights/grievance SLA (`Rule 3`, `Rule 14(3)`):** `Rule 3` mandates a clear, plain-language standalone notice itemising personal data and specified purposes with easy withdrawal; `Rule 14(3)` caps grievance redressal/rights resolution at **no more than 90 days** (`R11`, `R16`) [[01 Domain and Regulation#2.5 DPDP Act 2023 + DPDP Rules 2025|01 Domain §2.5]][[Sources#^src-173|173]]. See [[Compliance Rules Register#CR-21 DPDP purpose notice, erasure and 90-day rights SLA|CR-21]].
- **Loan-default & legal-claim exemptions (`Act s.17(1)(a), (f)`):** Exempts processing necessary for *(a)* enforcing any legal right or claim or *(f)* ascertaining financial information and assets/liabilities of a loan defaulter from Chapter II (except **`s.8(1)`** and **`s.8(5)`**), Chapter III, and `s.16`. **Crucial nuance:** **`s.8(5)` security safeguards (`Rule 6`) still apply in full** — RecoverIQ designs to full DPDP compliance anyway rather than relying on exemption defences in a pitch [[01 Domain and Regulation#2.5 DPDP Act 2023 + DPDP Rules 2025|01 Domain §2.5]].

## 3. Clauses not yet read

- **`Rule 13` (Significant Data Fiduciary obligations):** Data Protection Impact Assessments (DPIAs), annual independent data audits, and algorithmic-risk checks if a large bank/NBFC is notified as an SDF under `Act s.10`.
- **`Rule 15` (Cross-border data transfers) & `Rule 5` / `Rule 10–12` (Verifiable parental consent / State subsidies):** Cross-border restrictions under `Rule 15` reinforce RBI's stricter India-only localisation mandate (`CR-09`), but `Rules 5, 10–13, 15, 16` have not been audited line-by-line against `G.S.R. 846(E)`.
- **Data Processor DPA clauses & `OQ-10`:** Exact contractual indemnity/audit clauses expected in lender-vendor Data Processing Agreements under `Rule 6(1)(d)` and RBI Outsourcing Directions (`CR-24`).

## 4. Open questions

- [ ] Obtain legal confirmation on the interaction between `Act s.17(1)(a)/(f)` default-recovery exemptions, `Act s.8(7)` PMLA/RBI statutory overrides, and borrower erasure requests for closed/paid cases (`CR-21`).
- [ ] **Check `OQ-10` in [[Open Questions]]:** Confirm the exact DPDP + RBI Outsourcing vendor due-diligence checklist (`DPA` clauses, sub-processor disclosure for any optional cloud STT fallback, and India-only hosting guarantees per [[04 Stress Test]] #12).
- [ ] Confirm whether any RBI-regulated target buyer (`P6`) qualifies as a Significant Data Fiduciary requiring DPIA export metadata (`Rule 13`).

## Sources

- [[Research Report#^src-9|9]] · [[Research Report#^src-10|10]]
- [[Sources#^src-173|173]]
- [[01 Domain and Regulation#2.5 DPDP Act 2023 + DPDP Rules 2025|01 Domain and Regulation §2.5]]
