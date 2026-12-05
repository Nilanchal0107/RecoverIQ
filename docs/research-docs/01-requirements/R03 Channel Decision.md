---
type: requirement
id: R03
priority: must
status: locked
owner: AI
updated: 2026-12-06
tags: [requirement]
---

# R03 Channel Decision

> **Status: researching (drafted by AI, pending teammate review).** Pre-filled on 2026-11-13 from the frozen [[Research Report]]. The "current plan" below is a draft until this note is `locked`. How to fill it in: [[Conventions]].

## 1. What the problem statement says

> "route high-risk cases to a field agent and low-risk cases to the digital self-cure track" (Core)

Source: [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope]], verbatim text in [[Original-Problem-Statement]].

**Our reading:** The score decides which track a case goes to: high-risk cases to a field agent who visits, low-risk cases to the digital [[G4 Collecting the Money#Self-Cure|self-cure]] track where reminders and payment links let the borrower pay without a visit [[Original-Problem-Statement]]. The Essentials table says "self-care"; it means self-cure [[Research Report#1. Problem decoded|Research Report §1]]. See [[G4 Collecting the Money#Channel Decision|channel decision]]. **Why it matters:** field visits are the most expensive channel, and the statement names high [[G6 Measuring Collections#Cost-to-Collect|cost-to-collect]] and "inefficient field efforts" as the problem [[Original-Problem-Statement]]. In industry practice, early (soft) buckets are worked by SMS, WhatsApp and calls and late (hard) buckets by field agents [[Research Report#2. Domain in 60 seconds|Research Report §2]]. **Not settled here:** the thresholds, whether a case can switch tracks, and whether a tele-calling middle track exists (section 11).

## 2. Users, trigger, inputs, outputs

_Who uses it, what starts it, what goes in, what comes out._

- **Personas:** [[P2 Level-2 Manager|P2]] reviews routed queues (`S3`) and logs manual channel overrides (`S4`, `O5`); [[P3 Level-1 Manager|P3]] sets portfolio channel thresholds (`S7`/`S8`); [[P5 Borrower|P5]] receives digital self-cure nudges instead of unnecessary visits when low-risk.
- **Trigger:** Score calculation/update ([[R02 Risk Scoring and Ranked Queue|R2]]), portfolio threshold change, or manual manager channel override (`O5` in [[04 API & Data Brief#Operations|04 API & Data Brief]]).
- **Inputs:** Case priority score (`R2`), portfolio-level channel threshold configuration (`E2`), current case channel/status (`E8`), and optional override payload (`channel`, `reason`).
- **Outputs:** Case channel assignment (`FIELD` or `DIGITAL`), handoff to [[R04 Allocation|R4]] (`FIELD`) or [[R08 Digital Nudges|R8]] (`DIGITAL`), and an `AuditEvent` (`E22`) on every override ([[Feature Catalogue|F3]], [[04 API & Data Brief#Operations|04 API & Data Brief › O5]]).

## 3. Business rules

_Number each rule `R03-BR1`, `R03-BR2`, … One rule per line, with exact values._

> **Decided by the owner on 2026-12-06 (wave 4 grilling sitting, [[Decision Log]]).** Every rule below was accepted with changes (R03-BR2, R03-BR3), the rest as written. Numbers marked "a starting point, not sourced" are now decisions; field interviews (`OQ-06`) may revise them through the change process in [[Conventions]] §4.

1. **R03-BR1 Two tracks.** `DIGITAL` (self-cure: nudges and payment links, [[R08 Digital Nudges|R8]]) and `FIELD` (allocated agent who calls through the bridge and visits, [[R04 Allocation|R4]]). No separate tele-calling track in v1: calls are an action inside `FIELD`. Reason: the problem statement names two tracks; a tele-calling desk needs its own staff and 1600-series numbers ([[Compliance Rules Register#CR-22 TRAI 1600-series BFSI calling and UCC enforcement|CR-22]]). Shown on the scale slide as a Phase 1 option.
2. **R03-BR2 Split.** Per portfolio, stored as a versioned rule row. A case goes to `FIELD` if either: score band High ([[R02 Risk Scoring and Ranked Queue|R2]]-BR4, default ≥ 70); or `default_flag` set ([[R18 Default Classification|R18]]-BR5). Otherwise `DIGITAL`. NPA has no condition of its own: the default rule's `dpd_gt 90` already flags it, so NPA cases reach `FIELD` through the flag (decided 2026-12-06). Reason: industry works early buckets digitally and late buckets in the field [[Research Report#2. Domain in 60 seconds|Research Report §2]]; the score threshold is the one number the lender tunes. The L1 manager edits the threshold for their portfolios ([[R17 Role Permissions|R17]]); each change is versioned and audited, like [[R18 Default Classification|R18]]-BR4.
3. **R03-BR3 Moves.** Re-checked on every new score ([[R02 Risk Scoring and Ranked Queue|R2]]-BR6). `DIGITAL → FIELD` happens automatically when R03-BR2 becomes true, or when self-cure fails: **14 days** on `DIGITAL` with no confirmed payment and no open promise, a second broken promise ([[R11 Promise-to-Pay and Escalation|R11]]-BR5), or the borrower opted out of every channel enabled for the lender ([[R08 Digital Nudges|R8]]-BR6) (a starting point, not sourced). `FIELD → DIGITAL` never happens automatically, so a case does not bounce between agents and messages; only a manager override moves it back.
4. **R03-BR4 Override.** L2 (own branch) or L1 sets the track with a reason code (`HARDSHIP`, `RELATIONSHIP`, `WRONG_SCORE`, `OTHER` + text). The override pins the track for **30 days** (a starting point, not sourced) or until a manager clears it; while pinned, automatic moves are suspended and the case shows "pinned by … until …". The write carries the case `version`; a stale version returns `409`. Every override is an audit event ([[R15 Audit and Compliance|R15]]-BR1).
5. **R03-BR5 Leaving both tracks.** `PAID` and `CLOSED` cases leave both tracks at once ([[R21 Shared Case Record|R21]]-BR2); routing reads only confirmed payments ([[R10 Payment Confirmation|R10]]-BR1), so a borrower who has paid is never routed again (§5 case 2). A `DISPUTED` case keeps its track, with contact limited by [[R11 Promise-to-Pay and Escalation|R11]]-BR7.

## 4. States and transitions

_The statuses this function owns and what moves a record between them. Write "Not applicable" if none._

Proposed (see the banner in §3).

- Case track: `UNROUTED → DIGITAL | FIELD` on the first score; `DIGITAL → FIELD` automatically or by override; `FIELD → DIGITAL` by override only (R03-BR3, R03-BR4). The case's own status belongs to [[R21 Shared Case Record|R21]].

## 5. Edge cases and failures

_What can go wrong, and what the system does in each case._

1. **Working low-risk accounts with costly field visits:** Flat workflows chase self-curing borrowers with field agents, inflating cost-to-collect ([[Original-Problem-Statement]], [[Sources#^src-140|140]]).
2. **Routing settled/auto-debit accounts into outbound harassment:** `CF Collections` borrower reviews document repeated recovery calls despite successful monthly auto-debit [[Sources#^src-128|128]] ([[Field App Review Themes]]); routing must check live confirmed ledger state (`R10`).
3. **Geographic proxy bias in field routing:** If location features leak into scoring (`R2`), routing high-risk accounts to field visits can disproportionately target particular communities ([[04 Stress Test]] Quick checks).
4. **Concurrent override race conditions:** Two managers overriding a case's channel in separate browser tabs risk silent overwrites without optimistic `version` locking (`409`) ([[04 Stress Test]] Edge cases; [[04 API & Data Brief#Operations|04 API & Data Brief › O5]]).
5. **Unresponsive digital self-cure cases stalling:** Cases routed to `DIGITAL` that ignore reminders or break PTPs remain stuck unless escalation/re-scoring rules move them to `FIELD` (open in §11).

## 6. Compliance rules that apply

_Link each rule in the [[Compliance Rules Register]] and say how this function obeys it._

None directly named in [[Compliance Rules Register]] (channel-specific constraints attach at execution in [[R04 Allocation|R4]] and [[R08 Digital Nudges|R8]]).

## 7. How competitors do it

_Link notes in `03-competitors`. See [[Competitor Matrix]]._

- [[Manual Spreadsheets and WhatsApp]]: **no** — No automated low-risk self-cure vs high-risk field routing [[Sources#^src-139|139]].
- [[Credgenics]]: **yes** — Analytics routes borrowers across digital, calling, and field channels (vendor claim) [[Sources#^src-101|101]][[Sources#^src-102|102]].
- [[Mobicule mCollect]]: **yes** — Routes early buckets to digital nudges and voice bots before dispatching field visits (vendor claim) [[Sources#^src-121|121]][[Sources#^src-125|125]].
- [[Bank In-House Apps]]: **no** — Purely field/employee apps; no automated risk-based digital self-cure vs field triage documented.
- [[DPDzero]]: **yes** — Routes risk cohorts across digital nudges, Voice AI, human advisors, and field (vendor claim) [[Sources#^src-108|108]].
- [[Vymo CollectIQ]]: **partly** — Playbooks coordinate field and tele/digital actions (vendor claim) [[Sources#^src-117|117]]; explicit automated high-risk-field vs low-risk-self-cure split is `unknown`.
- [[Spocto X]]: **yes** — `Recommendation Guru` chooses digital, voice, or field channel per account (vendor claim) [[Sources#^src-111|111]].
- [[Channel Vendors]]: **partly** — Runs bucket/timing outreach sequences inside telephony/messaging [[Sources#^src-132|132]], but lacks field-vs-digital risk routing.
- [[Enterprise Collections Suites]]: **yes** — Rule-engine and agentic orchestration across digital, voice, tele-calling, and field (vendor claim) [[Sources#^src-136|136]][[Sources#^src-138|138]].

See [[Competitor Matrix]].

## 8. Options and chosen approach

_What we considered, what we chose, and why._

**Current plan (draft, from [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]]):**

Configurable thresholds per portfolio; a manager can override, and the override is logged

**In the demo:** Real

**Options considered:**

1. **Static DPD-bucket split (e.g., 1–30 DPD → Digital, 31+ DPD → Field):**
   - *Pros:* Easy to explain and mirrors traditional soft/hard bucket operations [[Research Report#2. Domain in 60 seconds|Research Report §2]].
   - *Cons:* Ignores risk score (`R2`) and behavioural signals, misrouting low-risk older cases or high-risk fresh bounces.
2. **Portfolio-configurable score thresholds + audited manager override (`O5`):**
   - *Pros:* Ties `R2` dynamic scoring directly to `FIELD` vs `DIGITAL` self-cure (`R3` wording), accommodates product differences (`PL` vs `MFI`), and logs every manual override [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]][[04 API & Data Brief#Operations|04 API & Data Brief › O5]].
   - *Cons:* Requires defining cutoff values and digital-to-field escalation triggers (open in §11).
3. **Deep-RL / uplift-based next-best-channel policy:**
   - *Pros:* Published research reports 49–60% fewer harsh actions with deep RL [[Research Report#^src-41|41]] and ~21% reward lift on next-best-action models [[Research Report#^src-42|42]].
   - *Cons:* Needs real randomised treatment logs; evaluating uplift on synthetic outcomes yields circular claims ([[04 Stress Test]] #7, [[Differentiator Register#D3 Uplift Targeting|D3]]).

Sources: [[Research Report#2. Domain in 60 seconds|Research Report §2]], [[Research Report#7a. Requirements coverage (Prescribed mode)|§7a]], [[Research Report#^src-41|41]][[Research Report#^src-42|42]], [[04 Stress Test]] #7, [[Differentiator Register#D3 Uplift Targeting|D3]].

**Decision:** not yet recorded in [[Decision Log]].

## 9. Dependencies

_What this needs from other requirements, and what needs this._

- Related requirements: [[R02 Risk Scoring and Ranked Queue|R2]] · [[R04 Allocation|R4]] · [[R08 Digital Nudges|R8]]
- Draft features that carry it:
  - F3 Channel decision ([[01 Product Brief#Features|Product Brief › Features]])

## 10. Acceptance criteria

_What a judge can see that proves it works. Each line must be testable._

> **Derived by AI on 2026-12-05 from the decided rules; accepted when the note was locked on 2026-12-06.** (Input to [[PRD]] and [[Traceability Matrix]].) Each line checks the proposed rules in §3 and changes when they change. The ID (`R03-AC1` …) is proposed as the test ID in [[Test Plan]] and [[Traceability Matrix]]. **Live**: shown in the demo; **Test**: automated test; **Slide**: shown as evidence, not run. These replace the draft lines copied from [[01 Product Brief]].

1. **R03-AC1** (Live) After scoring, a case is on `FIELD` if its band is High or its `default_flag` is set (an NPA case through the flag), and on `DIGITAL` otherwise; a fixture covers each condition (R03-BR2).
2. **R03-AC2** (Test) A `DIGITAL` case moves to `FIELD` after 14 days with no confirmed payment and no open promise, after a second broken promise, or when opted out of every enabled channel; a `FIELD` case never moves to `DIGITAL` without an override (R03-BR3).
3. **R03-AC3** (Live) An L2 or L1 override needs a reason code, pins the track for 30 days with "pinned by … until …", suspends automatic moves and writes an audit event; a stale `version` returns `409` (R03-BR4).
4. **R03-AC4** (Test) Only an L1 manager can change the threshold; each change creates a new rule version and an audit event (R03-BR2).
5. **R03-AC5** (Test) `PAID` and `CLOSED` cases leave both tracks; a `DISPUTED` case keeps its track (R03-BR5).

## 11. Open questions

_Anything unanswered. Tick when answered and move the answer into the section above._

- [x] What thresholds split field and digital, and who may change them?
  - **Decided 2026-12-06:** accepted: R03-BR2.
- [x] Can a case move between tracks, and what triggers the move (for example, digital fails after N nudges)?
  - **Decided 2026-12-06:** accepted: R03-BR3, R03-BR4.
- [x] Is there a middle track such as tele-calling?
  - **Decided 2026-12-06:** accepted: No separate track in v1, R03-BR1.

Vault-wide questions live in [[Open Questions]].

## Sources

- [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]]
- [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope]]
