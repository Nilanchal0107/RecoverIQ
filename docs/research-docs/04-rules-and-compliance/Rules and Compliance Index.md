---
type: index
status: researching
owner: AI
updated: 2026-12-01
tags: [index, compliance]
---

# Rules and Compliance Index

> **Status: researching (all seven rulebooks and `CR-01`–`CR-24` drafted by AI on 2026-12-01, pending teammate review).** Source-verified legal, regulatory, platform, and hackathon rules governing RecoverIQ (`D1 Compliance Guard`).

- **Single home of rule wordings & configurable values:** [[Compliance Rules Register]] (`CR-01` to `CR-24`). Requirement notes (`R1`–`R24`) link to IDs there rather than restating rules (`[[Conventions]]` §1).
- **Rulebooks (one note per source instrument/domain):**
  - [[Rulebook - RBI Recovery Agent Directions 2026]] — `CR-01`–`CR-07`, `CR-13`, `CR-14`, `CR-24` *(effective 1 Jan 2027; `RBI/2026-27/223`–`231`, plus Outsourcing Directions 2025)*
  - [[Rulebook - Fair Practices Code]] — `CR-15`–`CR-19` *(RBI Responsible Business Conduct Directions 2025 `362` & `170`, plus state anti-coercion Acts and Income-tax Act 2025 `s.186`)*
  - [[Rulebook - RBI Digital Lending Directions 2025]] — `CR-08`, `CR-09`, `CR-20` *(`RBI/2025-26/36`, 8 May 2025)*
  - [[Rulebook - DPDP Rules 2025]] — `CR-10`, `CR-21` *(DPDP Act 2023 & DPDP Rules 2025 `G.S.R. 846(E)`, phased through 13 May 2027)*
  - [[Rulebook - TRAI SMS and DLT Rules]] — `CR-11`, `CR-22` *(TCCCPR 2018, 2024–2025 URL/variable whitelisting & `-P/-S/-T/-G` suffixes, `1600`-series calling)*
  - [[Rulebook - WhatsApp Business Messaging Policy]] — `CR-12` *(Meta `"debt collection"` ban, opt-in & Utility template limits; `"Build + disclose"` in [[Decision Log]])*
  - [[Rulebook - Hackathon Rules]] — `CR-23` *(Quasar 5.0 T&C `01–08`, Vybe Driven / Unstop rounds, and [[Original-Problem-Statement]] constraints)*

## Rules-to-Requirements Matrix

