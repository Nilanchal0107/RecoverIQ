---
type: rulebook
status: researching
owner: AI
updated: 2026-12-01
tags: [compliance, rulebook]
---

# Rulebook - Fair Practices Code

> **Status: researching (drafted by AI on 2026-12-01, pending teammate review).** RBI's baseline Fair Practices Code (`FPC`), penal-charge rules, agent ID/confidentiality obligations, plus state-level anti-coercion and statutory cash limits binding lenders and agents. First pass: [[01 Domain and Regulation#2.2 Fair Practices Code (NBFC RBC Directions 2025; banks have an equivalent)|01 Domain and Regulation §2.2]].

## 1. What it is

- **Issuer:** Reserve Bank of India (RBI), consolidated under the **November 2025 Master Direction consolidation** (~9,000 legacy circulars reorganised into ~238–244 entity-wise Directions) [[01 Domain and Regulation#2.0 Map of instruments (as of 9 Nov 2026)|01 Domain §2.0]].
- **Primary instruments:**
  - **NBFCs:** *Reserve Bank of India (Non-Banking Financial Companies – Responsible Business Conduct) Directions, 2025*, `RBI/DOR/2025-26/362` (`DOR.MCS.REC.No.281/01-01-039/2025-26`, issued 28 Nov 2025, updated 1 Jul 2026; amended 6 Aug 2026 for recovery agents) [[Research Report#^src-17|17]][[01 Domain and Regulation#2.2 Fair Practices Code (NBFC RBC Directions 2025; banks have an equivalent)|01 Domain §2.2]].
  - **Commercial Banks:** *Reserve Bank of India (Commercial Banks – Responsible Business Conduct) Directions, 2025*, `RBI/DOR/2025-26/170` (`DOR.MCS.REC.No.89/01-01-032/2025-26`, issued 28 Nov 2025; amended 6 Aug 2026 by Fourth Amendment `RBI/2026-27/223`) [[Sources#^src-171|171]]. Houses the Fair Practices Code under Chapter VIII (*Responsible Lending Conduct*) [[Sources#^src-171|171]].
- **Companion statutory overlays tracked alongside lender conduct:**
  - **State anti-coercion laws:** *Karnataka Micro Loan and Small Loan (Prevention of Coercive Actions) Act, 2025* (`Act 15 of 2025`, effective 12 Feb 2025) [[Research Report#^src-14|14]] and *Tamil Nadu Money Lending Entities (Prevention of Coercive Actions) Act, 2025* (`Act 40 of 2025`, Governor assent 9 Jun 2025) [[Research Report#^src-15|15]][[Sources#^src-176|176]].
  - **Cash-receipt restriction:** *Income-tax Act, 2025*, **Sections 186 and 451** (effective 1 Apr 2026, replacing Sections `269ST` and `271DA` of the Income-tax Act, 1961) [[Sources#^src-175|175]].
- **Status & who it binds:** In force. Binds all customer-facing NBFCs (under Scale-Based Regulation) and commercial banks (with parallel RBC Directions for UCBs, SFBs, etc.), plus Board oversight committees [[Sources#^src-171|171]].
- **Official text links:** [NBFC RBC Directions 2025 `id=12942`](https://rbi.org.in/Scripts/BS_ViewMasDirections.aspx?id=12942) [[Research Report#^src-17|17]] · Commercial Banks RBC Directions `RBI/DOR/2025-26/170` on `rbi.org.in` (direct URL unverified ⚠) [[Sources#^src-171|171]].

## 2. Clauses that affect us

Authoritative rule statements and exact configurable values live in [[Compliance Rules Register]]; below are the governing clauses and statutory boundaries:

- **Vernacular borrower communication (`NBFC RBC para 10`; Commercial Banks FPC equivalent):** Mandates that all communications to the borrower (notices, fee breakdowns, reminders, receipts) be in a vernacular language or a language understood by the borrower [[01 Domain and Regulation#2.2 Fair Practices Code (NBFC RBC Directions 2025; banks have an equivalent)|01 Domain §2.2]][[Sources#^src-171|171]]. See [[Compliance Rules Register#CR-15 Vernacular borrower communication|CR-15]].
- **Penal charges vs penal interest (`NBFC RBC para 30(1), (6)`; Commercial Banks FPC equivalent):** Penal charges for default/non-compliance must be reasonable, cannot be capitalised as "penal interest" (no interest-on-interest), and their quantum and reason must be clearly disclosed upfront and in borrower notices [[01 Domain and Regulation#2.2 Fair Practices Code (NBFC RBC Directions 2025; banks have an equivalent)|01 Domain §2.2]][[Sources#^src-171|171]]. See [[Compliance Rules Register#CR-16 Penal charge transparency and no capitalisation|CR-16]].
- **No undue harassment or muscle power (`NBFC RBC para 20`, `para 91(2)` MFI):** Prohibits persistently bothering borrowers at odd hours or using muscle power; `para 91(2)` classifies calling microfinance borrowers before `09:00` or after `18:00` as harsh practice (interaction with 2026 `100Y(4)` `08:00–19:00` tracked in `OQ-07`) [[01 Domain and Regulation#2.1 RBI recovery-agent directions 2026 (final; effective 1 Jan 2027). THE core rulebook|01 Domain §2.1–2.2]]. Linked in [[Compliance Rules Register#CR-01 Contact window|CR-01]] and [[Compliance Rules Register#CR-06 No harsh methods|CR-06]].
- **Agent ID, authorisation letter & confidentiality (`NBFC RBC paras 95–96, 98–99`):** Agents must carry an authorisation letter, notice copy, and ID card showing agency and lender contacts, and must be trained on privacy and strict customer confidentiality [[01 Domain and Regulation#2.2 Fair Practices Code (NBFC RBC Directions 2025; banks have an equivalent)|01 Domain §2.2]]. See [[Compliance Rules Register#CR-17 Agent ID, authorisation and customer confidentiality|CR-17]].
- **FPC display & disbursal-time grievance notice (`NBFC RBC paras 76, 92`; DoT telemarketer `para 101`):** FPC displayed in branches and websites; recovery grievance details provided from loan disbursal (`para 92`, reinforcing `CR-07`); telemarketers registered with DoT (`para 101`) [[01 Domain and Regulation#2.2 Fair Practices Code (NBFC RBC Directions 2025; banks have an equivalent)|01 Domain §2.2]]. Linked in [[Compliance Rules Register#CR-07 Grievance mechanism|CR-07]] and [[Compliance Rules Register#CR-11 SMS template registration|CR-11]].
- **Vehicle / secured-asset repossession notice (`NBFC RBC para 26(1), (4)`):** Loan agreements must specify the notice period before taking possession and afford a final chance to repay before sale/auction [[01 Domain and Regulation#2.2 Fair Practices Code (NBFC RBC Directions 2025; banks have an equivalent)|01 Domain §2.2]] *(repossession workflows are outside RecoverIQ's initial prototype scope, but relevant if extended to secured vehicle/property collections)*.
- **State anti-coercion applicability nuance (`Tamil Nadu Act 40 of 2025` vs `Karnataka Act 15 of 2025`):**
  - *Tamil Nadu Act 40 of 2025:* Exempts RBI-registered NBFCs and co-op banks from general registration, **but `Section 20` anti-coercion offences explicitly apply to RBI-registered NBFCs and co-operative banks** (up to `3–5` years imprisonment and `₹5 lakh` fine, plus Bharatiya Nyaya Sanhita abetment exposure) [[Sources#^src-176|176]].
  - *Karnataka Act 15 of 2025:* **`Section 1(3)` explicitly exempts RBI-regulated banks (SCBs, SFBs, LABs, RRBs, BCs) and RBI-registered NBFCs and HFCs** [[Sources#^src-176|176]], targeting unregulated micro-lenders/informal agencies instead. See [[Compliance Rules Register#CR-18 State coercive-recovery overlays|CR-18]].
- **Statutory cash-receipt ceiling (`Income-tax Act, 2025, ss.186, 451`):** Prohibits receiving `≥ ₹2,00,000` in cash in a day, single transaction, or single event (`100%` penalty under `s.451`). While `s.186(2)` exempts banks and co-operative banks, **NBFCs are not exempt** (CBDT previously clarified each loan instalment to an NBFC/HFC is a separate transaction) [[01 Domain and Regulation#2.7 Cash collection by agents|01 Domain §2.7]][[Sources#^src-175|175]]. See [[Compliance Rules Register#CR-19 Statutory cash-receipt limit|CR-19]].

## 3. Clauses not yet read

- **Exact paragraph numbers inside `RBI/DOR/2025-26/170` (Commercial Banks RBC Directions, 2025):** Chapter VIII Fair Practices Code provisions have been verified by subject matter, but exact paragraph citations mirroring NBFC `paras 10, 20, 26, 30, 76, 92, 95–99, 101` have not been extracted from the primary RBI text.
- **Pre-payment penalty bans, Key Facts Statement (KFS) APR schedules, floating-rate reset rules, and collateral/property-document release timelines (30-day rule):** Present in the 2025 RBC Master Directions [[Sources#^src-171|171]] — primarily origination/closure workflows not yet audited clause-by-clause.
- **Official Gazette text of *Income-tax Act, 2025* (`ss.186, 451`) and *Tamil Nadu Act 40 of 2025* (`s.20`):** Verified via secondary statutory/tax summaries; primary Gazette PDFs not yet inspected.

## 4. Open questions

- [ ] Extract exact Fair Practices Code paragraph numbers from `RBI/DOR/2025-26/170` (Commercial Banks) and the UCB RBC Directions 2025 to pair beside NBFC `id=12942` citations.
- [ ] **Verify `OQ-05` in [[Open Questions]]:** Confirm `Sections 186` and `451` directly in the official Gazette PDF of the *Income-tax Act, 2025* (and whether the 2017 CBDT instalment clarification is preserved by savings/circulars).
- [ ] **Resolve `OQ-07` in [[Open Questions]]:** Confirm whether `para 91(2)` (`09:00–18:00` for microfinance) survives alongside `para 100Y(4)` (`08:00–19:00`).

## Sources

- [[Research Report#^src-14|14]] · [[Research Report#^src-15|15]] · [[Research Report#^src-17|17]]
- [[Sources#^src-171|171]] · [[Sources#^src-175|175]] · [[Sources#^src-176|176]]
- [[01 Domain and Regulation#2.2 Fair Practices Code (NBFC RBC Directions 2025; banks have an equivalent)|01 Domain and Regulation §2.2]] · [[01 Domain and Regulation#2.7 Cash collection by agents|§2.7]] · [[01 Domain and Regulation#2.9 State laws (coercive recovery)|§2.9]]
