---
type: requirement
id: R17
priority: must
status: researching
owner: AI
updated: 2026-12-01
tags: [requirement]
---

# R17 Role Permissions

> **Status: researching (drafted by AI, pending teammate review).** Pre-filled on 2026-11-13 from the frozen [[Research Report]]. The "current plan" below is a draft until this note is `locked`. How to fill it in: [[Conventions]].

## 1. What the problem statement says

> "Agent vs Level-2 Manager vs Level-1 Manager vs Executive" (Essentials)

Source: [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope]], verbatim text in [[Original-Problem-Statement]].

**Our reading:** Four roles, Agent, Level-2 Manager, Level-1 Manager and Executive, each see a different view, and customer data is masked so nobody sees more than their job needs [[Original-Problem-Statement]]. **Why it matters:** this is the everyday face of [[R16 Security and Privacy|R16]]'s least privilege, and it decides what each dashboard ([[R12 Dashboards|R12]]) shows. The statement does not say whether L1 or L2 is senior; there are four levels, not three, which is a misreading risk [[Research Report#1. Problem decoded|Research Report §1]]. [[Assumptions#AS2 Manager seniority|AS2]] takes the table's order (L2 below L1) and keeps the hierarchy configurable. Personas: [[Customers Index]]. **Not settled here:** the full permission matrix, data scope per role, and who manages users (section 11).

