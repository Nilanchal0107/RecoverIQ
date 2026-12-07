---
type: technical-doc
doc: 4
status: locked
owner: AI
updated: 2026-12-07
tags: [technical]
---

# Design System

> **Status: locked (written by AI on 2026-12-06; §6 settled 2026-12-07). Locked by the owner on 2026-12-07 ([[Decision Log]]).** Any remaining **proposed** marker was accepted at lock (lock grilling Q56). Rules: [[Conventions]]. The colours, sizes and components below are design decisions this document makes. Each one cites the requirement rule or research finding behind it. Outside facts are in [[UX Guidelines Research]], which is not locked yet. Contrast ratios were computed by AI on 2026-12-06 with the WCAG relative-luminance formula.

**What it settles:** Colours, type and components, so all screens match.

**Written from:** [[Wireframes]] · [[User Flows and Screen Inventory]] · [[UX Guidelines Research]]

**Design input:** the team's `ui-ux-pro-max` design-guidance tool was run on 2026-12-06. This document adopts its recommendations except where noted:

| Adopted | Not adopted |
|---|---|
| App Shell pattern: sidebar, filter bar, data table, detail panel | Its dark-first palette and "avoid light mode" rule. Agents work outdoors, where light backgrounds with dark text read better ([[UX Guidelines Research]] finding 4) |
| Minimal "Swiss" style with high-contrast neutral surfaces | |
| Dense layout for the web, standard density for the phone | |
| 48 dp touch targets | |
| No emoji as icons; colour never the only cue | |
| Visible focus; reduced motion respected | |
| | Its Fira Code / Fira Sans fonts. They do not cover Devanagari |

## 1. Principles

1. **The agent is never blocked by the network.** Sync state is always visible ([[R07 Offline Capability|R7]]-BR9).
   - Offline is shown calmly, not as an error, with a line saying the work will be sent later ([[UX Guidelines Research]] finding 5).
   - Buttons that need a connection are greyed with "Needs network", never hidden (R07-BR2).
2. **Every block explains itself.** A refused action shows what was refused, the rule ID (`CR-01` …) and what to do next ([[R15 Audit and Compliance|R15]]-BR5). It never shows a bare "Error".
3. **Masked by default.** A personal field shows the masked form in [[R16 Security and Privacy|R16]]-BR1. Unmasking is a deliberate, logged action with a reason (L2 and L1 only).
4. **Words with icons.** Every icon button also has a visible word, because some users memorise icons they cannot read ([[UX Guidelines Research]] finding 3). An icon without a word is used only where a text label sits beside it.
5. **Colour is never the only cue.** Every status has an icon and a word as well as a colour (finding 8; the `ui-ux-pro-max` "color-only" rule).
6. **Honesty badges are always on.** These labels appear wherever they apply, never hidden by layout:
   - "Synthetic data" ([[R01 Case Intake|R01-BR9]]);
   - "Test mode" (payments);
   - "Simulated time" ([[R23 Prototype and Pilot-to-Scale|R23-AC3]]);
   - "AI" or "Rules" on each model output ([[R24 AI-Driven Approach|R24-BR2]]).
7. **Light on a budget phone.** Review themes report heating and battery drain on cheap phones ([[Field App Review Themes]] theme 3). So the agent app keeps to:
   - the system font (no downloaded font);
   - no decorative animation;
   - virtualised lists;
   - one map, only on check-in.
