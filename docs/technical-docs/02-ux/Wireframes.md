---
type: technical-doc
doc: 3
status: locked
owner: AI
updated: 2026-12-17
tags: [technical]
---

# Wireframes

> **Status: locked (relocked by the owner on 2026-12-07 after the web-hosting change in [[Decision Log]]; first lock: written by AI on 2026-12-06; §5 settled 2026-12-07). Locked by the owner on 2026-12-07 ([[Decision Log]]).** Any remaining **proposed** marker was accepted at lock (lock grilling Q56). Rules: [[Conventions]]. What each screen holds comes from the locked requirement rules cited on it. Layout choices follow [[Design System]] and [[UX Guidelines Research]]. Where a wireframe and a rule disagree, the rule wins.

**What it settles:** What is on each screen.

**Written from:** [[User Flows and Screen Inventory]] (screen IDs, roles, states) · requirement notes §3 · [[Design System]]

**Draft it replaces:** [[02 UX Brief]] (frozen, not a specification)

## 1. Conventions

- **Tool:** low-fidelity ASCII wireframes in this note. They cost nothing, show up in diffs, and teammates and AI tools can read them. High fidelity lives only in code, built from [[Design System]].
- **Detail:** every screen marked **P** (polished) in [[User Flows and Screen Inventory#2. Screen inventory]] gets a layout drawing. **R** (rough) screens get an element and action list only.
- **Breakpoints:**
  - **Web:** drawn at 1280 px; editing works from 1024 px; reading from 375 px, where tables turn into cards.
  - **Agent app:** drawn at 360 dp; checked at 320 dp and at the largest system font.
- **Placeholders:**
  - `[Button]` is a button, `(•)` a radio, `[ ]` a checkbox, `▾` a dropdown, `⟳` sync and `⓵` a badge count.
  - Emoji and symbols in drawings (📍 📞 ⚑ ⌛) stand for Lucide icons; no emoji ships ([[Design System#4. Components]]).
  - Names and numbers are synthetic examples.
  - Masked values use the forms in [[R16 Security and Privacy|R16]]-BR1.
- **Shared frame:**
  - **Web:** every screen shows the honesty badges in the top bar. When simulated time is on, a full-width banner sits under the top bar ([[Design System#4. Components]]).
  - **Agent app:** the header shows the sync indicator on every screen.

## 2. Agent app screens

### M01 Sign in and unlock

```
┌──────────────────────────────────┐
│          RecoverIQ               │
│   Synthetic data · Demo account  │
│                                  │
│  Enter your 4-digit PIN          │
│      ●  ●  ○  ○                  │
│  ┌────┬────┬────┐                │
│  │ 1  │ 2  │ 3  │  48 dp keys     │
│  │ 4  │ 5  │ 6  │                │
│  │ 7  │ 8  │ 9  │                │
│  │    │ 0  │ ⌫  │                │
│  └────┴────┴────┘                │
│  Forgot PIN? (needs network)     │
└──────────────────────────────────┘
```

- **First time:** mobile number → OTP → set PIN. This registers the device and revokes any other device ([[R17 Role Permissions|R17]]-BR6). It needs network.
- **After that:** PIN unlock, offline as well. A registered phone stays signed in for 30 days (R17-AC5).
- **Paste:** the OTP field accepts paste and SMS autofill (accessible authentication).

### M02 Worklist

```
┌──────────────────────────────────┐
│ Cases            ☁ Offline · 3 ⟳ │ ← sync indicator (tap → M12)
│ Last synced 09:42                │
│ [Queue order ▾]  [Nearest first] │ ← toggle, default queue order
├──────────────────────────────────┤
│ DUE TODAY                        │
│ ┌──────────────────────────────┐ │
│ │ Ravi K.            ⬆ High 82 │ │
│ │ Hadapsar · 411028     4.2 km │ │
│ │ SMA-2 · 74 days   ₹18,400    │ │
│ │ "Promise of ₹5,000 broken"   │ │
│ │ ◷ Promised · Due today   ⓵   │ │ ← ⓵ = unsent items
│ └──────────────────────────────┘ │
│ ┌──────────────────────────────┐ │
│ │ Sunita P.          ⬆ High 78 │ │
│ │ Kothrud · 411038      6.0 km │ │
│ │ NPA · 96 days     ₹42,150    │ │
│ │ "3 EMIs bounced in 6 months" │ │
│ │ ○ Open                       │ │
│ └──────────────────────────────┘ │
│ …                                │
│ NOT YET VISITABLE                │
│ │ Anil D.  … [Visitable 14:30] │ │
├──────────────────────────────────┤
│ [Cases] [Sync ⓷] [Progress] [Me] │ ← icons + words, 56 dp
└──────────────────────────────────┘
```

- **Rules:** [[R05 Agent Mobile App|R5]]-BR1 (one list, no bucket tabs), BR2 (row content), BR3 (order and the two groups that float to the top).
- **Row action:** tapping the whole card opens M03. A card has no other tap targets.
- **Long lists:** rendered as a virtualised list (`FlatList`).

### M03 Case

```
┌──────────────────────────────────┐
│ ← Ravi K.               ☁ 3 ⟳    │
│ ⚠ Read-only: reassigned to       │ ← only when reassigned (R04-BR13)
│   another agent. Your notes were │
│   passed on.                     │
├──────────────────────────────────┤
│ ⬆ High · 82   Rules              │ ← band + "AI"/"Rules" chip
│ 1. Promise of ₹5,000 broken      │
│ 2. 3 EMIs bounced in 6 months    │
│ 3. 74 days overdue               │
├──────────────────────────────────┤
│ Overdue          ₹18,400         │ figure size
│  Principal ₹16,000 · Interest    │
│  ₹1,900 · Penal ₹500 (late fee)  │ ← CR-16 split
│ SMA-2 · 74 days · ◷ Promised     │
│ Loan ••••4821 · Hindi            │ ← masked; preferred language
│ Address: 12 Shanti Nagar, …      │ ← full for agent (R16-BR1)
│ ⚑ Default    🛈 Sentiment: Low    │ ← flags as word + icon
├──────────────────────────────────┤
│ Timeline (newest first)          │
│ 09:40 Visit · Nobody home  ⓵     │
│ Yesterday SMS reminder · sent    │
│ 2 Dec Promise ₹5,000 · Broken    │
│ [Show all]                       │
├──────────────────────────────────┤
│ [📞 Call] [📍 Check in] [₹ Collect]│ ← 56 dp bottom bar
│ [More ▾: Note · Promise ·        │
│  Dispute · Meeting · Remind me]  │
└──────────────────────────────────┘
```

- **Rules:** [[R05 Agent Mobile App|R5]]-BR4 (contents), BR5 (allowed actions), BR6 (forbidden actions are not shown).
- **Offline:** Call shows greyed with "Needs network" and offers "Call when online" instead ([[R07 Offline Capability|R7]]-BR2).
- **Sentiment:** shows the person's band and reasons only ([[R19 Sentiment View|R19]]-BR4).
- **ID card:** one tap from **Me** (M14).

### M04 Visit check-in

```
┌──────────────────────────────────┐
│ ← Check in · Ravi K.             │
├──────────────────────────────────┤
│ ┌──────────────────────────────┐ │
│ │      (small map: one pin,    │ │
│ │       accuracy circle,       │ │
│ │       pin-code centre ◇)     │ │
│ └──────────────────────────────┘ │
│ Location  GOOD · ±18 m           │ ← band word, not colour only
│ Time      10:05 (GPS)            │
│ Distance  0.6 km from pin centre │
│                                  │
│ ⚠ Far from address (6.2 km)      │ ← warning, never a block
│                                  │
│ [ Check in now ]                 │ ← 56 dp primary
└──────────────────────────────────┘
```

- **Rules:** [[R06 Visit and Location Tracking|R6]]-BR1 (what is captured), BR2 (accuracy bands), BR3 (no fix after 20 s → last known or `NONE`, never blocked), BR7 (window and "visitable from" gates refuse with the rule ID), BR8 (one check-in per 15 min).
- **Permission:** foreground location only ([[R06 Visit and Location Tracking|R6]]-AC1).
- **Next step:** after the check-in, the outcome form (M06) opens.

### M05 Call through the bridge

```
┌──────────────────────────────────┐
│ ← Call · Ravi K.                 │
│                                  │
│ 🛈 This call is recorded and      │ ← recording notice (CR-02)
│   kept for 6 months.             │
│ Number: hidden (bridged call)    │ ← agent never sees it
│                                  │
│      [ Start call ]              │
│                                  │
│ Demo: bridge is simulated        │ ← honesty label (Integration - Telephony)
└──────────────────────────────────┘
```

- **Rules:** [[R15 Audit and Compliance|R15]]-BR5 (bridge required), [[R16 Security and Privacy|R16]]-BR1 (phone never shown to the agent), [[Integration - Telephony]] (mock in the demo).
- **After the call:** the outcome form (M06) opens.

### M06 Log outcome

```
┌──────────────────────────────────┐
│ ← Outcome · Visit                │
│ Who did you reach?               │
│ (•) Borrower   ( ) Guarantor     │
│ ( ) Someone else  ( ) Nobody home│
│ ( ) Address not found ( ) Shifted│
│ ── Result (borrower/guarantor) ──│
│ ( ) Promised to pay  → promise   │
│ ( ) Paid now         → collect   │
│ ( ) Says already paid → dispute  │
│ ( ) Disputes the loan → dispute  │
│ ( ) Call back at [time ▾]        │
│ ( ) Refused   ( ) Hardship (note)│
│ [ Save ]                         │
└──────────────────────────────────┘
```

- **Rules:** codes and the two-step order are [[R05 Agent Mobile App|R5]]-BR7.
- **Labels:** shown in plain words in the app language; the stored value is the code.
- **Someone else reached:** shows the line "Do not discuss the loan" ([[Compliance Rules Register#CR-17 Agent ID, authorisation and customer confidentiality|CR-17]]).

### M07 Borrower note

```
┌──────────────────────────────────┐
│ ← Note · Ravi K.                 │
│ Language  [Hindi ▾]              │ ← default: borrower's language
│ [ ] Borrower agreed to recording │ ← must tick before recording
│                                  │
│        ( ● Record )  0:00 / 2:00 │ ← disabled until consent
│                                  │
│ Or type a note                   │
│ ┌──────────────────────────────┐ │
│ │                              │ │
│ └──────────────────────────────┘ │
│ [ Save note ]                    │
└──────────────────────────────────┘
```

- **Rules:** [[R20 Borrower Note Capture|R20]]-BR2 (language picked first), BR3 (2 min limit), BR4 (consent), BR6 (transcript states: pending, done, failed), BR7 (edit within 7 days).

### M08 Collect payment

```
┌──────────────────────────────────┐
│ ← Collect · Ravi K.              │
│ Overdue ₹18,400                  │
│ ┌─────────────┬────────────────┐ │
│ │  QR / link  │     Cash       │ │ ← segmented control
│ └─────────────┴────────────────┘ │
│ Amount  [ ₹ 5,000      ]         │
│ (QR tab)  [ Show QR ]            │
│   ☁ Needs network (offline)      │
│ (Cash tab) [ Record cash ]       │
│   Cash of ₹2,00,000 or more      │
│   cannot be accepted.            │
│ ─ After cash ─                   │
│ PROVISIONAL RECEIPT  ⌛          │ ← shows B03 content on screen
│ [ Show to borrower ]             │
└──────────────────────────────────┘
```

- **Rules:** [[R09 Payment Collection and Receipt|R9]]-BR1 (modes), BR2 (one active link; ₹1 up to the overdue amount), BR3 (cash limit), BR5 (cash is provisional).
- **Case status:** does not change on cash ([[R21 Shared Case Record|R21]]-BR4).
- **Cash steps:** [Record cash] checks the amount, also with the server if there is a network. Then the agent takes and counts the money and taps [I have the cash: record it]. The receipt comes after that.
- **Test mode:** a "Test mode" badge shows on the QR.

### M09 Promise to pay

```
┌──────────────────────────────────┐
│ ← Promise · Ravi K.              │
│ Amount  [ ₹ 5,000 ]  max ₹18,400 │
│ Date    [ 12 Dec 2026 ▾]         │ ← today … +30 days
│ Borrower's words (optional)      │
│ ┌──────────────────────────────┐ │
│ └──────────────────────────────┘ │
│ 🛈 This replaces the open promise │ ← only if one exists
│ [ Save promise ]                 │
└──────────────────────────────────┘
```

- **Rules:** [[R11 Promise-to-Pay and Escalation|R11]]-BR1.
- **Errors:** shown under the field ([[Design System#4. Components]] Form field).

### M10 Dispute (R)

- **Elements:** a dispute type radio list (`PAID_CLAIM`, `AMOUNT_WRONG`, `NOT_MY_LOAN`, `AGENT_CONDUCT`, `OTHER`, shown in plain words), a note box, and a [Save dispute] button ([[R11 Promise-to-Pay and Escalation|R11]]-BR8).
- **After saving:** the case shows "Disputed" and nudges stop ([[R11 Promise-to-Pay and Escalation|R11]]-BR7). For `AGENT_CONDUCT`, the agent's contact actions disappear for this case.

### M11 Microfinance meeting attendance (R)

- **Shown for:** microfinance cases only.
- **Elements:** meeting date, attended yes or no, and [Save]. The count of missed meetings shows on M03.
- **Home visit:** blocked until 2 missed meetings are recorded ([[R15 Audit and Compliance|R15]]-BR6).

### M12 Sync

```
┌──────────────────────────────────┐
│ Sync                             │
│ ☁ Offline — your work is saved   │ ← calm, not red (finding 5)
│   on this phone and will send    │
│   when you are back online.      │
├──────────────────────────────────┤
│  To send   Sent today   Failed   │
│     3          21          1     │ ← word + number + icon each
├──────────────────────────────────┤
│ FAILED                           │
│ Visit · Sunita P. · 09:12        │
│  Case was reassigned. Your note  │
│  was passed to the new agent.    │
├──────────────────────────────────┤
│ Last synced 09:42                │
│ [ Sync now ]  (Needs network)    │
└──────────────────────────────────┘
```

- **Rules:** [[R07 Offline Capability|R7]]-BR5 (outbox order and retries), BR9 (counts and last-synced time). Failed rows stay listed with their reason and are never dropped.

### M13 My progress (R)

- **Elements:** own fair score, rank as "4 of 9", weekly trend, the spread of scores with no other names, and the events behind the score ([[R13 Agent Leaderboard|R13]]-BR4).
- **Not ranked:** shows "Not ranked yet: fewer than 5 cases" when that applies (R13-BR3).
- **Weights:** the weights version is shown (R13-BR5).

### M14 My ID card and authorisation letter

```
┌──────────────────────────────────┐
│ ← Me                             │
│ ┌──────────────────────────────┐ │
│ │ [photo]  Agent name          │ │
│ │ ID 0042 · Agency name        │ │
│ │ Valid 1 Jan – 31 Mar 2027     │ │
│ └──────────────────────────────┘ │
│ [ Show authorisation letter ]    │ ← full-screen, works offline
│ Language · Settings · About      │
└──────────────────────────────────┘
```

- **Rules:** [[R05 Agent Mobile App|R5]]-BR4 and [[Compliance Rules Register#CR-17 Agent ID, authorisation and customer confidentiality|CR-17]]. Its fields are on `E5`: `photo_ref`, `id_card_no`, `auth_letter_ref`, `authorised_from`, `authorised_until`, with the agency from `agency_id` ([[Data Model and Data Dictionary]]).

### M15 Settings (R)

- **Language:** picker in each language's own script, as English · हिन्दी · मराठी ([[R05 Agent Mobile App|R5]]-BR8).
- **Other items:** app version, device ID, and [Sign out]. Sign-out warns if items are still waiting to send.

## 3. Web screens

### Shared frame

```
┌────────────┬──────────────────────────────────────────────────────────────────┐
│ RecoverIQ  │ [🔍 Search case, loan ••••, name]   Synthetic data · Test mode  L2 ▾│
│            ├──────────────────────────────────────────────────────────────────┤
│ OVERVIEW   │ ⏱ Simulated time: 15 Dec 2026 10:00 (real 06 Dec 14:22) — L1 only │ ← when on
│ Dashboard  ├──────────────────────────────────────────────────────────────────┤
│ WORK       │ Page title                                   [Secondary] [Primary] │
│ Queue      │ Filter bar                                                        │
│ Allocation │                                                                   │
│ Escalat. ⓸ │  content                                                          │
│ Payments ⓶ │                                                                   │
│ …          │                                                                   │
│ Pune branch│                                                                   │
│ Asha (L2)  │                                                                   │
└────────────┴──────────────────────────────────────────────────────────────────┘
```

- **Sidebar:** the items per role are in [[User Flows and Screen Inventory#4. Navigation]].
- **Scope:** the footer of the sidebar shows the user's scope (branch, region or lender).

### W01 Sign in (R)

- **Elements:** email, password (paste and password managers allowed), [Sign in], and an error line for a wrong password or a locked account. Demo accounts carry the "Demo account" badge.
- **Setup account:** after the first EXEC user is created, this screen says the account is disabled ([[R17 Role Permissions|R17]]-BR5).
- **Demo panel (demo mode only):** headed "Synthetic demo data". Lists the demo accounts in [[Seed Data Spec#Demo accounts for judges]] with a [Use] button that fills the form, the judges' agent number for the phone app, and a [Download the agent app (Android)] link to the APK on the latest GitHub Release. A line says the data resets every night ([[Decision Log]] 2026-12-07).

### W02 Dashboard

```
│ Dashboard · Pune branch                 As of 14:20  [⟳ Refresh]  [Period: This month ▾] │
│ ┌────────────┐┌────────────┐┌────────────┐┌────────────┐                               │
│ │Collection  ││Cost per    ││Promises    ││Field visits│  ← KPI tiles; each opens cases │
│ │rate 61.4 % ││recovery ₹84││kept 48 %   ││today 37    │                               │
│ │▲ 3.1 pts   ││demo value  ││            ││            │                               │
│ └────────────┘└────────────┘└────────────┘└────────────┘                               │
│ ┌─ Ageing by bucket (stacked bar) ─────────┐┌─ Live field map ───────────────────────┐ │
│ │ SMA-0 ▇▇▇▇ SMA-1 ▇▇▇ SMA-2 ▇▇ NPA ▇      ││ pins: check-ins (L2) / counts (EXEC)   │ │
│ └──────────────────────────────────────────┘└────────────────────────────────────────┘ │
│ ┌─ Agent performance (top 5, link to W13) ─┐┌─ Sentiment by state (link to W12) ─────┐ │
│ └──────────────────────────────────────────┘└────────────────────────────────────────┘ │
```

- **Rules:** [[R12 Dashboards|R12]]-BR1 (formulas, counting `CONFIRMED` payments only), BR2 (scope per role: EXEC sees counts per branch, not pins), BR3 ("as of" time, refresh every 5 min, live map), BR4 (every number opens its cases).
- **Cost per recovery:** carries "demo value" while unit costs are demo values (`OQ-09`).

### W03 Case queue

```
│ Queue · 1,284 open cases          [Filters: Band ▾ Bucket ▾ Track ▾ Status ▾ Agent ▾] │
│ ┌──┬──────────────┬─────────┬───────────────────────────┬────────┬─────────┬────────┬──────────┬──────────┐
│ │☐ │ Borrower     │ Score   │ Top reason                │ Bucket │ Overdue │ Track  │ Status   │ Agent    │
│ ├──┼──────────────┼─────────┼───────────────────────────┼────────┼─────────┼────────┼──────────┼──────────┤
│ │☐ │ Ravi K.      │⬆High 82 │ Promise of ₹5,000 broken  │ SMA-2  │ ₹18,400 │📍Field │◷Promised │ A. More  │
│ │  │ ••••4821     │ Rules   │                           │ 74 d   │         │ 📌     │          │          │
│ │☐ │ Sunita P. ⚑  │⬆High 78 │ 3 EMIs bounced in 6 months│ NPA    │ ₹42,150 │📍Field │○ Open    │ —        │
│ └──┴──────────────┴─────────┴───────────────────────────┴────────┴─────────┴────────┴──────────┴──────────┘
│ Selected: 2  [Reassign…] [Override track…]                     ‹ 1 2 3 … ›          │
```

- **Order:** score, then days overdue, then overdue amount ([[R02 Risk Scoring and Ranked Queue|R2]]-BR7). `PAID` and `CLOSED` cases are not in the queue.
- **Below 768 px:** each row becomes a card.
- **EXEC:** the bulk actions are hidden.

### W04 Case detail

```
│ ← Queue   Ravi K. · Loan ••••4821 · Two-wheeler · Pune          ◷ Promised  [⋯]          │
│ ┌─ Score ────────────────────┐┌─ Money ─────────────────────┐┌─ Assignment ───────────────┐ │
│ │ ⬆ High 82 · Rules v1       ││ Overdue ₹18,400             ││ 📍 Field · pinned by Asha  │ │
│ │ 1 Promise of ₹5,000 broken ││ P ₹16,000 · I ₹1,900 ·      ││   until 30 Dec  [Override] │ │
│ │ 2 3 EMIs bounced in 6 mo.  ││ Penal ₹500                  ││ Agent A. More · since 2 Dec│ │
│ │ 3 74 days overdue          ││ SMA-2 · 74 d · ⚑ Default    ││ Visitable from 3 Dec 09:00 │ │
│ └────────────────────────────┘└─────────────────────────────┘└────────────────────────────┘ │
│ ┌─ Borrower ────────────────────────────────────────────────┐                              │
│ │ Phone 98XXXXXX21 [Unmask…]  Email a***@g***.com [Unmask…] │  ← reason dialog, logged     │
│ │ Address 12 Shanti Nagar, Hadapsar 411028 · Hindi          │                              │
│ └───────────────────────────────────────────────────────────┘                              │
│ ⛔ Blocked: outside the contact window 08:00–19:00. Rule CR-01. Next allowed: 7 Dec 08:00. │ ← block banner
│ Actions: [Send reminder] [Payment link] [Record cash deposit…] [Evidence pack ⤓]           │
│ ┌─ Timeline ─ [All ▾] ──────────────────────────────────────────────────────────────────┐ │
│ │ 19:02 SMS reminder · ⛔ Blocked (CR-01)                                    seq 10482  │ │
│ │ 09:40 Visit · Nobody home · GOOD ±18 m · A. More                         seq 10471  │ │
│ │ 2 Dec Promise ₹5,000 due 5 Dec · ✕ Broken → call task                    seq 10322  │ │
│ │ 1 Dec Voice note (Hindi) ▶ · transcript · Sentiment Negative · AI v1     seq 10301  │ │
│ └──────────────────────────────────────────────────────────────────────────────────────┘ │
```

- **Rules:**
  - [[R21 Shared Case Record|R21]]-BR7: status changes appear live, with no reload.
  - R21-BR9: a write on a stale version returns `409`.
  - [[R03 Channel Decision|R3]]-BR4: overriding the track needs a reason code.
  - [[R16 Security and Privacy|R16]]-BR1: unmasking needs a reason and is logged.
  - [[R15 Audit and Compliance|R15]]-BR8, BR9: the evidence pack downloads as PDF and JSON.
- **EXEC:** sees a read-only view; the name shows as initials and there is no unmask action.

### W05 Allocation board

```
│ Allocation · Pune branch                                   [Run allocation]          │
│ ┌─ Proposed (not active until confirmed) ──────────┐┌─ Agents ─────────────────────┐ │
│ │ Ravi K. → A. More   (pin ✓ bucket ✓ cert ✓ cap ✓)││ A. More  18/25  Cert ✓       │ │
│ │ Sunita P. → R. Jadhav                            ││ R. Jadhav 25/25 Full         │ │
│ │                    [Discard] [Confirm 42 cases]  ││ S. Pawar 9/25 ⚠ grace ends   │ │
│ └──────────────────────────────────────────────────┘│   in 21 days                 │ │
│ ┌─ Needs attention (3) ─────────────────────────────┐└──────────────────────────────┘ │
│ │ Anil D. · no agent passes: certificate            │                                │
│ │ Meena S. · no activity 7 days → suggest reassign  │                                │
│ └───────────────────────────────────────────────────┘                                │
```

- **Rules:** [[R04 Allocation|R4]]-BR3 (hard filters shown as ticks), BR5 (capacity), BR8 (confirm step), BR9 (confirming sends the notice and sets "visitable from"), BR10 (Needs attention list), BR11 (suggestions only; the system does not move cases itself).
- **Confirm:** opens a dialog with the case count.

### W06 Branch pin codes (R)

- **Elements:** a CSV upload of branch to pin codes, with per-row errors. The "Unmapped pin code" list shows each case and its pin code, with [Assign to branch] ([[R04 Allocation|R4]]-BR2). L1 only.

### W07 Escalations and disputes

```
│ Escalations and disputes      [Type ▾] [Owner: me ▾] [Age ▾]                         │
│ ┌──────────────┬────────────────────────────┬───────┬────────┬───────────────────────┐ │
│ │ Case         │ Reason                     │ Age   │ Owner  │                       │ │
│ │ Ravi K.      │ 2nd broken promise in 60 d │ 1 d   │ Asha L2│ [Next action ▾]       │ │
│ │ Sunita P.    │ Dispute: Agent conduct     │ 6 d ⚠ │ L1     │ [Resolve…]            │ │
│ │ Vikas N.     │ Flagged on sync: CR-01     │ 0 d   │ Asha L2│ [Review]              │ │
│ └──────────────┴────────────────────────────┴───────┴────────┴───────────────────────┘ │
```

- **Rules:** [[R11 Promise-to-Pay and Escalation|R11]]-BR5 (next action), BR6 (moves up a level after 3 days), BR8 (dispute owner by type; 7-day target), [[R15 Audit and Compliance|R15]]-BR5 (`FLAGGED_VIOLATION` from sync).
- **Age column:** shows a warning icon as the target nears.

### W08 Pending payments

```
│ Pending payments · Pune branch                                                        │
│ ┌────────────┬─────────┬──────────┬───────────┬────────────┬──────────────────────────┐ │
│ │ Case       │ Amount  │ Mode     │ Agent     │ Since      │                          │ │
│ │ Ravi K.    │ ₹5,000  │ Cash ⌛  │ A. More   │ 6 Dec 10:12│ [Confirm…] [Reject…]     │ │
│ │ Meena S.   │ ₹2,300  │ Link ⌛  │ —         │ 6 Dec 13:01│ awaiting gateway         │ │
│ └────────────┴─────────┴──────────┴───────────┴────────────┴──────────────────────────┘ │
```

- **Confirm:** asks for a bank reference. A second confirm returns `409`.
- **Reject:** asks for a reason; nudges resume and the payment escalates to L1 ([[R10 Payment Confirmation|R10]]-BR5).
- **Paid too much:** a second list, "Paid too much: refund in the lender's books", with the amount paid and the excess ([[R21 Shared Case Record|R21]]-BR5). W04 shows the same excess as a banner.
- **Who sees what:** follows R10-BR6. L1 and EXEC see the table without the action buttons.

### W09 Visit review (R)

- **Elements:** a list of flagged visits. Each shows a map pin, the pin-code centre, the distance, the accuracy band, and the captured and received times. Buttons: [Accept] or [Query…] with a note ([[R06 Visit and Location Tracking|R6]]-BR9).

### W10 Compliance rules

```
│ Compliance rules · Personal loans ▾                                                   │
│ ┌─ Contact window ─────────────────────────────────────── CR-01 · RBI para 100Y(4) ─┐ │
│ │ From [08:00]  To [19:00]       Last changed by S. Rao, 1 Dec · v3   [Save…]        │ │
│ └────────────────────────────────────────────────────────────────────────────────────┘ │
│ ┌─ Frequency caps (per borrower, all loans and channels) ──────────────── CR-06 ─────┐ │
│ │ Per day [3]  Per week [10]                                                          │ │
│ └────────────────────────────────────────────────────────────────────────────────────┘ │
│ ┌─ Channels ──────────────────────────────────────────────── CR-11 · CR-12 ───────────┐ │
│ │ SMS [on]  WhatsApp [off · opt-in only]  Email [on]                                  │ │
│ └────────────────────────────────────────────────────────────────────────────────────┘ │
```

- **Rules:** [[R15 Audit and Compliance|R15]]-BR5 (the blocks these values feed), [[R08 Digital Nudges|R8]]-BR1 – BR3.
- **Each card:** cites its rule ID and links to [[Compliance Rules Register]].
- **Saving:** creates a new version and an audit event. The save dialog shows the old and new values.
- **Add a portfolio (L1):** a card below the channels with code, name and product (`O104`). The new portfolio gets the default rule rows, default rule and scorecard, and appears in the portfolio picker ([[R22 Mobile-First Auditable Scalable|R22]]-AC2).

### W11 Scoring, tracks, default rule and learning (R)

Four tabs:

1. **Scorecard:** the v1 points, read-only. The model status shows whether an approved v2 model is in use ([[R02 Risk Scoring and Ranked Queue|R2]]-BR2, BR8).
2. **Tracks:** the High-band threshold editor ([[R03 Channel Decision|R3]]-BR2).
3. **Default rule:** the editor with bounds. A required impact preview ("124 cases would change") comes before [Confirm] ([[R18 Default Classification|R18]]-BR4).
4. **Learning:** [Run learning job now] and the proposal list ([[R14 Learning Loop|R14]]-BR4). Each proposal shows:
   - current vs proposed values;
   - one sentence per change;
   - validation figures;
   - how many cases change band and track;
   - the fairness check by state.

   Buttons: [Approve] [Reject]. Hand-drafted weights show "needs a second approver" (R14-BR5).

The hold-out size and its counts are shown here, with no lift figure (R14-BR6).

### W12 Sentiment map

- **Elements:**
  - a state and city choropleth with `n` on each area; areas with `n` < 10 are grey and marked "too few to show";
  - drill-down to the top 3 reasons;
  - a watch-list panel of areas where the Negative share rose 10 points or more.
- **Labels:** the map carries the "demo data" badge and the OSM attribution ([[R19 Sentiment View|R19]]-BR3 – BR6).
- **Colours:** follow [[Design System#Chart colours]].

### W13 Leaderboard

```
│ Leaderboard · This month · Weights v2 (1 Dec)                      [Edit weights…] L1 │
│ ┌────┬────────────┬────────────┬──────────┬───────────┬────────────────────────────┐ │
│ │ #  │ Agent      │ Fair score │ Cases    │ Penalties │                            │ │
│ │ 1  │ A. More    │ 71.4       │ 22       │ 0         │ [Evidence ›]               │ │
│ │ —  │ S. Pawar   │ not ranked │ 4        │ —         │ fewer than 5 cases         │ │
│ └────┴────────────┴────────────┴──────────┴───────────┴────────────────────────────┘ │
│ Evidence drawer: confirmed payments and penalties, each with its audit hash.          │
```

- **Rules:** [[R13 Agent Leaderboard|R13]]-BR1 – BR6.
- **Weights:** editing creates a new version; L1 managers edit them ([[R13 Agent Leaderboard|R13]]-BR1).

### W14 Audit log (R)

- **Elements:** filters (actor, action, case, date), an event table (`seq`, time, actor, action, case, hash), and [Verify chain]. The check shows "Chain verified to seq n" or highlights the failing row ([[R15 Audit and Compliance|R15]]-BR3).
- **Payloads:** never show raw personal data (R15-BR2).

### W15 Import and demo controls (R)

- **Import:** file upload, a column check, then the result as "0 new · 2,000 updated · 3 rejected" with a table of rejected rows ([[R01 Case Intake|R1]]-BR3 – BR8).
- **Demo panel** (L1, demo mode only, [[R23 Prototype and Pilot-to-Scale|R23]]-AC3): [Generate synthetic portfolio], the simulated-time control, [Run sentiment now] and [Run learning job now]. A warning at the control says that a move of 6 months or more deletes recordings, voice notes and old borrower details for good ([[R16 Security and Privacy|R16]]-BR2, [[Decision Log]] 2026-12-17).

### W16 Users and devices (R)

- **Elements:** a user table (name, role, branch, device, last seen, status) with [Add user], [Edit], [Deactivate…] and [Revoke device…] ([[R17 Role Permissions|R17]]-BR5, R17-BR6; [[R07 Offline Capability|R7]]-BR4).
- **Role picker:** lists only roles ranked below the current user.

### W17 Agencies (R)

- **Elements:** agency master table and [Export CSV]. A reminder shows when a change is 7 days old ([[R15 Audit and Compliance|R15]]-BR10, [[Compliance Rules Register#CR-13 Published recovery agency list|CR-13]]).

### W18 Demo inbox (R)

- **Elements:** a list of the messages that did not go out: time, borrower (masked), channel, status (`Simulated`, or `Failed` with its own colour and icon), template key and rendered text. The page is labelled "Demo inbox — not sent" ([[R08 Digital Nudges|R8]]-BR8).

### W19 Lender settings and exports (R)

- **Elements:** unit costs, each labelled "demo value" until `OQ-09` closes; dispute owners by type; the retention periods, longer only ([[R16 Security and Privacy|R16]]-BR2); [Export due-diligence pack]. [Export all data (exit)] waits for `OQ-30`.
- **Role:** any L1 manager; every change is an audit event ([[R17 Role Permissions|R17]]-BR2).

## 4. Borrower-facing screens

### B01 Messages

The template keys, their contents and their language rules are in [[R08 Digital Nudges|R8]]-BR5, and the tone is in [[Design System#5. Language]]. The SMS layout is:

```
Dear {first name}, ₹{amount} is overdue on your loan ending {last4}.
{split if OVERDUE_NOTICE}. Pay: {link}
Grievance Officer: {name}, {phone}. – {Lender}
```

WhatsApp uses the same text as a `UTILITY` template. Email adds the amount split as a small table and the receipt or payment button.

### B02 Payment page

Hosted by Razorpay in test mode; we build nothing here ([[R09 Payment Collection and Receipt|R9]]). The link shows the lender's name, per [[Compliance Rules Register#CR-08 Repayment direct to the lender|CR-08]].

### B03 Receipt page

```
┌──────────────────────────────────┐
│ {Lender}  Payment receipt        │
│ FINAL ✓        No. R-2026-001234 │ ← or PROVISIONAL ⌛ (word + icon)
│ ₹5,000 · UPI · 6 Dec 2026 14:31  │
│ Loan ••••4821 · Ravi K.          │
│ Gateway ID pay_XXXX (digital)    │
│ Collected by A. More · ID 0042   │
│ Dues before payment:             │
│  Principal ₹16,000 · Interest    │
│  ₹1,900 · Penal ₹500             │
│ Questions? Grievance Officer …   │
│ Synthetic data · Test mode       │
└──────────────────────────────────┘
```

- **Contents:** every field is required by [[R09 Payment Collection and Receipt|R9]]-BR4.
- **Device:** the page is readable on any phone, opens without a login, and is reached through an unguessable link.

## 5. Masked data

Masking per role is set by [[R16 Security and Privacy|R16]]-BR1. [[Permissions Matrix]] will hold the full role × action table. This section lists only where masked elements appear.

| Element | Where it appears | Agent | L2 / L1 | EXEC |
|---|---|---|---|---|
| Borrower phone | W04, M05 | never shown (bridge) | `98XXXXXX21`, [Unmask…] | `98XXXXXX21`, no unmask |
| Borrower email | W04 | `a***@g***.com` | masked, [Unmask…] | masked |
| Borrower name | M02, M03, W03, W04, W07, W08, B03 | full | full | initials |
| Address | M03, W04 | full | full | pin code only |
| Loan account no. | M03, W03, W04, B01, B03 | last 4 | last 4, [Unmask…] | last 4 |
| Voice notes and recordings | M03, M07, W04 | own only | play (logged) | none |
| Transcripts | M03, W04 | own cases | full, with version history | none |
| Agent name and phone | W05, W13, M13 | own only; others hidden on M13 | shown | shown |
| Exports (evidence pack, CSV) | W04, W14, W17, W19 | none | masked | masked |
| Messages to AI or speech services | (no screen) | pseudonymised first | | |

Every unmask and every playback writes an audit event (R16-BR1, [[R15 Audit and Compliance|R15]]-BR1).

## 6. Open questions

- [x] **Role decisions:** the roles for W13 weights, W17, W18 and W19 are open in [[User Flows and Screen Inventory#6. Open questions]].
  - **Decided 2026-12-07:** settled: W13 weights L1, W17 L1, W18 L2 and L1, W19 any L1 ([[R17 Role Permissions|R17]]-BR2).
- [x] **ID card photo:** M14's photo and its fields need entity fields on `E5` (gap `G4`), set in [[Data Model and Data Dictionary]].
  - **Decided 2026-12-07:** `E5` gains `photo_ref`, `authorised_from` and `authorised_until` ([[Data Model and Data Dictionary]]).
- [x] **Example text:** B01 example wording waits on the native-speaker check (`OQ-12`) for Hindi and Marathi.
  - **Decided 2026-12-07:** Hindi and Marathi wording moved to `OQ-12` in [[Open Questions]]; English approved ([[R08 Digital Nudges|R8]]-BR5).
- [x] **Phone test:** test every **P** screen on the team's lowest-spec phone, outdoors, and at the largest font size ([[UX Guidelines Research#Open questions]]).
  - **Decided 2026-12-07:** moved to [[Build Plan]] §3 as `T-14`.

Vault-wide questions go in [[Open Questions]].
