---
type: technical-doc
doc: 2
status: locked
owner: AI
updated: 2026-12-07
tags: [technical]
---

# User Flows and Screen Inventory

> **Status: locked (written by AI on 2026-12-06 from locked requirement notes; §6 settled 2026-12-07). Locked by the owner on 2026-12-07 ([[Decision Log]]).** Any remaining **proposed** marker was accepted at lock (lock grilling Q56). Rules: [[Conventions]]. The screens and who may use them come from the locked requirement notes. Usability choices cite [[UX Guidelines Research]], which is not locked yet. Where this note and a requirement note disagree, the requirement note wins.

**What it settles:** Which screens exist, who sees each and how users move between them.

**Written from:** [[Customers Index]] · requirement notes, sections 2, 3 and 5 · [[PRD]] · [[UX Guidelines Research]]

**Draft it replaces:** [[02 UX Brief]] (frozen, not a specification)

**Next:** [[Wireframes]] (what is on each screen) · [[Design System]] (how it looks)

## 1. Roles and platforms

| Role | Persona | Platform | Device | Scope ([[R17 Role Permissions\|R17]]-BR3) |
|---|---|---|---|---|
| `AGENT` | [[P1 Field Recovery Agent\|P1]] | **Agent app**: Android, React Native (Expo) ([[Decision Log]] 2026-12-04) | Budget Android phone, one hand, outdoors, weak signal ([[02 UX Brief#Personas recap (UX traits)\|02 UX Brief]]) | Own active cases, plus read-only copies of cases reassigned away |
| `L2` | [[P2 Level-2 Manager\|P2]] | **Web app**: React + Vite | Laptop; phone for quick checks | Own branch |
| `L1` | [[P3 Level-1 Manager\|P3]] | Web app | Laptop | Own region |
| `EXEC` | [[P4 Executive\|P4]] | Web app | Laptop or tablet | Whole lender, read-only, masked ([[R17 Role Permissions\|R17]]-BR2) |
| Borrower | [[P5 Borrower\|P5]] | **No login.** Receives messages, pays on the Razorpay-hosted page, opens a receipt link | Any phone | Their own receipt only |
| Setup account | (none) | Web app, once per lender | Laptop | Creates the first `EXEC` user, then is disabled ([[R17 Role Permissions\|R17]]-BR5) |

- **Ranks:** the seniority of `L1` over `L2` is [[Assumptions#AS2 Manager seniority|AS2]]. Ranks are configuration (R17-BR1), so screens test a permission, never a role name.
- **No borrower portal:** [[Differentiator Register#D6 Borrower Self-Cure Page|D6]] waits on `S1`.
- **Phone-size web:** the web app works down to 375 px wide for reading (dashboard, case detail, escalations). Editing screens need 1024 px or wider ([[Wireframes#1. Conventions]]).

## 2. Screen inventory

The **Draft** column maps each screen to the draft ID in [[02 UX Brief#Screen inventory]]. That is the ID [[Traceability Matrix]] uses until it is updated. Screens marked **new** fill a gap in [[Traceability Matrix#2. Gaps]] (`G1`–`G16`). **Polish:** **P** = must look polished in the demo, **R** = can stay rough ([[02 UX Brief#Demo constraints]], [[R23 Prototype and Pilot-to-Scale|R23]]-BR1).

### Web app (`W`)

| ID | Draft | Name | Roles | Requirements | Polish |
|---|---|---|---|---|---|
| W01 | S1 | Sign in | L2, L1, EXEC, setup | R16, R17 | R |
| W02 | S2 | Dashboard | L2 (branch), L1 (region), EXEC (lender) | R12, R19, R22 | P |
| W03 | S3 | Case queue | L2, L1, EXEC (read) | R2, R3, R18, R21 | P |
| W04 | S4 | Case detail | L2, L1, EXEC (read, masked) | R2, R3, R8–R11, R15, R16, R18–R21 | P |
| W05 | S5 | Allocation board, with "Needs attention" and confirm | L2, L1 | R4, R15 (`G2`) | P |
| W06 | **new** | Branch pin codes: upload, plus the "Unmapped pin code" list | L1 | R4 (`G1`) | R |
| W07 | S6 | Escalations and disputes | L2, L1 | R11, R15 | P |
| W08 | **new** | Pending payments: confirm or reject cash deposits | L2 (act), L1 and EXEC (view) | R9, R10 (`G8`) | P |
| W09 | **new** | Visit review | L2 | R6 (`G5`) | R |
| W10 | S7 | Compliance rules | L1 | R8, R15, R22 | P |
| W11 | S8 | Scoring, tracks, default rule and learning | L1 | R2, R3, R14, R18, R24 (`G3`, `G11`) | R |
| W12 | S9 | Sentiment map and watch-list | L2, L1, EXEC (aggregates) | R19 (`G15`) | P |
| W13 | S10 | Leaderboard, with the weights editor | L2, L1, EXEC (view); weights: L1 | R13 (`G10`) | P |
| W14 | S11 | Audit log and chain check | L2, L1, EXEC | R15, R16 | R |
| W15 | S12 | Import and demo controls | Import: L2, L1. Seed and simulated time: L1, demo mode only | R1, R23 | R |
| W16 | **new** | Users and devices | L1 (agents and L2 in region), EXEC (L1 users) | R17, R7 (`G6`, `G14`) | R |
| W17 | **new** | Agencies (master list and CSV export) | L1 | R15 (`G12`) | R |
| W18 | **new** | Demo inbox (`SIMULATED` messages) | L2, L1; demo mode only | R8 (`G7`) | R |
| W19 | **new** | Lender settings and exports (unit costs, dispute owners, due-diligence and exit pack) | L1 (any L1; lender-wide, audited) | R12, R11, R16 (`G13`) | R |

### Agent app (`M`)

| ID | Draft | Name | Requirements | Works offline? ([[R07 Offline Capability\|R7]]-BR1, BR2) | Polish |
|---|---|---|---|---|---|
| M01 | S13 | Sign in and unlock (OTP once, then PIN) | R17, R7 | Unlock yes; first sign-in needs network | P |
| M02 | S14 | Worklist | R5, R4, R11, R7, R21 | Yes | P |
| M03 | S15 | Case | R5, R2, R16, R18, R19, R21 | Yes | P |
| M04 | S16 | Visit check-in | R6, R15 | Yes | P |
| M05 | S17 | Call through the bridge | R15, R16 | No ("call when online" reminder) | P |
| M06 | (part of S17) | Log outcome | R5 | Yes | P |
| M07 | S18 | Borrower note (typed or voice) | R20 | Yes | P |
| M08 | S19 | Collect payment (QR / link or cash) | R9 | Cash yes; QR and link need network | P |
| M09 | S20 | Promise to pay | R11 | Yes | P |
| M10 | **new** | Dispute | R11 | Yes | R |
| M11 | **new** | Microfinance meeting attendance | R15 (`G12`) | Yes | R |
| M12 | S21 | Sync | R7, R21 | Yes | P |
| M13 | S22 | My progress | R13 | Last synced copy | R |
| M14 | **new** | My ID card and authorisation letter | R5 (`G4`) | Yes (cached) | P |
| M15 | **new** | Settings (language, about) | R5 | Yes | R |

### Borrower-facing (`B`)

| ID | Draft | Name | Requirements | Built by us? |
|---|---|---|---|---|
| B01 | S23 | Messages: SMS, WhatsApp and email templates | R8, R9, R15 | Yes (template content) |
| B02 | X1 | Payment page | R9 | No: hosted by Razorpay (test mode) |
| B03 | **new** | Receipt page (opened from the receipt link; also shown on the agent's phone for cash) | R9, R10 | Yes |

### Gaps this inventory does not close

`G2`, `G6`, `G9`, `G11`, `G13`, `G16` need operations or entity fields as well as a screen. Those are settled by [[Data Model and Data Dictionary]] and [[API Contracts]]. This note only gives each one a place on a screen.

## 3. User journeys

Each journey runs from trigger to end state. Screen IDs are from §2.

### J1 Demo path

The demo order, and which steps run live, follow [[R23 Prototype and Pilot-to-Scale#5. Approach|R23-BR1]]. That rule replaces the draft J1 in [[02 UX Brief#Journeys]]. [[Demo Script]] gives the words.

```mermaid
flowchart LR
  A["1 · W15 import CSV<br/>re-import: 0 new"] --> B["2 · W03 queue → W04 case<br/>score + reasons, track override"]
  B --> C["3 · B01 nudge on team phone<br/>W10 edit window → W04 blocked"]
  C --> D["4 · M02→M03→M04, M07, M09<br/>airplane mode → M12 sync"]
  D --> E["5 · B02 test payment<br/>W04 PAID live · B03 receipt"]
  E --> F["6 · W15 simulated time<br/>W07 broken promise escalated"]
  F --> G["7 · W02 dashboard · W13 · W12"]
  G --> H["8 · W11 learning proposal<br/>approve → W03 reorders"]
  H --> I["9 · W04 evidence pack<br/>W14 tamper → check fails"]
```

### J2 Agent's offline day

```mermaid
flowchart TD
  U[M01 unlock with PIN] --> W[M02 worklist<br/>cached, Last synced hh:mm]
  W --> C[M03 case]
  C -->|before visitable-from<br/>or outside window| X[Action refused locally<br/>with rule ID]
  C --> V[M04 check-in<br/>GPS or last known, never blocked by GPS]
  V --> O[M06 outcome]
  O -->|PROMISED| P[M09 promise]
  O -->|PAID_NOW| Pay[M08 cash → provisional receipt B03]
  O -->|CLAIMS_PAID / DISPUTE| D[M10 dispute]
  O -->|HARDSHIP| N[M07 note required]
  C -->|Call, offline| R[Call-when-online reminder]
  P & Pay & D & N --> S[M12 sync<br/>pending → sent / failed]
  S -->|REJECTED_REASSIGNED| RO[Case turns read-only, banner;<br/>work goes to the new owner]
```

Rules: [[R05 Agent Mobile App|R5]]-BR5 – BR7, [[R06 Visit and Location Tracking|R6]]-BR3, BR7, [[R07 Offline Capability|R7]]-BR1, BR5, BR6, [[R04 Allocation|R4]]-BR13.

### J3 Borrower pays from a nudge

```mermaid
flowchart LR
  T[Case routed DIGITAL] --> N1[B01 OVERDUE_NOTICE<br/>in borrower's language]
  N1 -->|day 3, 7| N2[B01 REMINDER]
  N1 & N2 --> P[B02 Razorpay page]
  P -->|webhook / poll| C[Payment CONFIRMED]
  C --> R[B01 PAYMENT_RECEIVED + B03 receipt]
  C --> S[Further nudges stop]
  N2 -->|day 14, nothing paid,<br/>no promise| F[Case moves to FIELD → J2]
```

Rules: [[R08 Digital Nudges|R8]]-BR4 – BR6, [[R10 Payment Confirmation|R10]]-BR1, [[R03 Channel Decision|R3]]-BR3.

### J4 Branch manager's day (L2)

```mermaid
flowchart TD
  D[W02 branch dashboard] --> A[W05 run allocation]
  A --> R{Review proposals}
  R -->|confirm| N[Agent notice sent;<br/>visitable from = +24 h]
  R -->|no eligible agent| NA[Needs attention list,<br/>names the failed filter]
  D --> V[W09 visit review<br/>ACCEPTED / QUERIED]
  D --> P[W08 pending cash<br/>confirm with bank ref / reject]
  P -->|reject| E1[Nudges resume; escalates to L1]
  D --> E[W07 escalations and disputes]
  E --> X[Assign next action / resolve]
  E -->|not actioned 3 days| L1[Moves to L1]
```

Rules: [[R04 Allocation|R4]]-BR8 – BR10, [[R06 Visit and Location Tracking|R6]]-BR9, [[R10 Payment Confirmation|R10]]-BR5, [[R11 Promise-to-Pay and Escalation|R11]]-BR5, BR6.

### J5 Regional governance (L1)

```mermaid
flowchart TD
  C[W10 compliance rules] -->|edit, cites rule ID| AU[Audit event]
  S[W11 default rule] -->|impact preview| CF[Confirm → re-evaluate portfolio]
  L[W11 learning proposal] --> RV[Current vs proposed,<br/>validation, fairness check]
  RV -->|approve| Q[Queue reorders]
  RV -->|reject / expires 14 days| X[No change]
  A[W14 audit log] --> VC[Verify chain → pass / fail at seq]
  U[W16 users] -->|create, deactivate, revoke device| AU
```

Rules: [[R15 Audit and Compliance|R15]]-BR3, [[R18 Default Classification|R18]]-BR4, [[R14 Learning Loop|R14]]-BR4, BR5, [[R17 Role Permissions|R17]]-BR5.

## 4. Navigation

### Web app

- **Layout:** a left sidebar and a top bar, the App Shell pattern. The top bar holds case search, the user's role and scope, and the honesty badges ([[Design System#4. Components]]).
- **Who sees what:** each user sees only the items their role may use. An item they may not use is hidden, and the server refuses it anyway ([[R17 Role Permissions|R17]]-BR4).
- **Links:** every screen has its own URL, so a case or a filter can be shared as a link (W04 is `/cases/:id`).

| Sidebar group | Item | L2 | L1 | EXEC |
|---|---|---|---|---|
| Overview | Dashboard W02 | ✓ | ✓ | ✓ |
| Work | Queue W03 | ✓ | ✓ | ✓ (read) |
| Work | Allocation W05 | ✓ | ✓ | |
| Work | Escalations W07 | ✓ | ✓ | |
| Work | Pending payments W08 | ✓ | ✓ (view) | ✓ (view) |
| Work | Visit review W09 | ✓ | | |
| Insight | Leaderboard W13 | ✓ | ✓ | ✓ |
| Insight | Sentiment W12 | ✓ | ✓ | ✓ |
| Governance | Compliance rules W10 | | ✓ | |
| Governance | Scoring and learning W11 | | ✓ | |
| Governance | Audit log W14 | ✓ | ✓ | ✓ |
| Admin | Import W15 | ✓ | ✓ | |
| Admin | Branch pin codes W06 | | ✓ | |
| Admin | Users and devices W16 | | ✓ | ✓ (L1 users) |
| Admin | Agencies W17 | | ✓ | |
| Admin | Settings W19 | | ✓ | |
| Demo (demo mode only) | Demo inbox W18 | ✓ | ✓ | |

**Entry points:**
- After sign-in, L2 and L1 land on the dashboard W02, and EXEC on W02 at lender level.
- A badge count on Escalations and Pending payments shows what needs action.

### Agent app

- **Bottom tab bar, four tabs**, each with an icon and a word ([[UX Guidelines Research]] finding 3): **Cases** (M02) · **Sync** (M12, badge = pending plus failed) · **Progress** (M13) · **Me** (M14 ID card, M15 settings).
- **Case actions:** M03 opens from the worklist and stacks over it. Its actions open as screens on top: M04–M11. Back always returns to M03, then to M02.
- **Entry point:** M01 unlock, then M02. A tap on a notification opens the case it names.

## 5. Empty, error and offline states

The general rules are in [[Design System#4. Components]] (empty state, banner and skeleton). The table lists what is specific to each screen.

| Screen | Empty | Error or blocked | Offline / sync |
|---|---|---|---|
| W02 | "No cases imported yet" + link to W15 | Out-of-scope filter → `403` message, filter reset ([[R12 Dashboards\|R12]]-AC2) | "As of hh:mm", refresh button ([[R12 Dashboards\|R12]]-BR3) |
| W03 | "No open cases match these filters" + clear filters | | |
| W04 | | Blocked action: banner naming the rule ID and its paragraph ([[R15 Audit and Compliance\|R15]]-BR5). Stale edit: `409` → "Someone changed this case. Reload to see it" ([[R21 Shared Case Record\|R21]]-BR9) | Status changes push in live; no reload needed (R21-BR7) |
| W05 | "No unassigned field cases" | No eligible agent → case listed in "Needs attention" with the failed filter ([[R04 Allocation\|R04]]-BR10); manual reassign → `422` names the filter | |
| W06 | "Every pin code is mapped" | Bad CSV rows listed with row number and reason | |
| W07 | "No escalations or disputes" | `409` on a concurrent edit | |
| W08 | "No payments waiting" | Second confirm → `409` "Already confirmed" ([[R10 Payment Confirmation\|R10]]-AC6) | |
| W09 | "No flagged visits" | | |
| W10, W11 | | Out-of-bounds value → `422` next to the field ([[R18 Default Classification\|R18]]-AC4) | |
| W11 | "No pending proposals" | Proposal expired after 14 days → shown as expired | |
| W12 | | Area with `n` < 10 greyed: "too few to show" ([[R19 Sentiment View\|R19]]-BR3) | "Scored by rules" label when the model is down (R19-BR6) |
| W13 | "Not enough cases to rank yet" | Agent with < 5 cases: "not ranked" ([[R13 Agent Leaderboard\|R13]]-BR3) | |
| W14 | | Chain check fails → the failing `seq` row highlighted | |
| W15 | | Missing header → whole file rejected; bad rows listed with row number and reason ([[R01 Case Intake\|R01]]-AC4). Seed with real data present → `409` ([[R23 Prototype and Pilot-to-Scale\|R23]]-AC4) | |
| M02 | "No cases assigned to you" | | Offline banner (calm, not red) + "Last synced hh:mm" ([[R07 Offline Capability\|R07]]-BR9; [[UX Guidelines Research]] finding 5) |
| M03 | | Reassigned → read-only with banner (R04-BR13). Forbidden actions are not shown (R05-BR6) | Actions that need network greyed with "Needs network", never hidden (R07-BR2) |
| M04 | | Before "visitable from" or outside the window → refused with rule ID (R06-BR7) | No GPS fix in 20 s → last known (≤ 10 min) or `NONE`, flagged, never blocked (R06-BR3) |
| M05 | | | Offline → "Call when online" reminder instead of the call |
| M07 | | No consent → recording disabled, typed note only (R20-BR4); "Transcript failed" after 3 tries (R20-BR6) | Audio queued; "Transcript pending" |
| M08 | | Cash ≥ the legal limit refused (R09-BR3); amount outside ₹1 to overdue refused (R09-BR2) | QR and link greyed "Needs network"; cash still works |
| M09 | | Amount or date out of range shown at the field (R11-BR1) | Saved to the outbox |
| M12 | "Everything is sent" | Failed rows listed with their reason and kept (R07-BR5) | Cursor too old → "Full refresh needed", runs after the push (R07-BR7) |
| M13 | "Not ranked yet" | | Shows the last synced copy, dated |
| B03 | | Unknown or expired link → "Receipt not found. Contact the lender's grievance officer" + contact | |

## 6. Open questions

- [x] **W19 owner:** which role edits lender-wide settings (unit costs [[R12 Dashboards|R12]]-BR1, dispute owners [[R11 Promise-to-Pay and Escalation|R11]]-BR8) and exports the due-diligence and exit pack ([[R16 Security and Privacy|R16]]-BR6)? The notes say these are per-lender settings but name no role.
  - **Decided 2026-12-07:** any L1 manager; every change is an audit event ([[R17 Role Permissions|R17]]-BR2).
- [x] **Contradiction in R17:** R17-BR5 lets `EXEC` create and deactivate L1 users, but R17-AC6 says `EXEC` has no write action anywhere. W16 follows R17-BR5 until the owner settles it in [[R17 Role Permissions]].
  - **Decided 2026-12-07:** R17-BR5 wins; R17-BR2 and R17-AC6 now name the Executive's two writes. W16 stands.
- [x] **W13 weights editor:** R13-BR1 makes fair-score weights versioned but does not say who edits them. This note gives it to L1, by analogy with the rule and model decisions row of the role matrix (O17–O21). The owner should confirm in [[R13 Agent Leaderboard]].
  - **Decided 2026-12-07:** L1; recorded in [[R13 Agent Leaderboard|R13]]-BR1.
- [x] **W17 and W18 roles:** R15-BR10 (agency list) and R08-BR8 (demo inbox) name no role. This note uses L1 for W17 and L2 and L1 for W18.
  - **Decided 2026-12-07:** W17 L1; W18 L2 and L1 ([[R17 Role Permissions|R17]]-BR2).
- [x] **New screen IDs:** add `W01`…, `M01`…, `B01`… to the ID table in [[Conventions]] §5. Then switch [[Traceability Matrix]] from the draft `S` IDs, which clash with owner decisions `S1`–`S4`.
  - **Decided 2026-12-07:** added to [[Conventions]] §5; the [[Traceability Matrix]] switches in its own pass.

Vault-wide questions go in [[Open Questions]].