8. **Dense on the web, roomy on the phone.** Managers scan many cases at once, so the web uses dense tables. Agents use one hand outdoors, so the phone uses large targets and one main action per screen ([[02 UX Brief#Personas recap (UX traits)|02 UX Brief]]).
9. **Accessibility baseline.**
   - **Web:** WCAG 2.2 AA, which includes 24 px minimum targets (finding 2), full keyboard use and a visible focus ring.
   - **Agent app:** TalkBack labels on every control. The layout must survive Android's largest font size without clipped text.

## 2. Colour and type

### Colour tokens

Every text colour meets WCAG AA (4.5:1) against the background it is used on; the ratio is listed.

| Token | Value | Use | Contrast |
|---|---|---|---|
| `--bg` | `#f6f6f3` | Page background | |
| `--surface` | `#ffffff` | Cards, tables, phone screens | |
| `--surface-2` | `#fafaf8` | Inputs, table header | |
| `--line` | `#e6e5e0` | Dividers (decorative) | |
| `--line-control` | `#8a8f8c` | Input and checkbox borders | 3.29:1 on white (WCAG 1.4.11 asks for 3:1) |
| `--ink` | `#1b1d1c` | Main text | 16.95:1 on white |
| `--ink-2` | `#4a4f4d` | Secondary text | 8.34:1 on white |
| `--ink-3` | `#5f6562` | Hints and captions; **web only** | 5.96:1 on white, 5.50:1 on `--bg` |
| `--brand` | `#0f3d3e` | Sidebar, primary buttons, focus ring base | White on it 11.95:1 |
| `--brand-2` | `#1d5c5e` | Primary hover; focus ring | 7.65:1 on white |
| `--brand-soft` | `#e6efee` | Selected row, active nav | Brand on it 10.21:1 |
| `--accent` | `#a8561c` | Attention dot, links needing notice | 5.23:1 both ways with white |
| `--ok` / `--ok-soft` | `#276843` / `#e7f2ea` | Paid, confirmed, sent | 5.81:1 on soft |
| `--warn` / `--warn-soft` | `#8a5508` / `#fbf1df` | Provisional, flagged, honesty badges | 5.54:1 on soft |
| `--bad` / `--bad-soft` | `#b2412f` / `#f8e8e4` | Blocked, failed, broken, High risk | 4.78:1 on soft |
| `--info` / `--info-soft` | `#3a5f8f` / `#e8eef6` | In progress, pending, digital track | 5.60:1 on soft |

**Agent app text rule:** text on the phone uses only `--ink` and `--ink-2` (both above 7:1), never `--ink-3`. A practitioner guide recommends 7:1 or more outdoors (finding 4, ⚠ practitioner opinion), and both tokens meet it. Status words sit on their soft background in the status colour, as on the web.

**Dark mode:** not in v1. See §6.

### Status, risk and flag colours

Each value is shown as an icon, a word and a colour. Icons are from Lucide (§4).

| Thing | Value | Colour | Icon | Word shown |
|---|---|---|---|---|
| Case status ([[R21 Shared Case Record\|R21]]-BR1) | `OPEN` | neutral (`--ink-2` on `--surface-2`) | `circle` | Open |
| | `IN_PROGRESS` | info | `loader` (static) | In progress |
| | `PTP` | info | `calendar-check` | Promised |
| | `DISPUTED` | warn | `message-square-warning` | Disputed |
| | `PAID` | ok | `circle-check` | Paid |
| | `CLOSED` | neutral | `archive` | Closed |
| Risk band ([[R02 Risk Scoring and Ranked Queue\|R2]]-BR4) | High | bad | `chevrons-up` | High · 82 |
| | Medium | warn | `chevron-up` | Medium · 55 |
| | Low | ok | `minus` | Low · 21 |
| Track ([[R03 Channel Decision\|R3]]) | `FIELD` | brand | `map-pin` | Field |
| | `DIGITAL` | info | `send` | Digital |
| | pinned | adds `pin` | `pin` | Pinned by … until … |
| Bucket (R01-BR4) | SMA-0, SMA-1, SMA-2, NPA | neutral outline; NPA in bold | none | the bucket name |
| Default flag ([[R18 Default Classification\|R18]]-BR5) | set | bad outline | `flag` | Default |
| Visit flags ([[R06 Visit and Location Tracking\|R6]]) | `FAR`, `MOCK_LOCATION`, `CLOCK_MISMATCH`, no fix | warn | `triangle-alert` | Far from address · Mock location · Clock mismatch · No GPS |
| Guard result ([[R15 Audit and Compliance\|R15]]) | blocked / `FLAGGED_VIOLATION` | bad | `shield-x` | Blocked · Flagged on sync |
| | warning | warn | `shield-alert` | the warning text |
| | passed | ok | `shield-check` | Passed |
| Payment ([[R09 Payment Collection and Receipt\|R9]], [[R10 Payment Confirmation\|R10]]) | provisional | warn | `hourglass` | Provisional |
| | `CONFIRMED` / final | ok | `circle-check` | Confirmed |
| | `REJECTED` | bad | `circle-x` | Rejected |
| Promise ([[R11 Promise-to-Pay and Escalation\|R11]]) | open, `KEPT`, `PARTIALLY_KEPT`, `BROKEN` | info, ok, warn, bad | `calendar`, `calendar-check`, `calendar-minus`, `calendar-x` | Due 12 Dec · Kept · Part kept · Broken |
| Sync ([[R07 Offline Capability\|R7]]) | offline | neutral (not bad) | `cloud-off` | Offline — saved on phone |
| | pending | info | `upload` | 3 to send |
| | failed | bad | `circle-alert` | 1 failed |
| | sent | ok | `cloud-check` | All sent |
| Model output ([[R24 AI-Driven Approach\|R24]]-BR2) | AI / rules | info / neutral | `sparkles` / `list-checks` | AI · model v2 / Rules |

### Chart colours

Charts use the Okabe–Ito palette (finding 8), in an order that puts the colours with at least 3:1 contrast on white first:

1. `#0072B2` blue (5.19:1)
2. `#D55E00` vermillion (3.87:1)
3. `#009E73` bluish green (3.42:1)
4. `#CC79A7` reddish purple (3.06:1)

Orange, sky blue and yellow (below 3:1) are used only as fills with an outline and a direct label.

**Sentiment** ([[R19 Sentiment View|R19]]) is a diverging scale: Negative `#D55E00`, Neutral `#8a8f8c`, Positive `#0072B2`. It never uses red and green together. Every series carries a direct label or a legend with its values, and each chart can be shown as a table.

### Type

| | Web app | Agent app |
|---|---|---|
| Latin font | Inter, self-hosted | System font (Roboto); nothing downloaded |
| Devanagari | `Noto Sans Devanagari` as fallback after Inter. Borrower names and notes can be in Devanagari ([[R01 Case Intake\|R1]] §5, [[R20 Borrower Note Capture\|R20]]-BR1) | Android's built-in Noto Devanagari |
| Numbers | `font-variant-numeric: tabular-nums` in tables and KPIs | `fontVariant: ['tabular-nums']` |
| Code-like values (case ID, `seq`, hash, rule ID) | JetBrains Mono, 12.5 px | System monospace |

| Step | Web (px) | Agent app (sp) | Use |
|---|---|---|---|
| caption | 12 | 14 | Time stamps, helper text. Nothing smaller anywhere |
| small | 13 | — | Table secondary line |
| body | 14 | 16 | Tables and UI text (web); all body text (phone) |
| input | 16 | 16 | Form fields and long text |
| title-3 | 16 semibold | 18 semibold | Card and row titles |
| title-2 | 20 semibold | 20 semibold | Screen titles |
| title-1 | 24 semibold | — | Page titles |
| figure | 28 semibold | 28 semibold | KPI numbers; amount due on the case screen |

**Line height:**
- **Latin:** 1.45.
- **Hindi and Marathi:** 1.6, so vowel signs above and below the line are not clipped. This is a decision; no published number was found (finding 6), and it is to be checked on the phone ([[UX Guidelines Research#Open questions]]).
- **Agent app:** never sets a fixed line height on a text box, because Android's font scaling must be able to grow it.

## 3. Spacing and layout

**Spacing scale** (4-point grid): `--space-1` 4 · `--space-2` 8 · `--space-3` 12 · `--space-4` 16 · `--space-5` 24 · `--space-6` 32 · `--space-7` 48. Use only these values.

| | Web app | Agent app |
|---|---|---|
| Design width | 1280 px; supported 1024 px and up for editing, 375 px and up for reading | 360 dp; checked at 320 dp |
| Grid | Sidebar 232 px + fluid content, max 1360 px, 12 columns, 24 px gutter | One column, 16 dp side margins |
| Touch / click target | 32 px buttons, never below 24 × 24 px (finding 2) | 48 × 48 dp minimum, 8 dp apart (finding 1). Main actions 56 dp tall |
| Table row | 40 px (32 px compact) | Not used; lists of cards instead |
| Radius | 8 px; 999 px for pills | 8 dp; 999 dp for pills |
| Depth | 1 px borders; shadow only on popovers and dialogs | 1 dp borders; elevation only on the bottom action bar and dialogs |

**Phone layout rules:**
- **Thumb reach:** the main action of a screen sits in a fixed bottom bar, in reach of the thumb.
- **Safe areas:** headers, the tab bar and bottom bars respect the phone's safe areas. Content scrolls clear of fixed bars.
- **Orientation:** portrait only in v1.

**Motion:**
- **Durations:** 150 ms for small state changes and 200 ms for panels and dialogs. Exits are faster than entries.
- **Live status change on W04:** the status badge background fades over 1 s ([[R21 Shared Case Record|R21]]-BR7).
- **Agent app:** no list or decorative animation.
- **Reduced motion:** every animation is removed and the end state shows at once.

## 4. Components

**One component per job:** build each component below once and reuse it on every screen. Icons are from Lucide: `lucide-react` on the web, `lucide-react-native` on the phone. Sizes are 20 px on the web and 24 dp on the phone, stroke 2. Decorative icons beside a word are hidden from screen readers.

| Component | Variants | States | Use it for | Do not |
|---|---|---|---|---|
| **Button** | primary (brand), secondary (outline), ghost, destructive (bad) | default, hover, pressed, focus, disabled, loading (spinner + same label), **needs-network** (greyed, `cloud-off` + "Needs network") | One primary per screen or dialog; verbs: "Check in", "Record promise", "Confirm deposit" | Icon-only buttons; hiding an action because the phone is offline (R07-BR2) |
| **Status badge** | one per row of the §2 status table | static | Case, payment, promise, sync status | Colour without the word |
| **Score** | band chip + number + "AI"/"Rules" chip | | Queue rows, case header | A score without its reasons nearby |
| **Reason list** | 1–3 lines, each from a fixed template with its number ([[R02 Risk Scoring and Ranked Queue\|R2]]-BR5) | | Case header (web and phone) | Reasons that mention place |
| **Block banner** | bad (blocked), warn (warning), info (read-only) | dismissable only for warnings | Example: "Blocked: outside the contact window 08:00–19:00. Rule `CR-01`. Next allowed: tomorrow 08:00." | Generic "Action failed" |
| **Honesty badge** | Synthetic data · Test mode · Simulated time (banner) · Demo account | always visible | Top bar (web), header (phone), every export | Hiding it on small screens |
| **Sync indicator** | compact (worklist header), full (M12) | offline, pending n, failed n, all sent; "Last synced hh:mm" | Agent app on every screen that shows synced data (finding 5) | Showing offline in red |
| **Masked value** | phone, email, account no., name, address per [[R16 Security and Privacy\|R16]]-BR1 | masked; unmasked (L2/L1, after reason, logged) | Any personal field | Raw values in tables or exports |
| **Data table** (web) | default, compact; sticky header; column sort; row select for bulk actions | loading skeleton rows, empty, error | Queue, allocation, escalations, audit | Wide tables on phone width (they turn into cards below 768 px) |
| **Case card** (phone) | worklist row: name, locality + pin, bucket + DPD, amount, band + first reason, status, chips ([[R05 Agent Mobile App\|R5]]-BR2) | normal, unsent-badge, not-visitable (sunk, with chip), read-only | M02 | More than one tap target per card besides the card itself |
| **Chip** | "Visitable from 14:30", "Due today", "Broken", "Pinned" | | Time or state hints on cards and headers | Long sentences |
| **Timeline item** | call, visit, nudge, payment, promise, dispute, note, reassignment, Guard result | newest first ([[R05 Agent Mobile App\|R5]]-BR4) | W04, M03 | Hiding blocked attempts; they are part of the record |
| **KPI tile** | figure + label + "as of hh:mm" + trend | loading, empty | W02 | A number that does not open its cases ([[R12 Dashboards\|R12]]-BR4) |
| **Form field** | text, amount (₹, en-IN), date, select, radio list, toggle, file | default, focus, filled, error (message below the field), disabled | All forms. Label always visible; helper text under it; errors checked when the user leaves the field, and on submit an error summary that links to each field | Placeholder as the only label |
| **Outcome picker** (phone) | two steps: who was reached → result ([[R05 Agent Mobile App\|R5]]-BR7) | Result step appears only for borrower or guarantor | M06 | A long single dropdown |
| **Confirm dialog** | standard, destructive | | Confirm allocation, reject deposit, approve proposal, deactivate user, reassign | Confirming routine, reversible actions |
| **Reason dialog** | reason code list + optional text | | Track override (R03-BR4), unmask (R16-BR1) | Free text only |
| **Toast** | success, info | auto-hide after 4 s; stays while hovered or focused | "Promise saved — will send when online" | Errors (use a banner or field error) |
| **Empty state** | icon + one line + one action | | Every list ([[User Flows and Screen Inventory#5. Empty, error and offline states]]) | A blank area |
| **Skeleton** | rows, tiles | shown after 300 ms of waiting | Web lists and tiles | Spinners on whole pages |
| **Map** | web field map (Leaflet + OSM attribution); phone: one pin with accuracy circle | | W02 map, W09, M04 | Offline tile caching (OSM policy, [[R07 Offline Capability\|R7]] §5) |
| **Hash line** | short hash + "verified" / "failed at seq n" | | W14, evidence pack, leaderboard drill-down | Long full hashes in the main view |
| **Chart** | bar, stacked bar (ageing), line (trend), choropleth (sentiment) via Recharts and Leaflet | loading, empty, "too few to show" | W02, W12, W13 | Pie charts for more than 3 parts; colour without labels |

## 5. Language

### Borrower-facing text (B01, B03)

- **Tone:** plain, polite and specific. Say what is due, how to pay and whom to contact, with one action per message. Plain, action-focused letters raised repayment in one trial and made no difference in another (finding 9). We adopt the style because the rules require it, not as a claim of lift.
- **Must contain** (R08-BR5):
  - amounts split into principal, interest and penal charges ([[Compliance Rules Register#CR-16 Penal charge transparency and no capitalisation|CR-16]]);
  - the payment link;
  - the loan number masked to its last 4 digits;
  - the Grievance Redressal Officer footer ([[Compliance Rules Register#CR-07 Grievance mechanism|CR-07]]).
- **Never:**
  - threats, shame, or mention of family, employer or neighbours ([[Compliance Rules Register#CR-06 No harsh methods|CR-06]]);
  - any hint of the debt to someone other than the borrower ([[Compliance Rules Register#CR-17 Agent ID, authorisation and customer confidentiality|CR-17]]);
  - requests for ID or bank numbers ([[Compliance Rules Register#CR-20 Digital-lending pre-contact agent disclosure and data minimisation|CR-20]]).
- **Language:** the borrower's preferred language ([[Compliance Rules Register#CR-15 Vernacular borrower communication|CR-15]]). Hindi and Marathi texts wait on the native-speaker check (`OQ-12`); until then the demo may run in English (R08-BR5).
- **Example** (English `REMINDER`; approved 2026-12-07, kept in [[R08 Digital Nudges|R8]]-BR5):

  > Dear Asha, ₹4,250 is overdue on your loan ending 4821 (principal ₹3,900, interest ₹350). Pay securely here: {link}. Questions or a complaint? Grievance Officer, {name}, {phone}. — {Lender}

### Interface text (agent and manager)

- **Words:**
  - Plain words in sentence case.
  - Buttons start with a verb.
  - The agent app says "Promise" rather than "PTP" and "Days overdue" rather than "DPD". Agreed terms are in [[Domain Language]].
- **Messages:**
  - Errors say what happened and what to do next.
  - Blocks follow one pattern: *Blocked: {reason}. Rule {ID}. {What to do next}.*
- **Languages:** the agent app is in English, Hindi and Marathi, chosen by the agent ([[R05 Agent Mobile App|R5]]-BR8).
  - The language picker shows each language in its own script: English · हिन्दी · मराठी.
  - All strings live in resource files, so no text is built into images or code.
  - Plurals use ICU message format.
  - Layouts allow text to wrap and grow; no button has a fixed width.
- **Score reasons** come in the same three languages from fixed templates (R02-BR5).

### Numbers, dates and times

- **Money:** `₹` with Indian grouping from `Intl.NumberFormat('en-IN')`, for example ₹1,23,456 (finding 7).
  - Dashboards may shorten to ₹12.4 L or ₹3.2 Cr with our own helper, with the full value in the tooltip.
  - Case and receipt screens always show the full value.
- **Digits:** Western digits (0–9) in all three languages, so amounts read the same on the phone, the receipt and the bank statement.
- **Dates:** written out as `12 Dec 2026`, never `12/12/26`, to avoid day-month confusion. Month names follow the app language.
- **Times:** 24-hour on the web, in the audit log and in rule text, matching the rules (`08:00–19:00`, [[Compliance Rules Register#CR-01 Contact window|CR-01]]). The agent app follows the phone's 12- or 24-hour setting. Every audit time shows its time zone (IST).

## 6. Open questions

- [x] **Dark mode:** left out of v1, against the design tool's suggestion, because of outdoor use (finding 4). Revisit after the midday outdoor test in [[UX Guidelines Research#Open questions]].
  - **Decided 2026-12-07:** not in v1 (lock grilling Q40).
- [x] **Hindi and Marathi line height:** 1.6 is a starting value. Confirm on the lowest-spec phone during the wording sessions (`T-09` in [[Build Plan]]).
  - **Decided 2026-12-07:** moved to [[Build Plan]] §3 `T-09` (wording sessions on the lowest-spec phone).
- [x] **Example template wording (§5):** approve or replace the wording, then add the approved texts to [[R08 Digital Nudges]] as the template home.
  - **Decided 2026-12-07:** English approved and added to [[R08 Digital Nudges|R8]]-BR5; Hindi and Marathi wait on `OQ-12`.

Vault-wide questions go in [[Open Questions]].