**Assumptions in force:** [[Assumptions#AS2 Manager seniority|AS2]]

## 2. Users, trigger, inputs, outputs

_Who uses it, what starts it, what goes in, what comes out._

- **Personas:** All four internal roles — [[P1 Field Recovery Agent|P1]] (mobile worklist, own assigned cases, own progress `S13`–`S22`), [[P2 Level-2 Manager|P2]] (branch/team queue, allocation, escalations, cash deposit confirm, logged unmask `S2`–`S6`, `S10`, `S12`), [[P3 Level-1 Manager|P3]] (regional governance, rules, default rules, learning-loop approval, audit verify `S7`–`S9`, `S11`), and [[P4 Executive|P4]] (enterprise dashboards, sentiment map, leaderboard, read-only audit/evidence without unmasking `S2`, `S9`–`S11`) (`[[Feature Catalogue|F12, F17]]`, `[[04 API & Data Brief#Auth and roles|04 API & Data Brief › Auth and roles]]`).
- **Trigger:** Web login (`S1`, `O1`), agent device login (`S13`, `O27`), or every authenticated REST/SSE request checked by FastAPI RBAC dependencies and org-unit scope (`O2`–`O44`).
- **Inputs:** User credentials/token, assigned role (`AGENT`, `L2`, `L1`, `EXEC`, `ADMIN`), `org_unit_id` scope (`E3`, `E4`), and configurable role-seniority order ([[Assumptions#AS2 Manager seniority|AS2]]).
- **Outputs:** Scoped role views, masked vs unmasked field filtering (`O9`), allowed vs `403 Forbidden` endpoint enforcement (`O20` below `L1`, `O9` for `AGENT`/`EXEC`), and single-device session token for `AGENT` (`E4`) ([[04 API & Data Brief#Auth and roles|04 API & Data Brief › Auth and roles]]).

## 3. Business rules

_Number each rule `R17-BR1`, `R17-BR2`, … One rule per line, with exact values._

_To research._

## 4. States and transitions

_The statuses this function owns and what moves a record between them. Write "Not applicable" if none._

_To research._

## 5. Edge cases and failures

_What can go wrong, and what the system does in each case._

1. **L1 vs L2 manager seniority ambiguity:** The problem statement does not explicitly define whether L1 or L2 is senior, risking inverted permission hierarchies unless made configurable ([[Assumptions#AS2 Manager seniority|AS2]]; `Q5` in [[Open Questions]]; [[Research Report#1. Problem decoded|Research Report §1]]).
2. **Omitting the 4th tier (`AGENT`, `L2`, `L1`, `EXEC`):** Designing only three roles merges branch operations (`P2`) and regional policy governance (`P3`) or exposes operational queues/unmasking to executives (`P4`) ([[Research Report#1. Problem decoded|Research Report §1]]; [[04 API & Data Brief#Auth and roles|04 API & Data Brief]]).
3. **Forced OTP logout loops vs single-device security:** `Canara Loan Recovery` and `IDFC SmartCollect` Play reviews show agents locked out repeatedly by forced OTP re-logins and short session expiry [[Research Report#^src-26|26]][[Research Report#^src-27|27]] ([[Field App Review Themes]]), whereas unrestricted multi-device logins let stolen tokens pull cases simultaneously (`E4` enforces one active device per agent).
4. **Flat spreadsheet permissions leaking PII:** Manual Excel workflows give every agency coordinator and caller unmasked access to full borrower rows [[Manual Spreadsheets and WhatsApp]][[Sources#^src-139|139]].
5. **Privilege escalation on sensitive actions:** Failing to enforce role boundaries server-side lets `L2` approve ML model promotions (`O20` requires `L1`) or lets `EXEC` unmask borrower phone numbers (`O9` restricted to `L2`/`L1`) ([[04 API & Data Brief#Auth and roles|04 API & Data Brief]]).

## 6. Compliance rules that apply

_Link each rule in the [[Compliance Rules Register]] and say how this function obeys it._

- [[Compliance Rules Register#CR-10 Masking, logs and breach reporting|CR-10]]: Implements least-privilege access control and role-based PII masking so each tier sees only the borrower fields and org scope needed for its role [[Research Report#^src-9|9]][[Sources#^src-173|173]].

## 7. How competitors do it

_Link notes in `03-competitors`. See [[Competitor Matrix]]._

- [[Manual Spreadsheets and WhatsApp]]: **no** — Shared spreadsheets grant flat unmasked row access rather than least-privilege 4-tier RBAC.
- [[Credgenics]]: **partly** — Supports field-agent, agency, and manager views (vendor claim) [[Sources#^src-104|104]]; exact 4-tier hierarchy parity is `unknown`.
- [[Mobicule mCollect]]: **partly** — RBAC across field agents, agencies, and supervisors (vendor claim) [[Sources#^src-122|122]]; exact 4-tier L1/L2/Exec/Agent hierarchy is `unknown`.
- [[Bank In-House Apps]]: **partly** — Separates employee/agent and supervisor visibility [[Sources#^src-126|126]]; 4-tier L1/L2/Exec/Agent parity is `unknown`.
- [[DPDzero]]: **unknown** — Managed-service model abstracts internal lender L1/L2/Exec/Agent hierarchy.
- [[Vymo CollectIQ]]: **partly** — Supports field-agent, supervisor, and CXO views (vendor claim) [[Sources#^src-117|117]]; exact 4-tier L1/L2/Exec/Agent hierarchy is `unknown`.
- [[Spocto X]]: **unknown** — Supports bank and agency oversight, but exact 4-tier L1/L2/Exec/Agent role parity is undocumented.
- [[Channel Vendors]]: **no** — Contact-center admin/supervisor permissions only, not 4-tier lender hierarchy.
- [[Enterprise Collections Suites]]: **yes** — Institutional multi-level hierarchy across branches, supervisors, and external agencies (vendor claim) [[Sources#^src-135|135]].

See [[Competitor Matrix]].

## 8. Options and chosen approach

_What we considered, what we chose, and why._

**Current plan (draft, from [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]]):**

Four roles, ordered as in AS2; the hierarchy is configurable

**In the demo:** Real

**Options considered:**

1. **FastAPI RBAC (JWT + role dependencies) with 4 distinct roles (`AGENT`, `L2`, `L1`, `EXEC`), configurable L1/L2 seniority (`AS2`), and `OrgUnit` tree scoping (`E3`):**
   - *Pros:* Enforces least-privilege access at API and UI layers, cleanly accommodates opposite organiser answers on `Q5` via configuration (`AS2`) [[Assumptions#AS2 Manager seniority|AS2]], and works smoothly with device-bound mobile PIN/biometric sessions (`O27`) [[04 API & Data Brief#Auth and roles|04 API & Data Brief]].
   - *Cons:* Requires testing every endpoint against all four roles and defining exact user-provisioning ownership (open in §11).
2. **Hard-coded 3-role hierarchy (`Agent`, `Manager`, `Executive`):**
   - *Pros:* Slightly simpler permission matrix.
   - *Cons:* Fails the explicit 4-role requirement (`R17`) and conflates daily branch ops (`P2`) with regional policy/model governance (`P3`) [[Research Report#1. Problem decoded|Research Report §1]].
3. **External IAM / OIDC identity provider (Keycloak / Auth0):**
   - *Pros:* Enterprise SSO and MFA out of the box.
   - *Cons:* Adds heavy memory/container overhead to the small Azure for Students VM and complicates offline device-bound PIN/biometric sessions for agents [[Field App Review Themes]].

Sources: [[Research Report#1. Problem decoded|Research Report §1]], [[Research Report#7a. Requirements coverage (Prescribed mode)|§7a]], [[Assumptions#AS2 Manager seniority|AS2]], [[04 API & Data Brief#Auth and roles|04 API & Data Brief › Auth and roles]], [[Field App Review Themes]].

**Decision:** not yet recorded in [[Decision Log]].

## 9. Dependencies

_What this needs from other requirements, and what needs this._

- Related requirements: [[R12 Dashboards|R12]] · [[R16 Security and Privacy|R16]]
- Draft features that carry it:
  - F12 Role dashboards ([[01 Product Brief#Features|Product Brief › Features]])
  - F17 RBAC, masking, encryption, retention ([[01 Product Brief#Features|Product Brief › Features]])

## 10. Acceptance criteria

_What a judge can see that proves it works. Each line must be testable._

- Draft from F12: Each role sees only its scope · metrics match fixtures
- Draft from F17: An agent never receives a raw phone number · unmasking creates an audit event · retention jobs run

_To research._

## 11. Open questions

_Anything unanswered. Tick when answered and move the answer into the section above._

- [ ] What can each of the four roles see and do (the full matrix)?
- [ ] What data scope does each role have (own cases, branch, region, all)?
- [ ] Who creates users and changes roles?

Vault-wide questions live in [[Open Questions]].

## Sources

- [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]]
- [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope]]