| Rule ID | Summary | Rulebook | Effective / Status | Applies to |
|---|---|---|---|---|
| [[Compliance Rules Register#CR-01 Contact window\|CR-01]] | `08:00–19:00` contact window (`09:00–18:00` MFI check `OQ-07`) | [[Rulebook - RBI Recovery Agent Directions 2026]] | `2027-01-01` (`2022` baseline live) | `R6`, `R8`, `R15` |
| [[Compliance Rules Register#CR-02 Call recording and retention\|CR-02]] | Record calls with notice; keep `>= 6` months (`legal_hold` if *sub judice*) | [[Rulebook - RBI Recovery Agent Directions 2026]] | `2027-01-01` | `R5`, `R15`, `R16` |
| [[Compliance Rules Register#CR-03 Pre-visit notice\|CR-03]] | Agency notice `>= 1 day` (`24 h`) SMS/email before 1st visit (`3 d` letter) | [[Rulebook - RBI Recovery Agent Directions 2026]] | `2027-01-01` | `R4`, `R6`, `R15` |
| [[Compliance Rules Register#CR-04 Certified agents only\|CR-04]] | IIBF DRA-certified agents (`1 yr` NBFC legacy grace to `2028-01-01`) | [[Rulebook - RBI Recovery Agent Directions 2026]] | `2027-01-01` | `R4`, `R15` |
| [[Compliance Rules Register#CR-05 Prompt receipt\|CR-05]] | Immediate acknowledgement/receipt on collection | [[Rulebook - RBI Recovery Agent Directions 2026]] | `2027-01-01` | `R9`, `R10` |
| [[Compliance Rules Register#CR-06 No harsh methods\|CR-06]] | Ban harassment, shaming, anonymous/excessive contact (per borrower) | [[Rulebook - RBI Recovery Agent Directions 2026]] | `2027-01-01` (`para 20` live) | `R8`, `R13`, `R15` |
| [[Compliance Rules Register#CR-07 Grievance mechanism\|CR-07]] | Recovery grievance route + GRO details on every communication | [[Rulebook - RBI Recovery Agent Directions 2026]] | `2027-01-01` (`para 92` live) | `R8`, `R11`, `R15` |
| [[Compliance Rules Register#CR-08 Repayment direct to the lender\|CR-08]] | Direct repayment to RE bank account; zero pool/LSP fund control | [[Rulebook - RBI Digital Lending Directions 2025]] | In force (`2025-05-08`) | `R9`, `R10` |
| [[Compliance Rules Register#CR-09 Data stored in India\|CR-09]] | Store data only in India (`<= 24 h` deletion/repatriation if processed abroad) | [[Rulebook - RBI Digital Lending Directions 2025]] | In force (`2025-05-08`) | `R16`, `R22` |
| [[Compliance Rules Register#CR-10 Masking, logs and breach reporting\|CR-10]] | Encryption/masking, `>= 1 yr` logs (all fiduciaries), `72 h` breach report | [[Rulebook - DPDP Rules 2025]] | `2027-05-13` | `R15`, `R16`, `R17` |
| [[Compliance Rules Register#CR-11 SMS template registration\|CR-11]] | DLT entity, `-S/-T` header suffixes, `#url#`/`#cbn#` tags, whitelisted URLs | [[Rulebook - TRAI SMS and DLT Rules]] | In force (`2025` rollouts) | `R8`, `R23` |
| [[Compliance Rules Register#CR-12 WhatsApp debt-collection ban\|CR-12]] | `"Debt collection"` prohibited; opt-in `UTILITY` only + kill switch/disclosure | [[Rulebook - WhatsApp Business Messaging Policy]] | In force | `R8` |
| [[Compliance Rules Register#CR-13 Published recovery agency list\|CR-13]] | Publish active agency list on website; update within `7` calendar days | [[Rulebook - RBI Recovery Agent Directions 2026]] | `2027-01-01` | `R15`, `R22` |
| [[Compliance Rules Register#CR-14 Microfinance designated-place collection\|CR-14]] | MFI collection at designated place; home visit only after `2` misses | [[Rulebook - RBI Recovery Agent Directions 2026]] | `2027-01-01` | `R4`, `R6`, `R15` |
| [[Compliance Rules Register#CR-15 Vernacular borrower communication\|CR-15]] | All borrower comms in vernacular / borrower-understood language | [[Rulebook - Fair Practices Code]] | In force | `R5`, `R8`, `R9`, `R20` |
| [[Compliance Rules Register#CR-16 Penal charge transparency and no capitalisation\|CR-16]] | No penal-interest capitalisation; disclose penal quantum and reason | [[Rulebook - Fair Practices Code]] | In force | `R1`, `R8`, `R9` |
| [[Compliance Rules Register#CR-17 Agent ID, authorisation and customer confidentiality\|CR-17]] | Agent authorisation/ID card; confidentiality; borrower/guarantor only | [[Rulebook - Fair Practices Code]] | In force (`2027-01-01` `Y(1)`) | `R5`, `R15`, `R16` |
| [[Compliance Rules Register#CR-18 State coercive-recovery overlays\|CR-18]] | TN Act `40/2025 s.20` binds RBI NBFCs/co-ops; KA Act `15/2025 s.1(3)` exempts | [[Rulebook - Fair Practices Code]] | In force | `R4`, `R8`, `R15` |
| [[Compliance Rules Register#CR-19 Statutory cash-receipt limit\|CR-19]] | `< ₹2,00,000` cash cap (`Income-tax Act 2025 ss.186, 451`; NBFCs covered) | [[Rulebook - Fair Practices Code]] | In force (`2026-04-01`) | `R9`, `R15` |
| [[Compliance Rules Register#CR-20 Digital-lending pre-contact agent disclosure and data minimisation\|CR-20]] | Pre-contact agent notice on default (`8(v)`); no phone contact/media scrape | [[Rulebook - RBI Digital Lending Directions 2025]] | In force (`2025-05-08`) | `R4`, `R5`, `R8`, `R16` |
| [[Compliance Rules Register#CR-21 DPDP purpose notice, erasure and 90-day rights SLA\|CR-21]] | Standalone notice, `<= 90 d` rights SLA, `48 h` notice/tombstone erasure | [[Rulebook - DPDP Rules 2025]] | `2027-05-13` | `R15`, `R16`, `R22` |
| [[Compliance Rules Register#CR-22 TRAI 1600-series BFSI calling and UCC enforcement\|CR-22]] | `1600`-series voice (`Jan–Mar 2026`), `7 d` UCC window, `15 d / 1 yr` ban | [[Rulebook - TRAI SMS and DLT Rules]] | In force (`2026-01–03`) | `R8`, `R15`, `R16` |
| [[Compliance Rules Register#CR-23 Hackathon originality, IP and third-party attribution\|CR-23]] | Originality, 3rd-party IP/licences, no fake ranks/real PII, `Q6` check | [[Rulebook - Hackathon Rules]] | Event active (`2026–2027`) | `R1`, `R2`, `R10`, `R13`, `R19`, `R23` |
| [[Compliance Rules Register#CR-24 RBI outsourcing due-diligence and exit portability\|CR-24]] | Audit rights, sub-processor registry, BCP, clean data exit (`171`/`293`/`363`) | [[Rulebook - RBI Recovery Agent Directions 2026]] · [[Rulebook - Fair Practices Code]] | In force (`2026-04-10`) | `R15`, `R16`, `R22`, `R23` |

## Cross-cutting verification gaps before locking

1. **Primary PDF verification (`OQ-05`, `OQ-07`, `OQ-08`):** Inspect raw PDFs for `RBI/2026-27/230` (whether `para 91(2)` `09:00–18:00` microfinance hours survived alongside `100Y(4)`), `RBI/DOR/2025-26/170` (exact Commercial Banks FPC paragraph numbers), `Income-tax Act, 2025 ss.186, 451`, `RBI/DOR/2025-26/171`, `293`, `363` canonical URLs, and OCR text of `TRAI PR 11/2025` (`Regulation_12022025.pdf`).
2. **Organiser & portal checks (`Q2`, `Q4`, `Q6`, `Q7`, `OQ-01`):** Inspect the downloaded official `.pptx` template (`Q3` closed in [[Open Questions]]), email `quasar@pvppcoe.ac.in` for `Q6` (pre-built code rule), and verify Kaggle `Home Credit` / `L&T` licences (`T&C 06`).
3. **Platform & policy checks (`OQ-10`, `OQ-11`):** Confirm Meta's/Indian BSPs' boundary for NBFC EMI Utility templates and compile the `P6` vendor due-diligence pack (`DPA`, India AI topology, exit export).

Background reading: [[RBI Recovery Rules 2026]] · [[G7 Rules That Protect Borrowers]] · [[01 Domain and Regulation#2. Regulation that binds the platform|01 Domain and Regulation §2]]
