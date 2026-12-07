---
type: requirement
id: R01
priority: must
status: locked
owner: AI
updated: 2026-12-07
tags: [requirement]
---

# R01 Case Intake

> **Status: researching (drafted by AI, pending teammate review).** Pre-filled on 2026-11-13 from the frozen [[Research Report]]. The "current plan" below is a draft until this note is `locked`. How to fill it in: [[Conventions]].

## 1. What the problem statement says

> "load overdue accounts, including how long each has been overdue … create exactly one case per account without duplicates" (Core)

Source: [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope]], verbatim text in [[Original-Problem-Statement]].

**Our reading:** Every overdue loan account the lender hands over becomes exactly one [[G4 Collecting the Money#Case|case]] in RecoverIQ, and that case carries how long the account has been overdue ([[G3 When Payments Stop#DPD (Days Past Due)|DPD]]) [[Original-Problem-Statement]]. "Without duplicates" means that loading the same or a newer file again updates the existing case instead of adding a second one [[Original-Problem-Statement]]. **Why it matters:** every later step (score, queue, allocation, dashboards) counts and acts on cases, so a duplicate means two people chasing one borrower and inflated numbers. Today these lists live in spreadsheets with "poorly maintained data" [[Original-Problem-Statement]]. DPD is the number collections runs on: it sets the [[G3 When Payments Stop#SMA (Special Mention Account)|SMA]]/[[G3 When Payments Stop#NPA (Non-Performing Asset)|NPA]] tag and the [[G3 When Payments Stop#Bucket|bucket]] [[Research Report#^src-5|5]]. **Not settled here:** what identifies "an account" and which columns a file needs (section 11). Demo data is synthetic ([[Assumptions#AS6 Data|AS6]]).

**Assumptions in force:** [[Assumptions#AS6 Data|AS6]]

## 2. Users, trigger, inputs, outputs

_Who uses it, what starts it, what goes in, what comes out._

- **Personas:** [[P2 Level-2 Manager|P2]] uploads and validates intake batches (`S12`); [[P6 Lender as Buyer|P6]] adopts CSV/JSON intake to start a one-branch pilot without core-banking API middleware ([[Feature Catalogue|F1]], [[P6 Lender as Buyer]]). Downstream [[P1 Field Recovery Agent|P1]], [[P3 Level-1 Manager|P3]], [[P4 Executive|P4]], and [[P5 Borrower|P5]] rely on the resulting deduplicated cases.
- **Trigger:** [[P2 Level-2 Manager|P2]] uploads an overdue/bounce CSV or JSON file on `S12` (`O26` in [[04 API & Data Brief#Operations|04 API & Data Brief]]), or triggers synthetic demo seeding (`F23` / `O43`).
- **Inputs:** Batch CSV/JSON rows carrying lender and portfolio identifiers, borrower details (name, phone, address, pin code, city, state, preferred language), loan account number, EMI amount, principal/interest/penal-charge breakdown, oldest unpaid due date, missed EMIs, and bounce count ([[04 API & Data Brief#Entities (key fields)|04 API & Data Brief › E6–E7]]). Required vs optional columns remain open in §11.
- **Outputs:** Created or updated `LoanAccount` (`E7`) and deduplicated `Case` (`E8`) records with computed DPD and bucket (`SMA-0/1/2`, `NPA`), score calculation trigger ([[R02 Risk Scoring and Ranked Queue|R2]]), import counts (`created`, `updated`, `rejected[]`), and per-row rejection errors ([[04 API & Data Brief#Operations|04 API & Data Brief › O26]], [[Feature Catalogue|F1]]).

## 3. Business rules

_Number each rule `R01-BR1`, `R01-BR2`, … One rule per line, with exact values._

> **Decided by the owner on 2026-12-05 (wave 2 grilling sitting, [[Decision Log]]).** Every rule below was accepted as written. Numbers marked "a starting point, not sourced" are now decisions; field interviews (`OQ-06`) may revise them through the change process in [[Conventions]] §4.

1. **R01-BR1 Account key.** An account is identified by `(lender_id, loan_account_no)`; that pair is unique (`E7` in [[04 API & Data Brief#Entities (key fields)|04 API & Data Brief]]). Each account has exactly one case for its whole life (see [[R21 Shared Case Record|R21]]-BR6 on reopening).
2. **R01-BR2 Borrower key.** Within one lender, rows with the same phone number (matched on `phone_bidx`) attach to one `Borrower`, so a borrower with several loans has several cases but one person record. Contact caps then count per borrower, as [[Compliance Rules Register#CR-06 No harsh methods|CR-06]] requires. Records are never matched across lenders (tenant isolation, [[Compliance Rules Register#CR-24 RBI outsourcing due-diligence and exit portability|CR-24]]).
3. **R01-BR3 Required columns:** `loan_account_no`, `portfolio_code`, `borrower_name`, `phone`, `pincode`, `state`, `emi_amount`, `overdue_principal`, `overdue_interest`, `oldest_unpaid_due_date`. **Optional:** `email`, `address`, `city`, `preferred_language` (default: the lender's default language), `penal_charges` and `penal_reason` (default 0; kept separate and never added to principal or interest, [[Compliance Rules Register#CR-16 Penal charge transparency and no capitalisation|CR-16]]), `outstanding_total`, `missed_emis`, `bounce_count` (bounces in the **last 6 months**, as the score reads it, [[R02 Risk Scoring and Ranked Queue|R2]]-BR2; decided 2026-12-07). Reason: these are the fields the score ([[R02 Risk Scoring and Ranked Queue|R2]]), allocation ([[R04 Allocation|R4]]), nudges and DPD need; everything else can be added later.
4. **R01-BR4 DPD and bucket.** `dpd = as_of_date − oldest_unpaid_due_date + 1` in whole days (the due date is day 1, as RBI counts it [[Sources#^src-214|214]]; [[R18 Default Classification|R18]]-BR2), where `as_of_date` is the batch's as-of date (default: upload date, India time). Bucket: `0` current, `1–30` SMA-0, `31–60` SMA-1, `61–90` SMA-2, `>90` NPA [[Research Report#^src-5|5]]. A nightly job ages DPD between imports. The nightly job runs after midnight for the day just ended.
5. **R01-BR5 Re-import.** A row whose key exists updates the account fields, recomputes DPD and bucket, and keeps the case's ID, owner, history and status. An identical row changes nothing. Each batch writes one audit event with its counts.
6. **R01-BR6 No longer overdue.** A row with `overdue_principal + overdue_interest + penal_charges = 0` moves an open case to `CLOSED` with reason `CURED_PER_LENDER_FILE`, never to `PAID` (only a confirmed payment sets `PAID`, [[R10 Payment Confirmation|R10]]). If the case has a provisional cash payment or an open dispute, it is not closed; it is flagged for the L2 manager instead. An account **missing** from a file is left unchanged, because files may be partial.
7. **R01-BR7 Duplicate keys inside one file.** Every row of a key that appears more than once in the same file is rejected with the error `DUPLICATE_KEY_IN_FILE`; no row is silently chosen.
8. **R01-BR8 Limits and parsing.** One file at most 10 MB and 50,000 rows; UTF-8 (a BOM is accepted); CSV or JSON. A missing required header rejects the whole file (`400`); any other error rejects only that row, with its row number and reason. Reason: a one-branch pilot ([[P6 Lender as Buyer|P6]]) and the 2,000-case demo are far below this, and the cap protects the small VM ([[Integration - Hosting]]).
9. **R01-BR9 Synthetic data.** In the prototype every batch must be marked synthetic; each imported row stores `is_synthetic = true`, and every screen and export that shows it carries a "Synthetic data" badge ([[Assumptions#AS6 Data|AS6]], [[Integration - Seed Data]]). The seed generator writes through this same import path.

## 4. States and transitions

_The statuses this function owns and what moves a record between them. Write "Not applicable" if none._

Proposed (see the banner in §3). An import batch moves `UPLOADED → VALIDATING → COMPLETED` (with counts `created`, `updated`, `closed`, `rejected[]`) or `UPLOADED → VALIDATING → FAILED` (whole-file error, nothing written). Case statuses are owned by [[R21 Shared Case Record|R21]].

## 5. Edge cases and failures

_What can go wrong, and what the system does in each case._

1. **Duplicate cases across re-imports or duplicate rows inside one file:** Re-importing overlapping daily LMS exports or duplicate account rows inside one CSV creates parallel cases and double-chases borrowers unless upserted on `(lender_id, loan_account_no)`; manual Excel agency handouts routinely produce duplicate and stale copies [[Manual Spreadsheets and WhatsApp]][[Sources#^src-139|139]][[Sources#^src-141|141]] ([[04 Stress Test]] Edge cases).
2. **Random-IV encryption breaking unique deduplication:** Encrypting `loan_account_no` or `phone` with AES-GCM random IVs breaks database `UNIQUE` lookups unless paired with an HMAC blind-index column ([[04 Stress Test]] #17).
3. **Devanagari text, malformed schemas, and oversized batch files:** Non-Latin borrower names, missing headers, or huge uploads can crash or corrupt imports without strict UTF-8 parsing, per-row rejection reporting, and a max-row cap ([[04 Stress Test]] Edge cases; [[04 API & Data Brief#Edge cases|04 API & Data Brief]]).
4. **Changed DPD or settled accounts on re-import:** Re-importing a file where DPD changed or an account is no longer overdue can conflict with active case/payment truth (`PAID` via [[R10 Payment Confirmation|R10]]) if status rules are undefined ([[04 Stress Test]] Edge cases; open in §11).
5. **Real PII or unlabelled synthetic test data:** Importing real borrower data or omitting synthetic labels risks violating data-privacy and hackathon originality rules ([[Assumptions#AS6 Data|AS6]]; [[04 Stress Test]] #21).

## 6. Compliance rules that apply

_Link each rule in the [[Compliance Rules Register]] and say how this function obeys it._

- [[Compliance Rules Register#CR-16 Penal charge transparency and no capitalisation|CR-16]]: Intake must preserve principal, normal interest, and penal charges separately without capitalising penal charges [[Research Report#^src-17|17]].
- [[Compliance Rules Register#CR-23 Hackathon originality, IP and third-party attribution|CR-23]]: Prototype intake must use synthetic data only (labelled synthetic), with third-party data-generation libraries attributed [[Rules#Terms & Conditions (last updated 20 Oct 2026)|Rules › T&C]][[Assumptions#AS6 Data|AS6]].

## 7. How competitors do it

_Link notes in `03-competitors`. See [[Competitor Matrix]]._

- [[Manual Spreadsheets and WhatsApp]]: **no** — Static CSV/Excel exports create duplicate and stale copies across agencies [[Sources#^src-139|139]][[Sources#^src-141|141]].
- [[Credgenics]]: **yes** — Ingests retail loan portfolios at scale via platform integrations and uploads (vendor claim) [[Research Report#^src-20|20]][[Sources#^src-102|102]].
- [[Mobicule mCollect]]: **yes** — Ingests case data via APIs, SFTP, and file uploads (vendor claim) [[Sources#^src-121|121]].
- [[Bank In-House Apps]]: **partly** — Wired to a single lender's internal CBS/LMS rather than a reusable multi-lender intake system [[Research Report#^src-27|27]][[Sources#^src-126|126]].
- [[DPDzero]]: **yes** — Ingests lender overdue portfolios across early to 90+ DPD buckets (vendor claim) [[Sources#^src-108|108]].
- [[Vymo CollectIQ]]: **yes** — Integrates with lender LMS/CRM systems to ingest overdue accounts (vendor claim) [[Sources#^src-116|116]][[Sources#^src-117|117]].
- [[Spocto X]]: **yes** — Ingests allocation files directly to launch multi-channel campaigns (vendor claim) [[Sources#^src-111|111]].
- [[Channel Vendors]]: **partly** — Accepts campaign lists or contact payloads via API/CSV, not a persistent loan-case ledger [[Research Report#^src-31|31]].
- [[Enterprise Collections Suites]]: **yes** — Deep LOS/LMS/CBS APIs and batch intake across retail, corporate, and MFI books (vendor claim) [[Research Report#^src-33|33]][[Sources#^src-136|136]].

See [[Competitor Matrix]].

## 8. Options and chosen approach

_What we considered, what we chose, and why._

**Current plan (draft, from [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]]):**

CSV/JSON import → upsert on `UNIQUE(lender_id, loan_account_no)`; DPD computed from the oldest unpaid due date. Re-importing the same file creates 0 new cases (shown live)

**In the demo:** Real (synthetic data)

**External services:** [[Integration - Seed Data]]

**Options considered:**

1. **Idempotent CSV/JSON batch upload with `(lender_id, loan_account_no)` upsert (plus HMAC blind index):**
   - *Pros:* Enables a small NBFC or UCB to launch a 1-branch pilot in days without multi-month CBS/LOS API integration [[P6 Lender as Buyer]][[Research Report#9. Business and impact case|Research Report §9]]; prevents duplicate cases on re-import [[Original-Problem-Statement]].
   - *Cons:* Batch lag between core LMS updates and file uploads; requires strict schema validation, UTF-8 parsing, and batch size limits [[04 API & Data Brief#Edge cases|04 API & Data Brief]].
2. **Direct REST API / SFTP connector to lender CBS or LMS:**
   - *Pros:* Near-real-time account sync without manual uploads, matching enterprise platforms [[Enterprise Collections Suites]][[Sources#^src-136|136]].
   - *Cons:* Requires bespoke CBS integration at each lender, blocking rapid small-NBFC pilots [[P6 Lender as Buyer]] and out of scope for the hackathon [[01 Product Brief#Out of scope (Won't, this hackathon)|Out of scope]].
3. **Simple append-only spreadsheet upload without deduplication key:**
   - *Pros:* Zero schema mapping or blind-index complexity.
   - *Cons:* Recreates duplicate cases and conflicting statuses across re-imports [[Manual Spreadsheets and WhatsApp]][[Sources#^src-141|141]].

Sources: [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]], [[Research Report#9. Business and impact case|§9]], [[04 Stress Test]] #17, [[P6 Lender as Buyer]].

**Decision:** not yet recorded in [[Decision Log]].

## 9. Dependencies

_What this needs from other requirements, and what needs this._

- Related requirements: [[R02 Risk Scoring and Ranked Queue|R2]] · [[R18 Default Classification|R18]] · [[R21 Shared Case Record|R21]]
- Draft features that carry it:
  - F1 Case intake ([[01 Product Brief#Features|Product Brief › Features]])

## 10. Acceptance criteria

_What a judge can see that proves it works. Each line must be testable._

> **Derived by AI on 2026-12-05 from the decided rules; accepted when the note was locked on 2026-12-05.** (Input to [[PRD]] and [[Traceability Matrix]].) Each line checks the proposed rules in §3 and changes when they change. The ID (`R01-AC1` …) is proposed as the test ID in [[Test Plan]] and [[Traceability Matrix]]. **Live**: shown in the demo; **Test**: automated test; **Slide**: shown as evidence, not run. These replace the draft lines copied from [[01 Product Brief]].

1. **R01-AC1** (Live) Importing the same file twice creates 0 new cases and 0 new borrowers; the second batch reports every row as unchanged and writes one audit event with its counts (R01-BR1, R01-BR5).
2. **R01-AC2** (Test) On a fixture file with known due dates and as-of date, every case's DPD and bucket match the expected values, including the 30/31, 60/61 and 90/91-day edges (R01-BR4; the formula waits on [[R18 Default Classification|R18]]-BR2).
3. **R01-AC3** (Test) Two loans with the same phone under one lender create two cases and one borrower; the same phone under a second lender creates a separate borrower (R01-BR2).
4. **R01-AC4** (Test) A file missing a required header is rejected whole with `400`; a file with bad rows imports the good rows and lists each rejected row with its number and reason; every row of a key repeated in the file is rejected with `DUPLICATE_KEY_IN_FILE` (R01-BR3, R01-BR7, R01-BR8).
5. **R01-AC5** (Test) A row with nothing overdue moves an open case to `CLOSED` with reason `CURED_PER_LENDER_FILE`, never `PAID`; with provisional cash or an open dispute the case stays open and is flagged to the L2 manager; an account missing from the file is unchanged (R01-BR6).
6. **R01-AC6** (Live) Every imported row has `is_synthetic = true`, and every screen and export that shows it carries the "Synthetic data" badge (R01-BR9).

## 11. Open questions

_Anything unanswered. Tick when answered and move the answer into the section above._

- [x] Which columns must an intake file contain, and which are optional?
  - **Decided 2026-12-05:** accepted as proposed. R01-BR3.
- [x] What uniquely identifies an account when one borrower has several loans, or two lenders upload?
  - **Decided 2026-12-05:** accepted as proposed. R01-BR1, R01-BR2, R01-BR7.
- [x] What happens to an existing case when a re-import shows the account is no longer overdue?
  - **Decided 2026-12-05:** accepted as proposed. R01-BR5, R01-BR6.
- [x] What is the maximum file size or row count allowed per intake batch?
  - **Decided 2026-12-05:** accepted as proposed. R01-BR8.
- [x] Fact to verify (answered 2026-12-05, `OQ-18`, [[Sources#^src-214|214]]; `+1` adopted in R01-BR4): how RBI counts DPD (day-end processing) and when an NPA account may be upgraded (`OQ-18` in [[Open Questions]]). The 12 Nov 2021 IRACP clarification circular could not be opened on 2026-12-05.

Vault-wide questions live in [[Open Questions]].

## Sources

- [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]]
- [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope]]
