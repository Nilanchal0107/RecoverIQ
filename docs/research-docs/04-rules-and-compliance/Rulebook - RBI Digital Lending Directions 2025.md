---
type: rulebook
status: researching
owner: AI
updated: 2026-12-01
tags: [compliance, rulebook]
---

# Rulebook - RBI Digital Lending Directions 2025

> **Status: researching (drafted by AI on 2026-12-01, pending teammate review).** RBI's master framework for digital lending, direct RE fund flows, India data residency, pre-contact agent notice, and LSP/DLA data limits. First pass: [[01 Domain and Regulation#2.3 RBI Digital Lending Directions, 2025|01 Domain and Regulation §2.3]].

## 1. What it is

- **Issuer:** Reserve Bank of India (RBI), Department of Regulation [[Research Report#^src-8|8]].
- **Official title & reference:** *Reserve Bank of India (Digital Lending) Directions, 2025*, `RBI/2025-26/36` (`DOR.STR.REC.19/21.07.001/2025-26`), issued **8 May 2025** [[Research Report#^src-8|8]]. Consolidated and superseded the 2022 Digital Lending Guidelines, 2023 Default Loss Guarantee (DLG) Guidelines, and 2024 Key Fact Statement (KFS) digital-lending rules, and remained a standalone Master Direction alongside the November 2025 RBC and Outsourcing consolidations [[Sources#^src-171|171]].
- **Effective dates:**
  - **8 May 2025:** General provisions (due diligence, fund flow, disclosures, data privacy/localisation) [[Research Report#^src-8|8]].
  - **15 June 2025:** Mandatory CIMS/PRAVAAH reporting of Digital Lending Apps (`DLAs`) for RBI's public directory (`para 17`) [[01 Domain and Regulation#2.3 RBI Digital Lending Directions, 2025|01 Domain §2.3]].
  - **1 November 2025:** Multi-lender `RE–LSP` loan-aggregation transparency rules (`para 6`) [[01 Domain and Regulation#2.3 RBI Digital Lending Directions, 2025|01 Domain §2.3]].
- **Who it binds:** All Regulated Entities (`REs`) — Commercial Banks, Co-operative Banks, NBFCs (including HFCs), and AIFIs — engaging in digital lending directly or through Lending Service Providers (`LSPs`) and Digital Lending Apps (`DLAs`) [[01 Domain and Regulation#2.3 RBI Digital Lending Directions, 2025|01 Domain §2.3]].
- **Official text link:** [RBI Digital Lending Directions 2025 (`Id=12848`)](https://www.rbi.org.in/scripts/NotificationUser.aspx?Id=12848) [[Research Report#^src-8|8]].

## 2. Clauses that affect us

Authoritative rule statements and exact configurable values live in [[Compliance Rules Register]]; below are the clauses binding RecoverIQ's architecture, payments, hosting, and app permissions:

- **Direct repayment into RE's bank account (`para 9(ii), 9(iii)`):** All loan servicing and repayments must execute directly from the borrower into the RE's own bank account, with fund flows never controlled directly or indirectly by an LSP or third party (and LSP fees paid directly by the RE, never netted from borrower flows) [[01 Domain and Regulation#2.3 RBI Digital Lending Directions, 2025|01 Domain §2.3]]. See [[Compliance Rules Register#CR-08 Repayment direct to the lender|CR-08]].
- **India data storage & 24 h repatriation rule (`para 13(iv)`):** All borrower/loan data must be stored **only on servers located within India**. If any data is processed outside India, it must be deleted from overseas servers and brought back to India **within 24 hours of processing** [[01 Domain and Regulation#2.3 RBI Digital Lending Directions, 2025|01 Domain §2.3]] *(verified against RBI search summaries 2026-12-01; shapes [[04 Stress Test]] #12 on keeping production AI/STT inside Indian infrastructure rather than overseas tunnels/APIs)*. See [[Compliance Rules Register#CR-09 Data stored in India|CR-09]].
- **Pre-contact recovery agent disclosure on default (`para 8(v)`) & LSP recovery guidance (`para 5(v)`):** REs must communicate recovery-agent details to the borrower via email/SMS **before** the recovery agent contacts the borrower upon default (extending the 2022 sanction-time rule to the point of default), and must impart required compliance guidance to any LSP acting as a recovery agent (`para 5(v)`) [[01 Domain and Regulation#2.3 RBI Digital Lending Directions, 2025|01 Domain §2.3]]. See [[Compliance Rules Register#CR-20 Digital-lending pre-contact agent disclosure and data minimisation|CR-20]] *(works alongside [[Compliance Rules Register#CR-03 Pre-visit notice|CR-03]] for field visits)*.
- **Need-based data, phone-permission blocks & third-party sharing consent (`para 12(i)–(iv)`):** Data collection must be need-based with prior explicit consent, DLAs/LSPs are barred from accessing mobile phone resources such as contact lists, call logs, or media files beyond explicit functional necessity, and personal data may not be shared with third parties without explicit consent [[01 Domain and Regulation#2.3 RBI Digital Lending Directions, 2025|01 Domain §2.3]]. See [[Compliance Rules Register#CR-20 Digital-lending pre-contact agent disclosure and data minimisation|CR-20]].

## 3. Clauses not yet read

- **Paragraphs `1–4` (definitions & scope boundaries)** and exact boundary between when a collections platform (`RecoverIQ`) acting solely on post-disbursal overdue accounts is legally classified as an `LSP` vs a general recovery/IT outsourcing vendor under `RBI/DOR/2025-26/363` / `/171` (when the underlying loan was originated offline vs digitally).
- **Paragraph `6` (multi-lender aggregation), `para 10–11` (KFS & cooling-off period), `para 14–16` (DLG 5% cap & NPA recognition), and `para 17` (CIMS/PRAVAAH DLA public directory reporting):** Reviewed at summary level; detailed obligations sit primarily in loan origination rather than post-delinquency collections, except verifying whether any borrower-facing collection web link triggers DLA registration.

## 4. Open questions

- [ ] Confirm legally for `P6` buyers whether a post-disbursal collections platform used for offline-originated loans triggers `LSP`/`DLA` classification under `RBI/2025-26/36` (CIMS reporting under `para 17`), or only when paired with digital lending journeys — meanwhile RecoverIQ adheres to `CR-08`, `CR-09`, and `CR-20` across all portfolios.
- [ ] Verify exact sub-clauses of `para 12` (right to revoke consent, restrict third-party disclosure, and request data deletion vs statutory retention) against the full `Id=12848` PDF.
- [ ] Check whether any optional borrower self-cure portal (`D6` under `S1` plan (a)) requires explicit RE website/DLA listing disclosure under `para 8` / `para 17`.

## Sources

- [[Research Report#^src-8|8]]
- [[Sources#^src-171|171]]
- [[01 Domain and Regulation#2.3 RBI Digital Lending Directions, 2025|01 Domain and Regulation §2.3]]
