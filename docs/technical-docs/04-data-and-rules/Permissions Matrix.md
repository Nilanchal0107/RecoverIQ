---
type: technical-doc
doc: 9
status: locked
owner: AI
updated: 2026-12-16
tags: [technical]
---

# Permissions Matrix

> **Status: locked (written by AI on 2026-12-06 from the locked requirement notes; §5 settled 2026-12-07, recorded in [[R17 Role Permissions|R17]]-BR2). Locked by the owner on 2026-12-07 ([[Decision Log]]).** Any remaining **proposed** marker was accepted at lock (lock grilling Q56). Rules: [[Conventions]]. [[R17 Role Permissions|R17]]-BR2 adopts the role table in [[04 API & Data Brief#Auth and roles]] as the base and changes it. This note applies those changes, plus every later rule that names a role. Cells no note decides are marked **proposed**; cells where two locked rules disagree are marked ⚠. Both are listed in §5.

**What it settles:** Each role against each action, and which fields are masked.

**Written from:** [[R17 Role Permissions]] · [[R16 Security and Privacy]] · role clauses in other requirement notes

**Related:** [[User Flows and Screen Inventory#1. Roles and platforms]] (screens per role) · [[Data Model and Data Dictionary]] (the **Seen by** column) · [[Architecture#5. Cross-cutting concerns]]

## 1. Roles

| Role | Persona | Rank (default) | Data scope | Platform | Rule |
|---|---|---|---|---|---|
| `AGENT` | [[P1 Field Recovery Agent\|P1]] | 1 | Cases with an `ACTIVE` allocation to them, plus read-only copies they hold of cases reassigned while offline | Agent app only | R17-BR3, [[R04 Allocation\|R4]]-BR13 |
| `L2` | [[P2 Level-2 Manager\|P2]] | 2 | Cases whose pin code belongs to their branch | Web | R17-BR3, R4-BR2 |
| `L1` | [[P3 Level-1 Manager\|P3]] | 3 | Every branch in their region | Web | R17-BR3 |
| `EXEC` | [[P4 Executive\|P4]] | 4 | The whole lender; **read-only**, no unmasking, no case actions | Web | R17-BR2, BR3 |
| `SETUP` | (none) | — | Creates the lender's first `EXEC`, then is disabled | Web, once | R17-BR5 |
| `SYSTEM` | (none) | — | Timed jobs, webhooks and the poller, acting for one lender at a time | Server | [[R15 Audit and Compliance\|R15]]-BR1 |
| `AI_WORKER` | (none) | — | Pulls jobs from the PostgreSQL job table and posts results only ([[Architecture]]; decided 2026-12-07) | Laptop worker | [[R24 AI-Driven Approach\|R24]] |

- **Ranks** are configuration. Code checks a named permission and the rank, never the role name, so swapping L1 and L2 is a configuration change (R17-BR1, [[Assumptions#AS2 Manager seniority|AS2]], `Q5`).
- **Lenders:** nobody sees another lender's data (R17-BR3, [[R22 Mobile-First Auditable Scalable|R22]]-BR3).
- **Org tree:** Lender → Region → Branch. Portfolio is not a scope level (R22-BR2).

## 2. Action matrix

✓ allowed within the role's scope · — refused with `403` · ⚠ conflict between locked rules (§5) · **(p)** proposed. Draft operation IDs (`O…`) are from [[04 API & Data Brief#Operations]] until [[API Contracts]] replaces them.

### Cases and queue

| Action | AGENT | L2 | L1 | EXEC | Rule |
|---|---|---|---|---|---|
| Pull own worklist and cases (O28) | ✓ | — | — | — | R17-BR2, [[R05 Agent Mobile App\|R5]]-BR1 |
| View case queue and case detail (O3, O4) | own (phone) | ✓ | ✓ | ✓ read, masked | Base matrix, R17-BR3 |
| Live case updates over SSE (O10) | — (pulls instead) | ✓ | ✓ | ✓ | [[R21 Shared Case Record\|R21]]-BR7, BR8 |
| Import accounts (O26) | — | ✓ | ✓ | — | R17-BR2 |
| Upload branch pin codes; see "Unmapped pin code" | — | — | ✓ | — | R4-BR2 |
| Override track; clear a pin | — | ✓ own branch | ✓ | — | [[R03 Channel Decision\|R3]]-BR4 |
| Close as `SETTLED` or `WRITTEN_OFF` | — | — | ✓ | — | R21-BR2 |
| Change status, mark paid, edit amounts or borrower details | — | — | — | — | R21-BR1, [[R10 Payment Confirmation\|R10]]-BR1, R5-BR6 |
| Unmask a borrower field, with reason (O9) | — | ✓ logged | ✓ logged | — | R17-BR2, [[R16 Security and Privacy\|R16]]-BR1 |
| Export an evidence pack, PDF or JSON, masked (O8) | — | ✓ branch | ✓ region | ✓ lender | R15-BR9 |

### Contact and field work

| Action | AGENT | L2 | L1 | EXEC | Rule |
|---|---|---|---|---|---|
| Call through the bridge (O29) | ✓ own | — | — | — | R5-BR5, R17-BR2 |
| Send a nudge manually (O6) | — | ✓ | ✓ | — | Base matrix |
| Create a payment link or QR (O7) | ✓ own, online | ✓ | ✓ | — | Base matrix, [[R09 Payment Collection and Receipt\|R9]]-BR2 |
| Check in a visit; log an outcome; record cash; add a note; record meeting attendance; set a call reminder (O30) | ✓ own | — | — | — | R5-BR5, [[R07 Offline Capability\|R7]]-BR1 |
| Record a promise or a dispute | ✓ own (sync) | ✓ | — (no inheritance, §5 Q3) | — | R21-BR2 |
| Cancel a promise | — | ✓ | — | — | R21-BR2 |
| Correct a transcript | ✓ own note, within 7 days | — | — | — | [[R20 Borrower Note Capture\|R20]]-BR7 |
| See a transcript's edit history | — | ✓ | ✓ | ✓ | R20-BR7 ("L2 and above") |
| Play a recording or voice note | own only | ✓ logged | ✓ logged | — | R16-BR1 |
| See own ID card and authorisation letter (M14) | ✓ | — | — | — | R5-BR4 |

### Allocation

| Action | AGENT | L2 | L1 | EXEC | Rule |
|---|---|---|---|---|---|
| Run allocation; confirm; reassign (O11, O12) | — | ✓ | ✓ | — | Base matrix, R4-BR8, BR11 |
| List agents with load and certificate status (O13) | — | ✓ | ✓ | — | Base matrix |
| Edit an agent's capacity | — | ✓ | — | — | R4-BR5 |
| Enter the posting date of a pre-visit letter | — | ✓ | — | — | R4-BR9 |

### Money, visits, escalations

| Action | AGENT | L2 | L1 | EXEC | Rule |
|---|---|---|---|---|---|
| Ask if cash is permitted, before the agent takes it (O107) | ✓ own | — | — | — | R9-BR3 |
| Confirm or reject a cash deposit (O32) | — | ✓ own branch | — | — | R10-BR5 (§5 Q2) |
| Pending-payments list (W08) | own "payment pending" | ✓ | ✓ view | totals only | R10-BR6 |
| Review flagged visits, `ACCEPTED` / `QUERIED` (W09) | — | ✓ | — | — | [[R06 Visit and Location Tracking\|R6]]-BR9 |
| List escalations and disputes (O14) | — | ✓ | ✓ | — | Base matrix |
| Act on an escalation (O15) | — | ✓ if owner | ✓ if owner | — | [[R11 Promise-to-Pay and Escalation\|R11]]-BR6 |
| Resolve a dispute (O16) | — | ✓ if owner | ✓ if owner | — | R11-BR8 |

### Rules, learning and configuration

| Action | AGENT | L2 | L1 | EXEC | Rule |
|---|---|---|---|---|---|
| Edit compliance rules: window, caps (O17) | — | — | ✓ | — | Base matrix, R15-BR5 |
| Edit the track threshold | — | — | ✓ | — | R3-BR2 |
| Edit the default rule, after the impact preview (O21) | — | — | ✓ | — | [[R18 Default Classification\|R18]]-BR4 |
| Add a portfolio (O104) | — | — | ✓ any L1 | — | [[R22 Mobile-First Auditable Scalable\|R22]]-BR2, AC2 ([[Decision Log]] 2026-12-14) |
| Switch a channel on or off (O18) | — | — | ✓ any L1 | — | R17-BR2 (§5 Q5) |
| Approve or reject a learning proposal (O20) | — | — | ✓ | — | [[R14 Learning Loop\|R14]]-BR5 |
| Draft scorecard weights by hand | — | — | ✓ | — | R14-BR5 |
| Approve another person's hand-drafted weights | — | — | ✓ (a different L1) | ✓ | R14-BR5, R17-BR2 (§5 Q1) |
| Edit fair-score weights and penalties | — | — | ✓ | — | [[R13 Agent Leaderboard\|R13]]-BR1 |
| Edit message templates | — | — | ✓ | — | R17-BR2 (§5 Q4) |
| "Run learning job now" (demo mode) | — | — | ✓ | — | R17-BR2 (§5 Q4) |
| Sentiment "Run now" (demo mode) | — | — | ✓ | — | R17-BR2 (§5 Q4) |
| Lender settings (W19): unit costs, dispute owners, far-visit distance, cash limit, retention (role ranks are fixed in v1) | — | — | ✓ any L1 | — | R17-BR2 (§5 Q4, Q5) |

### Insight

| Action | AGENT | L2 | L1 | EXEC | Rule |
|---|---|---|---|---|---|
| Dashboard (O2) | own progress (M13) | branch | region, by branch | lender, by region and portfolio | [[R12 Dashboards\|R12]]-BR2 |
| Live map | — | pins of their agents' check-ins | pins of their branches | counts per branch, no pins | R12-BR2 |
| Leaderboard (O23) | own score, rank and the spread; no other names | branch, with names | region list, with names | ✓ view, with names | R13-BR3, BR4 |
| Sentiment (O22) | own cases' person band | branch | region map and lists | lender map, aggregates only | [[R19 Sentiment View\|R19]]-BR5 |
| Audit log and chain check (O24, O25) | — | ✓ | ✓ | ✓ | Base matrix |

### Users, devices and demo

| Action | AGENT | L2 | L1 | EXEC | Rule |
|---|---|---|---|---|---|
| Create, edit, deactivate agents and L2 managers | — | — | ✓ in region | — | R17-BR5 |
| Create or deactivate L1 managers (no edits) | — | — | — | ✓ | R17-BR5, R17-AC6 (§5 Q1; decided 2026-12-09) |
| Grant a role ranked at or above one's own | — | — | — | — | R17-BR5 |
| Revoke an agent's device (W16) | — | — | ✓ | — | R17-BR2 (§5 Q4) |
| Agencies: list, edit, CSV export (W17) | — | — | ✓ | — | R17-BR2 (§5 Q4) |
| Demo inbox (W18), demo mode | — | ✓ | ✓ | — | R17-BR2 (§5 Q4) |
| Seed synthetic data; set simulated time (O43, O44), demo mode | — | — | ✓ | — | R17-BR2 |
| Due-diligence and exit pack export | — | — | ✓ | — | R17-BR2 (§5 Q4) |
| Create the lender's first `EXEC` | — | — | — | — | `SETUP` only, then disabled (R17-BR5) |

## 3. Field masking

Masking is applied in every response, export and phone cache by the reader's role ([[R16 Security and Privacy|R16]]-BR1). Exports are always masked; there is no unmasked pack in v1 (R15-BR9). The phone cache holds masked forms only and never a raw phone number ([[R07 Offline Capability|R7]]-BR4).

| Field | AGENT (own cases) | L2 / L1 (scope) | EXEC | Unmask | Rule |
|---|---|---|---|---|---|
| Borrower phone | **hidden**: never shown; calls go through the bridge | masked `98XXXXXX21` | masked `98XXXXXX21` | L2, L1 with reason | R16-BR1, R17-BR2 |
| Borrower email | masked `a***@g***.com` | masked | masked | L2, L1 with reason | R16-BR1 |
| Borrower name | full | full | initials | — | R16-BR1 |
| Borrower address | full | full | pin code only | — | R16-BR1 |
| Loan account number | last 4 | last 4 | last 4 | L2, L1 with reason | R16-BR1 |
| Recordings, voice notes | own only | play, logged | hidden | — | R16-BR1 |
| Transcripts and typed notes | own cases | full | hidden, like voice notes | — | R16-BR1 (§5 Q6) |
| Sentiment excerpt (`E37.reason`) | masked | masked | masked | — | R19-BR1 |
| Audit payload | — | IDs and masked values only | same | — | R15-BR2 |
| Pin code, state, amounts, DPD, asset tag, score | full | full | full | — | R16-BR1 ("not shown masked") |
| Agent name | own | full | full | — | R13-BR4 (agents never see other agents' names; managers, the Executive included, do) |
| Agent phone | own | full | hidden | — | R16-BR1; stored plain (§5 Q6) |

### Mask formats

From the R16-BR1 examples; the exact character rules are **proposed**:

| Field | Format | Example |
|---|---|---|
| Phone | First 2 and last 2 digits of the 10-digit number, 6 `X` between | `98XXXXXX21` |
| Email | First character of the local part, `***@`, first character of the domain, `***.`, then the top-level domain | `a***@g***.com` |
| Name (EXEC) | First letter of each word, each followed by a full stop | `R. K. S.` |
| Address (EXEC) | The pin code only | `411001` |
| Loan account number | `XXXX` plus the last 4 | `XXXX4821` |

## 4. Enforcement

### Where checks happen

| Layer | Check | Rule |
|---|---|---|
| **API** | Every endpoint declares one named permission. A shared dependency checks: the token is valid; the user is `ACTIVE`; the device is `REGISTERED` (agents); the role holds the permission at its configured rank; the target is in the user's lender and scope. Out of scope → `403`. | R17-BR1, BR4, BR6 |
| **Query** | One shared query helper adds `lender_id` and the scope filter to every read: **AGENT** joins the `ACTIVE` allocation; **L2** `case.branch_id = user.org_unit_id`; **L1** branches whose parent is the user's region, and also every case with no branch (the "Unmapped pin code" list, [[R04 Allocation|R4]]-BR2), whichever region the L1 manages ([[Decision Log]] 2026-12-09); **EXEC** the lender only. No endpoint builds its own scope. | R17-BR3, R22-BR3 |
| **Response** | One serializer masks every personal field by the reader's role (§3). The unmask endpoint returns a single field value, requires a reason, and is audited. | R16-BR1 |
| **Compliance Guard** | Rule-based refusals (window, notice, caps, cash) are separate from role checks. They return `422` naming the rule, not `403` | R15-BR5 |
| **Screen** | Forbidden actions are hidden; actions that need a network are greyed with "Needs network". The server refuses them anyway | R5-BR6, R7-BR2 |
| **Phone** | Holds masked fields only. Offline actions are checked against the cached rule table, then again on sync | R7-BR4, R15-BR5 |
| **Database** | The application's database user may only `INSERT` and `SELECT` audit rows | R15-BR4 |

### Sessions

| Role | Rule | Source |
|---|---|---|
| Web (L2, L1, EXEC) | Access token 15 min, refresh 12 h | R17-BR6 |
| Agent | OTP only when a device is first registered, then a device PIN; refresh 30 days while registered; one active device per agent; registering a new phone revokes the old one | R17-BR6, R07-BR6 |
| Revoked device | On next contact: answered "revoked"; the app deletes its database and key | R07-BR4 |
| Deactivated user | Sessions refused; an agent's cases return to unassigned | R17 §4, R04-BR11 |

### What is audited

From [[R15 Audit and Compliance|R15]]-BR1 and R17-BR4:

| Audited | Not audited |
|---|---|
| Every state-changing command, including each applied sync row and each job's changes | Plain reads of masked data |
| Login, failed login, logout; device registration and revoke | An out-of-scope `403`, **except** an unmask or export attempt |
| Every unmask, with its reason; every recording or voice-note playback | |
| Every evidence-pack, audit or CSV export | |
| Every rule, role, channel and user change | |
| Every Compliance Guard decision on an outbound contact, `ALLOW` and `BLOCK` | |

### Tests

[[R17 Role Permissions|R17]]-AC1 generates one test per cell of §2 (allow, or `403`). R17-AC2 checks the scope rules in §1. R17-AC3 swaps the L1 and L2 ranks and expects their powers to swap with no code change.

## 5. Open questions

- [x] **Q1 Executive writes:** R17-BR2 says the Executive "is read-only everywhere", and R17-AC6 tests that it has "no write action anywhere". But R17-BR5 lets the Executive create and deactivate L1 managers, and R14-BR5 lets it approve another L1's hand-drafted weights. Owner to decide which wins; record it in [[R17 Role Permissions]] and [[Decision Log]]. Also raised in [[User Flows and Screen Inventory#6. Open questions]].
  - **Decided 2026-12-07:** the Executive keeps the two writes (R17-BR5, R14-BR5); R17-BR2 and R17-AC6 reworded to name them as the only exceptions.
- [x] **Q2 Cash deposit by L1:** the base matrix gives O32 to L2 and L1, but R10-BR5 says "the L2 manager of the branch". This matrix follows R10-BR5 (later and more specific). Owner to confirm.
  - **Decided 2026-12-07:** the branch's L2 manager only (R10-BR5).
- [x] **Q3 Do higher ranks inherit lower-rank actions?** R21-BR2 lets L2 record promises and disputes, and R4-BR5 lets L2 edit capacity, but neither names L1. R17-BR1 checks "rank and named permission" without saying whether a higher rank holds every lower permission. Proposed: no inheritance; each cell is explicit.
  - **Decided 2026-12-07:** no inheritance; each cell is explicit. Recorded in R17-BR2.
- [x] **Q4 Unnamed owners:** no note names the role for:
  - W19 lender settings (unit costs, dispute owners, far-visit distance, cash limit, retention, role ranks);
  - message templates;
  - W17 agencies;
  - W18 demo inbox;
  - device revoke;
  - the "Run now" buttons;
  - the due-diligence and exit pack.

  The (p) cells propose L1, by analogy with the base matrix's rules row. A **lender-wide** setting owned by a **regional** L1 is itself a question (Q5).
  - **Decided 2026-12-07:** any L1 manager, audited; demo inbox L2 and L1; role ranks fixed in v1. Recorded in R17-BR2.
- [x] **Q5 Lender-wide settings and regional L1s:** channel switches and other per-lender settings affect every region. Which L1 may change them, or should they belong to a role with lender scope?
  - **Decided 2026-12-07:** any L1 manager may change them; every change is an audit event. No new role.
- [x] **Q6 Masking gaps:** R16-BR1 lists agent name and phone, and transcripts, as personal, but gives no masking rule for them or for typed notes. The (p) cells in §3 are proposals.
  - **Decided 2026-12-07:** the cells in §3 are accepted: transcripts and typed notes hidden from the Executive; agent phone shown to managers only, stored plain. Recorded in [[R16 Security and Privacy|R16]]-BR1.
- [x] **Q7 Leaderboard names for the Executive:** R13-BR4 says "managers see names". Is the Executive a manager for this rule?
  - **Decided 2026-12-07:** yes, the Executive sees names. Recorded in [[R13 Agent Leaderboard|R13]]-BR4.

Vault-wide questions go in [[Open Questions]].
