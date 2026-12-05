---
type: requirement
id: R06
priority: must
status: locked
owner: AI
updated: 2026-12-05
tags: [requirement]
---

# R06 Visit and Location Tracking

> **Status: researching (drafted by AI, pending teammate review).** Pre-filled on 2026-11-13 from the frozen [[Research Report]]. The "current plan" below is a draft until this note is `locked`. How to fill it in: [[Conventions]].

## 1. What the problem statement says

> "Each visit is stamped with time and GPS location at check-in" (Essentials)

Source: [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope]], verbatim text in [[Original-Problem-Statement]].

**Our reading:** When an agent checks in at a visit, the app records the time and the phone's GPS position, so a manager can confirm the visit happened where and when it was claimed [[Original-Problem-Statement]]. **Why it matters:** the statement cites "limited visibility into field activity" [[Original-Problem-Statement]]; without a stamp, a visit is the agent's word. The 2026 RBI directions contain **no** GPS or geo-tagging duty, so this is a design strength that proves conduct, not a legal requirement [[Research Report#The rules that bind RecoverIQ|Research Report §2 rules table]][[Research Report#^src-1|1]]. Continuous background tracking draws battery and privacy complaints in agent reviews ([[Field App Review Themes]]); the requirement asks only for a stamp at check-in [[Original-Problem-Statement]]. **Not settled here:** acceptable accuracy, what happens with no fix, and what distance counts as suspicious (section 11).

## 2. Users, trigger, inputs, outputs

_Who uses it, what starts it, what goes in, what comes out._

- **Personas:** [[P1 Field Recovery Agent|P1]] captures GPS and time check-ins at borrower visits (`S16`, `F6`); [[P2 Level-2 Manager|P2]] verifies live field activity on `S2` and reviews flagged distance anomalies on `S6` ([[Differentiator Register#D9 Visit Authenticity Check|D9]]); [[P3 Level-1 Manager|P3]] reviews late compliance flags (`S11`).
- **Trigger:** Agent taps "Check in" on a case (`S16`), creating an offline-capable `Visit` action queued for `/sync/push` (`O30` in [[04 API & Data Brief#Operations|04 API & Data Brief]]).
- **Inputs:** `case_id`, `agent_id`, device GPS reading (`lat`, `lng`, `accuracy_m`, `gps_time`), device wall clock + monotonic uptime ([[04 Stress Test]] #3), optional consented visit-recording flag ([[Compliance Rules Register#CR-02 Call recording and retention|CR-02]]), and borrower pin-code centroid coordinates.
- **Outputs:** Append-only `Visit` record (`E12`) with GPS coordinates, accuracy, GPS timestamp, distance from borrower pin-code centroid, `flagged` indicator (`D9`), optional `Recording` (`E27`), `AuditEvent` (`E22`), and `Escalation` (`E20`) if flagged (`[[Feature Catalogue|F6]]`, `[[04 API & Data Brief#Entities (key fields)|04 API & Data Brief › E12, E20]]`).

## 3. Business rules

_Number each rule `R06-BR1`, `R06-BR2`, … One rule per line, with exact values._

> **Decided by the owner on 2026-12-05 (wave 3 grilling sitting, [[Decision Log]]).** Every rule below was accepted as written. Numbers marked "a starting point, not sourced" are now decisions; field interviews (`OQ-06`) may revise them through the change process in [[Conventions]] §4.

1. **R06-BR1 Capture.** On "Check in" the app asks for one fresh fix with `getCurrentPositionAsync` at high accuracy, using foreground location permission only; there is no background tracking ([[Sources#^src-208|208]], [[Compliance Rules Register#CR-20 Digital-lending pre-contact agent disclosure and data minimisation|CR-20]]). It stores `lat`, `lng`, `accuracy_m`, `gps_time` (the fix's own timestamp), `device_time`, uptime since boot, `fix_source` and `mocked` ([[Sources#^src-208|208]]). The fix is awaited for at most **20 s** (a starting point, not sourced).
2. **R06-BR2 Accuracy bands.** `accuracy_m` is the radius within which the true position lies with 68 % confidence ([[Sources#^src-209|209]]). Bands: `GOOD` ≤ 50 m, `WEAK` 51–200 m, `POOR` > 200 m (a starting point, not sourced). A weak or poor fix never blocks the check-in; it is a warning ([[R15 Audit and Compliance|R15]]-BR7).
3. **R06-BR3 No fresh fix.** After the 20 s wait, the app uses the last known position if it is at most **10 min** old (`getLastKnownPositionAsync` with `maxAge`, which returns null otherwise, [[Sources#^src-208|208]]), with `fix_source = LAST_KNOWN`. If there is none, the visit is still saved with `fix_source = NONE` and flagged for the manager. A check-in is never blocked or faked for lack of GPS ([[Research Report#7f. Demo safety|Research Report §7f]]).
4. **R06-BR4 Mock location.** If the fix is marked as coming from a mock (test) provider ([[Sources#^src-209|209]], exposed as `mocked`, [[Sources#^src-208|208]]), the visit is saved, flagged `MOCK_LOCATION`, and escalated to the L2 manager.
5. **R06-BR5 Distance flag.** Server computes straight-line distance from the fix to the borrower's pin-code centroid ([[Integration - Maps and Distance]]). The visit is flagged `FAR` when `distance − accuracy_m` exceeds **5 km**, a per-lender setting (a starting point, not sourced; check against real pin-code sizes once the pin-code directory is available, [[Integration - Seed Data]]). Subtracting the accuracy keeps a poor fix from being called far by itself.
6. **R06-BR6 Time checks.** The contact window ([[Compliance Rules Register#CR-01 Contact window|CR-01]]) is checked against `gps_time` when there is a fix, else `device_time`, on the phone and again on sync ([[R15 Audit and Compliance|R15]]-BR5). If `gps_time` and `device_time` differ by more than **5 min**, the visit is flagged `CLOCK_MISMATCH` ([[R15 Audit and Compliance|R15]]-BR7; a starting point, not sourced).
7. **R06-BR7 Gates.** A first visit before "visitable from" is refused ([[Compliance Rules Register#CR-03 Pre-visit notice|CR-03]], [[R04 Allocation|R4]]-BR9); for microfinance portfolios the meeting gate applies ([[Compliance Rules Register#CR-14 Microfinance designated-place collection|CR-14]], [[R15 Audit and Compliance|R15]]-BR6, the `OQ-16` proposal).
8. **R06-BR8 Double check-in.** Each check-in carries a client UUID, so a double tap is one visit ([[R07 Offline Capability|R7]]-BR5). A second check-in by the same agent on the same case within **15 min** is refused on the phone with "Already checked in at hh:mm" (a starting point, not sourced).
9. **R06-BR9 Manager view.** Every visit on the case timeline and in a "Visits" list on the manager screens shows: agent; captured time (`gps_time`) and received time (sync delay visible); a map pin beside the pin-code centroid with the distance; accuracy band; fix source; flags; outcome ([[R05 Agent Mobile App|R5]]-BR7). Flagged visits (`FAR`, `MOCK_LOCATION`, `CLOCK_MISMATCH`, `NO_FIX`) wait in the L2 review queue, where the manager marks each `ACCEPTED` or `QUERIED` with a note ([[Differentiator Register#D9 Visit Authenticity Check|D9]]). Map tiles follow [[Integration - Maps and Distance]].

## 4. States and transitions

_The statuses this function owns and what moves a record between them. Write "Not applicable" if none._

Proposed (see the banner in §3). A visit itself is append-only and has no status. Its review state: `NOT_FLAGGED`, or `FLAGGED → ACCEPTED | QUERIED` (L2 manager, R06-BR9). Every review is an audit event ([[R15 Audit and Compliance|R15]]-BR1).

## 5. Edge cases and failures

_What can go wrong, and what the system does in each case._

1. **Indoor GPS dead zones blocking visit check-in:** Shops, basements, and rural homes frequently lose GPS fixes; `mCollect` web summaries note strict GPS locks blocking agents indoors [[Sources#^src-122|122]] (must use last-known fix with an explicit accuracy flag, never blocking or faking [[Research Report#7f. Demo safety|Research Report §7f]]).
2. **Continuous `"Always Allow"` GPS draining battery and causing privacy pushback:** `Vymo` Play reviews cite heavy battery drain and resentment over `"Always Allow"` background location permissions outside work hours [[Sources#^src-118|118]], and `CG Collect` reviews cite severe phone heating [[Research Report#^src-22|22]] ([[Field App Review Themes]]).
3. **Offline phone-clock tampering to bypass `CR-01`:** An offline agent could roll back the device clock from 21:00 to 18:00; stamping `gps_time` plus monotonic uptime and re-checking on `/sync/push` catches and flags late violations ([[04 Stress Test]] #3).
4. **Imprecise pin-code centroids flagging legitimate visits:** `data.gov.in` All India Pincode Directory lat/long columns are unverified on the official portal (HTTP 403) and reportedly imprecise in places [[03 Data and APIs#8. Maps / geo|03 Data and APIs §8]], risking false distance flags on large rural pin codes.
5. **Double-tapping check-in on laggy devices:** Tapping check-in twice during UI lag creates duplicate visit records unless client UUIDs and idempotency keys deduplicate the action ([[04 Stress Test]] Edge cases).
6. **Misrepresenting GPS check-in as an RBI legal mandate:** RBI's final 6 Aug 2026 directions do **not** require geo-tagging [[Research Report#^src-1|1]]; pitching it as statutory rather than voluntary proof of conduct invites judge correction ([[Research Report#The rules that bind RecoverIQ|Research Report §2]]).

## 6. Compliance rules that apply

_Link each rule in the [[Compliance Rules Register]] and say how this function obeys it._

- [[Compliance Rules Register#CR-01 Contact window|CR-01]]: Visit check-in evaluates the replicated portfolio contact-window rule locally using GPS fix time and re-checks on sync, flagging violations [[Research Report#^src-1|1]][[04 Stress Test]].
- [[Compliance Rules Register#CR-03 Pre-visit notice|CR-03]]: First-visit check-in stays blocked until the `"visitable from"` timestamp following prior agency intimation passes [[Research Report#^src-1|1]][[04 Stress Test]].
- [[Compliance Rules Register#CR-14 Microfinance designated-place collection|CR-14]]: Microfinance home/workplace visit check-ins stay blocked until consecutive missed designated-place appearances are recorded [[01 Domain and Regulation#2.1 RBI recovery-agent directions 2026 (final; effective 1 Jan 2027). THE core rulebook|01 Domain §2.1]][[Sources#^src-172|172]].

## 7. How competitors do it

_Link notes in `03-competitors`. See [[Competitor Matrix]]._

- [[Manual Spreadsheets and WhatsApp]]: **no** — No verified GPS or timestamped check-in at borrower premises.
- [[Credgenics]]: **yes** — Geo-tagging, geofencing, and live collector tracking in `CG Collect` (vendor claim) [[Sources#^src-104|104]].
- [[Mobicule mCollect]]: **yes** — Geo-tagging, geo-fencing, and liveness face verification (vendor claim) [[Research Report#^src-23|23]][[Sources#^src-122|122]].
- [[Bank In-House Apps]]: **yes** — Geo-tagging visits and map navigation documented in `IDFC SmartCollect` and `IDBI Collect` [[Research Report#^src-26|26]][[Sources#^src-126|126]].
- [[DPDzero]]: **partly** — Claims geo-optimized field routing and real-time tracking (vendor claim) [[Sources#^src-108|108]]; unverified by independent app docs.
- [[Vymo CollectIQ]]: **yes** — Geo-verification, live location visibility, and route tracking (vendor claim) [[Research Report#^src-29|29]][[Sources#^src-117|117]].
- [[Spocto X]]: **yes** — `Field Plus` includes geo-tagging and real-time location tracking (vendor claim) [[Sources#^src-112|112]].
- [[Channel Vendors]]: **no** — No field visit GPS/timestamp check-in.
- [[Enterprise Collections Suites]]: **yes** — Nucleus mobile app tracks locations and geo-tags visits (vendor claim) [[Sources#^src-136|136]].

See [[Competitor Matrix]].

## 8. Options and chosen approach

_What we considered, what we chose, and why._

**Current plan (draft, from [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]]):**

`expo-location` fix + accuracy + timestamp at check-in; distance from the borrower's pin-code centroid flagged above a threshold (D9)

**In the demo:** Real

**Differentiators involved:** [[Differentiator Register#D9 Visit Authenticity Check|D9]]

**Options considered:**

1. **Foreground check-in-time GPS (`expo-location`) + accuracy + pin-code centroid distance flag (`D9`):**
   - *Pros:* Meets the problem statement ("stamped with time and GPS location at check-in") without `"Always Allow"` background tracking, battery drain, or agent privacy backlash [[Field App Review Themes]][[Sources#^src-118|118]], and avoids paid geocoding APIs [[03 Data and APIs#8. Maps / geo|03 Data and APIs §8]].
   - *Cons:* Does not capture movement paths between visits, and pin-code centroid distances are coarse in large rural pin codes [[03 Data and APIs#8. Maps / geo|03 Data and APIs §8]].
2. **Continuous background GPS polling + strict indoor geofence lock:**
   - *Pros:* Provides breadcrumb routes and hard perimeter blocks.
   - *Cons:* Causes battery/heating complaints (`Vymo`, `CG Collect`) and blocks indoor check-ins when GPS drops (`mCollect`) [[Field App Review Themes]][[Sources#^src-118|118]][[Sources#^src-122|122]].
3. **Check-in GPS + mandatory selfie liveness verification (like `Mobicule`):**
   - *Pros:* Adds visual identity proof at the doorstep [[Research Report#^src-23|23]].
   - *Cons:* Adds friction, image upload overhead on weak 4G, and facial-biometric DPDP privacy concerns beyond what the requirement asks.

Sources: [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]], [[Field App Review Themes]], [[Differentiator Register#D9 Visit Authenticity Check|D9]], [[03 Data and APIs#8. Maps / geo|03 Data and APIs §8]], [[04 Stress Test]] #3.

**Decision:** not yet recorded in [[Decision Log]].

## 9. Dependencies

_What this needs from other requirements, and what needs this._

- Related requirements: [[R05 Agent Mobile App|R5]] · [[R07 Offline Capability|R7]] · [[R15 Audit and Compliance|R15]]
- Draft features that carry it:
  - F6 GPS visit check-in ([[01 Product Brief#Features|Product Brief › Features]])

## 10. Acceptance criteria

_What a judge can see that proves it works. Each line must be testable._

> **Derived by AI on 2026-12-05 from the decided rules; accepted when the note was locked on 2026-12-05.** Each line checks the proposed rules in §3 and changes when they change. The ID (`R06-AC1` …) is proposed as the test ID in [[Test Plan]] and [[Traceability Matrix]]. **Live**: shown in the demo; **Test**: automated test; **Slide**: shown as evidence, not run. These replace the draft lines copied from [[01 Product Brief]].

1. **R06-AC1** (Live) A check-in stores `lat`, `lng`, `accuracy_m`, `gps_time`, `device_time`, uptime, `fix_source` and `mocked`; the app holds foreground location permission only and never asks for background location (R06-BR1).
2. **R06-AC2** (Test) With no fix in 20 s, a last-known fix at most 10 min old is used (`LAST_KNOWN`); with none, the visit is saved with `fix_source = NONE` and flagged; a check-in is never blocked for lack of GPS (R06-BR3).
3. **R06-AC3** (Test) A visit is flagged `FAR` when distance minus accuracy exceeds 5 km, `MOCK_LOCATION` when the fix is mocked, and `CLOCK_MISMATCH` when GPS and device time differ by more than 5 min (R06-BR4 to R06-BR6).
4. **R06-AC4** (Live) A flagged visit appears in the L2 review queue with map pin, pin-code centroid, distance, accuracy band and captured and received times; the manager marks it `ACCEPTED` or `QUERIED` with a note (R06-BR9).
5. **R06-AC5** (Test) A double tap creates one visit; a second check-in by the same agent on the same case within 15 min is refused (R06-BR8).
6. **R06-AC6** (Test) A first visit before "visitable from" is refused; the contact window is checked against `gps_time` on the phone and again on sync (R06-BR6, R06-BR7).

## 11. Open questions

_Anything unanswered. Tick when answered and move the answer into the section above._

- [x] What GPS accuracy is acceptable, and what happens when no fix is available?
  - **Decided 2026-12-05:** accepted as proposed: R06-BR1 to R06-BR3.
- [x] How far from the borrower's location counts as suspicious when we only hold a pin code?
  - **Decided 2026-12-05:** accepted as proposed: R06-BR5.
- [x] What does a manager see in order to verify a visit?
  - **Decided 2026-12-05:** accepted as proposed: R06-BR9.
- [x] Does R6 v1 enforce the [[Compliance Rules Register#CR-14 Microfinance designated-place collection|CR-14]] microfinance two-missed-meetings gate before allowing home check-ins (`OQ-16` in [[Open Questions]])?
  - **Decided 2026-12-05 (wave 2, `OQ-16`):** yes, R06-BR7, following the `OQ-16` answer in [[R15 Audit and Compliance#11. Open questions|R15 §11]] (R15-BR6, R15-BR10).

Vault-wide questions live in [[Open Questions]].

## Sources

- [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]]
- [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope]]
