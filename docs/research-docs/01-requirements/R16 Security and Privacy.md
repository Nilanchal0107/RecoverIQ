---
type: requirement
id: R16
priority: must
status: researching
owner: AI
updated: 2026-12-01
tags: [requirement]
---

# R16 Security and Privacy

> **Status: researching (drafted by AI, pending teammate review).** Pre-filled on 2026-11-13 from the frozen [[Research Report]]. The "current plan" below is a draft until this note is `locked`. How to fill it in: [[Conventions]].

## 1. What the problem statement says

> "least-privilege role-based access, encryption, masked customer data, and a data-retention policy" (Core)

Source: [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope]], verbatim text in [[Original-Problem-Statement]].

**Our reading:** Borrower data is protected four ways: each user gets only the access their role needs (least privilege), data is encrypted, personal details are [[G7 Rules That Protect Borrowers#Data Masking|masked]] on screen, and data is deleted when its keep-period ends ([[G7 Rules That Protect Borrowers#Data Retention|retention]]) [[Original-Problem-Statement]]. **Why it matters:** a collections system holds phone numbers, addresses and debts of people under financial stress, which is exactly what harassment and fraud feed on. The DPDP Rules 2025 require masking or tokenisation, logs kept at least a year, and breach reporting within 72 hours ([[Compliance Rules Register#CR-10 Masking, logs and breach reporting|CR-10]]) [[Research Report#^src-9|9]]; lender data must stay on servers in India ([[Compliance Rules Register#CR-09 Data stored in India|CR-09]]) [[Research Report#^src-8|8]]; call recordings have a six-month period ([[Compliance Rules Register#CR-02 Call recording and retention|CR-02]]). See [[G7 Rules That Protect Borrowers#DPDP Act|DPDP Act]]. **Not settled here:** which fields are personal, masking per role, keep-periods, and key storage (section 11).

## 2. Users, trigger, inputs, outputs

_Who uses it, what starts it, what goes in, what comes out._

- **Personas:** [[P1 Field Recovery Agent|P1]] sees masked borrower PII and dials via the telephony bridge (`S15`, `S17`); [[P2 Level-2 Manager|P2]] and [[P3 Level-1 Manager|P3]] view masked records and can unmask a borrower field with a logged reason (`S4`, `O9`); [[P4 Executive|P4]] has read-only access without individual unmasking; [[P5 Borrower|P5]] is protected from PII exposure and personal-dialer leaks; [[P6 Lender as Buyer|P6]] requires India residency and RBI/DPDP due-diligence readiness (`F17`, `F21`).
- **Trigger:** Any API read/write across roles (`O1`, `O3`–`O4`, `O27`–`O28`), manager PII unmasking request (`O9`), bridged call initiation (`O29`), or scheduled retention/purge job (`O37` in [[04 API & Data Brief#Operations|04 API & Data Brief]]).
- **Inputs:** Authenticated user role/org scope (`E4`), raw borrower PII fields (`E6` name, phone, email, address), unmask justification (`O9`), `Recording` retention expiry + `legal_hold` flags (`E27`), and system retention policies.
- **Outputs:** AES-GCM encrypted PII columns + HMAC blind indexes (`_bidx`), role-masked field values (`98xxxxxx21`), proxied telephony call sessions without exposing raw numbers (`O29`), logged unmask `AuditEvent` (`E22`), and scheduled tombstone-safe purges (`O37`) ([[Feature Catalogue|F17, F21]], [[04 API & Data Brief#Entities (key fields)|04 API & Data Brief › E6, E27]]).

## 3. Business rules

_Number each rule `R16-BR1`, `R16-BR2`, … One rule per line, with exact values._

_To research._

## 4. States and transitions

_The statuses this function owns and what moves a record between them. Write "Not applicable" if none._

_To research._

## 5. Edge cases and failures

_What can go wrong, and what the system does in each case._

1. **Masked UI broken by native Android dialing:** If tapping "Call" unmasks the borrower's phone to open the device dialer, the full number stays in the agent's personal call history and masking fails; calls must pass through `TelephonyProvider` (`F21`, pending `S2`) ([[04 Stress Test]] #2).
2. **Random-IV encryption breaking unique constraints and lookups:** Encrypting `loan_account_no` or `phone` with AES-GCM random IVs prevents database `UNIQUE` checks and lookups unless paired with HMAC blind indexes (`_bidx`) ([[04 Stress Test]] #17).
3. **Cross-border AI traffic violating India data residency (`CR-09`):** Sending unmasked PII from the Azure India VM to an AI service over a public `zrok` relay or US cloud fallback (`Groq`, `Gemini` free tier which trains on user inputs [[03 Data and APIs#6. Sentiment (Indian languages / Hinglish)|03 Data and APIs §6]]) breaches Indian hosting expectations unless PII is pseudonymised before AI calls and production runs in India ([[04 Stress Test]] #12).
4. **Retention purges breaking the tamper-evident audit chain:** Erasing expired PII or 6-month call recordings breaks consecutive hash chains unless purged payloads leave cryptographic tombstones ([[04 Stress Test]] #17).
5. **Unprotected spreadsheets and unmasked agency data leaks:** Traditional workflows circulate unmasked borrower lists across external agencies [[Manual Spreadsheets and WhatsApp]][[Sources#^src-139|139]], while bank apps using direct one-touch dialing expose raw phone numbers [[Bank In-House Apps]][[Sources#^src-126|126]].
6. **Unauthorized unmasking or `"Always Allow"` background tracking:** Allowing `AGENT` or `EXEC` roles to unmask borrower numbers (`O9` = `✗`) [[04 API & Data Brief#Auth and roles|04 API & Data Brief]] or requesting contacts/background GPS violates data minimisation and prompts agent backlash (`Vymo` [[Sources#^src-118|118]]).

## 6. Compliance rules that apply

_Link each rule in the [[Compliance Rules Register]] and say how this function obeys it._

- [[Compliance Rules Register#CR-02 Call recording and retention|CR-02]]: Preserves bridged call recordings across the statutory retention window while suspending purges on `legal_hold` cases [[Research Report#^src-1|1]][[04 Stress Test]].
- [[Compliance Rules Register#CR-09 Data stored in India|CR-09]]: Keeps core API, PostgreSQL, and backups hosted in an Indian region, pseudonymises demo AI inputs, and documents India-resident production AI [[Research Report#^src-8|8]][[04 Stress Test]].
- [[Compliance Rules Register#CR-10 Masking, logs and breach reporting|CR-10]]: Applies AES-GCM column encryption, HMAC blind indexes, masked views, RBAC, audited unmasking, extended security-log retention, and breach-notice readiness [[Research Report#^src-9|9]][[Sources#^src-173|173]].
- [[Compliance Rules Register#CR-17 Agent ID, authorisation and customer confidentiality|CR-17]]: Prevents third-party PII leakage and enforces strict borrower/guarantor confidentiality through masked agent views [[Research Report#^src-17|17]].
- [[Compliance Rules Register#CR-20 Digital-lending pre-contact agent disclosure and data minimisation|CR-20]]: Blocks app harvesting of contacts, call logs, and media while restricting third-party AI calls to pseudonymised text/audio [[Research Report#^src-8|8]].
- [[Compliance Rules Register#CR-21 DPDP purpose notice, erasure and 90-day rights SLA|CR-21]]: Drives policy-based erasure (`O37`) after statutory retention expires, preserves tombstone hashes, and supports rights/grievance SLA tracking [[Sources#^src-173|173]][[04 Stress Test]].
- [[Compliance Rules Register#CR-22 TRAI 1600-series BFSI calling and UCC enforcement|CR-22]]: Masks agent/borrower numbers via `TelephonyProvider` (`F21`) mapped to `1600`-series calling lines in production [[Research Report#^src-11|11]][[04 Stress Test]].
- [[Compliance Rules Register#CR-24 RBI outsourcing due-diligence and exit portability|CR-24]]: Enforces tenant isolation (`lender_id`), auditability, and clean lender exit export for RBI outsourcing due diligence [[Sources#^src-168|168]].

## 7. How competitors do it

_Link notes in `03-competitors`. See [[Competitor Matrix]]._

- [[Manual Spreadsheets and WhatsApp]]: **no** — Unprotected Excel files expose raw unmasked PII ([[Compliance Rules Register#CR-10 Masking, logs and breach reporting|CR-10]]) across external agencies [[Sources#^src-139|139]].
- [[Credgenics]]: **unknown** — Mentions user policies and secure sync [[Sources#^src-104|104]]; agent-side phone masking and [[Compliance Rules Register#CR-10 Masking, logs and breach reporting|DPDP]] retention automation are undocumented.
- [[Mobicule mCollect]]: **yes** — Biometric login, RBAC, local data encryption, and DPDP framing (vendor claim) [[Sources#^src-122|122]]; agent-side borrower phone masking is `unknown`.
- [[Bank In-House Apps]]: **partly** — Enforces strict OTP timeouts/logins [[Research Report#^src-27|27]], but direct one-touch dialing exposes raw borrower numbers instead of masked call proxies [[Sources#^src-126|126]].
- [[DPDzero]]: **unknown** — Highlights compliant voice infra [[Sources#^src-108|108]]; agent-level PII masking and DPDP retention specs are undocumented.
- [[Vymo CollectIQ]]: **unknown** — Enterprise MDM/Intune app variants exist [[Sources#^src-118|118]]; agent-side borrower PII masking and DPDP retention automation are undocumented.
- [[Spocto X]]: **unknown** — Compliance governance is claimed [[Sources#^src-113|113]], but agent-side PII masking and DPDP retention automation are undocumented.
- [[Channel Vendors]]: **partly** — Number masking in cloud telephony + SOC 2 claims (vendor claim) [[Sources#^src-132|132]]; lender still owns case-level DPDP masking/retention.
- [[Enterprise Collections Suites]]: **yes** — CreditNirvana cites SOC 2 Type II, ISO 27001, and enterprise security (vendor claim) [[Sources#^src-138|138]]; agent-side phone masking is `unknown`.

See [[Competitor Matrix]].

## 8. Options and chosen approach

_What we considered, what we chose, and why._

**Current plan (draft, from [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]]):**

FastAPI role-based access (JWT + role checks on every route); PII columns encrypted (AES-GCM) with an HMAC blind index so `UNIQUE` lookups still work; masked by default (phone `98xxxxxx21`); agents call through the bridge, never the raw number; unmasking logged; retention jobs (6-month call records [[Research Report#^src-1|1]], 1-year logs [[Research Report#^src-9|9]]); TLS. AI service traffic stays inside India where possible; the cloud speech-to-text fallback is disclosed

**In the demo:** Real

**Options considered:**

1. **FastAPI RBAC (JWT + role dependencies) + AES-GCM column encryption with HMAC blind indexes + UI masking + `TelephonyProvider` proxy + India-region hosting:**
   - *Pros:* Meets `CR-09`/`CR-10` masking and India residency at ₹0, preserves `UNIQUE` account/phone deduplication (`K17`), protects raw numbers during agent calls (`K1`/`K2`), and supports tombstone-safe retention jobs [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]][[04 Stress Test]].
   - *Cons:* Adds encryption key-management complexity and requires strict discipline so demo AI tunnels never carry unmasked PII (`K10`).
2. **TLS + RBAC only (plaintext PII in database + masked API responses):**
   - *Pros:* Simpler SQL queries and zero blind-index overhead.
   - *Cons:* Fails encryption-at-rest expectations under DPDP `Rule 6` (`CR-10`) [[Research Report#^src-9|9]] and leaves raw PII exposed in DB backups or leaks.
3. **Full client-side vault or paid KMS/HSM with managed cloud telephony:**
   - *Pros:* Enterprise key rotation and production `1600`-series masked calling out of the box.
   - *Cons:* Paid KMS and commercial telephony violate the ₹0 hackathon budget, and full client-side encryption blocks server search/deduplication.

Sources: [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]], [[04 Stress Test]] #2/#12/#17, [[03 Data and APIs#6. Sentiment (Indian languages / Hinglish)|03 Data and APIs §6]], [[Research Report#^src-8|8]]–[[Research Report#^src-10|10]].

**Decision:** not yet recorded in [[Decision Log]].

## 9. Dependencies

_What this needs from other requirements, and what needs this._

- Related requirements: [[R15 Audit and Compliance|R15]] · [[R17 Role Permissions|R17]]
- Draft features that carry it:
  - F17 RBAC, masking, encryption, retention ([[01 Product Brief#Features|Product Brief › Features]])
  - F21 Telephony bridge ([[01 Product Brief#Features|Product Brief › Features]])

## 10. Acceptance criteria

_What a judge can see that proves it works. Each line must be testable._

- Draft from F17: An agent never receives a raw phone number · unmasking creates an audit event · retention jobs run
- Draft from F21: Agent never sees the number · recording exists for each bridged call in the demo · **TBD — owner decision needed (S2)**

_To research._

## 11. Open questions

_Anything unanswered. Tick when answered and move the answer into the section above._

- [ ] Which fields are personal data, and how is each masked for each role?
- [ ] What is kept for how long, and what happens when the period ends?
- [ ] What is encrypted at rest and in transit, and where are the keys kept?
- [ ] What belongs in an RBI Outsourcing & DPDP vendor due-diligence pack (`OQ-10` in [[Open Questions]]) for `P6` buyer reviews?

Vault-wide questions live in [[Open Questions]].

## Sources

- [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]]
- [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope]]
