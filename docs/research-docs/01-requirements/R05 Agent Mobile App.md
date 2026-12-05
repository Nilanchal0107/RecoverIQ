---
type: requirement
id: R05
priority: must
status: locked
owner: AI
updated: 2026-12-05
tags: [requirement]
---

# R05 Agent Mobile App

> **Status: researching (drafted by AI, pending teammate review).** Pre-filled on 2026-11-13 from the frozen [[Research Report]]. The "current plan" below is a draft until this note is `locked`. How to fill it in: [[Conventions]].

## 1. What the problem statement says

> "prioritised worklist, full case history, and call and visit logs" (Core)

Source: [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope]], verbatim text in [[Original-Problem-Statement]].

**Our reading:** The field agent's phone app: a prioritised list of today's cases, the full history of each case, and a log of every call and visit, working on weak networks [[Original-Problem-Statement]]. See [[G4 Collecting the Money#Field Agent|field agent]]. **Why it matters:** this is where real products fail. Low-star reviews of Indian field-collection apps repeat login loops, forced OTP logouts, slowness and phones heating up on cheap devices [[Research Report#^src-22|22]][[Research Report#^src-25|25]][[Research Report#^src-26|26]][[Research Report#^src-27|27]] ([[Research Report#Low-star review themes (field-agent apps)|Research Report §4 review themes]]; [[Field App Review Themes]]). Bank apps split SMA and NPA lists across tabs instead of one worklist [[Research Report#^src-27|27]]. Without history on the phone, an agent visits blind. **Not settled here:** what a worklist row shows, allowed actions, and outcome codes (section 11).

## 2. Users, trigger, inputs, outputs

_Who uses it, what starts it, what goes in, what comes out._

- **Personas:** [[P1 Field Recovery Agent|P1]] operates the Android app on daily beats (`S13`–`S22`, `F5`); [[P2 Level-2 Manager|P2]] views synced call/visit logs and updated case timelines (`S4`); [[P5 Borrower|P5]] benefits from informed visits, vernacular alignment, and masked phone numbers.
- **Trigger:** Agent unlocks the device-bound session with PIN/biometric (`S13`, `O27`), pulls assigned work (`S14`, `O28`), and opens a case (`S15`, `O4`) to initiate a bridged call (`S17`), visit check-in (`S16`), note (`S18`), payment (`S19`), or PTP (`S20`).
- **Inputs:** Pulled assigned `Case` records (`E8`), `Score` + top-3 reasons (`E9`), masked `Borrower` profile (`E6`), timeline history (`E11`–`E16`, `E19`, `E27`), device compliance rule table (`E21`), and agent-entered call/visit outcomes (`S15`, `S17`).
- **Outputs:** Unified SMA+NPA worklist ordered by priority score and distance (`S14`), `"visitable from"` chips (`CR-03`), full per-case event timeline (`S15`), queued/synced call and visit logs (`E11`, `E12`), and read-only lock if reassigned (`[[Feature Catalogue|F5]]`, `[[02 UX Brief#Screen inventory|02 UX Brief › S13–S17]]`).

## 3. Business rules

_Number each rule `R05-BR1`, `R05-BR2`, … One rule per line, with exact values._

> **Decided by the owner on 2026-12-05 (wave 3 grilling sitting, [[Decision Log]]).** Every rule below was accepted as written. Numbers marked "a starting point, not sourced" are now decisions; field interviews (`OQ-06`) may revise them through the change process in [[Conventions]] §4.

1. **R05-BR1 One worklist.** All the agent's cases in one list, whatever the bucket (SMA-0 to NPA): no tabs per bucket ([[Research Report#^src-27|27]]). The list holds exactly the cases in the agent's data scope ([[R17 Role Permissions|R17]]-BR3).
2. **R05-BR2 Row content.** Borrower name as [[R16 Security and Privacy|R16]]-BR1 allows for agents; locality and pin code; bucket and DPD; overdue amount; score band and the first reason ([[R02 Risk Scoring and Ranked Queue|R2]]-BR4, BR5); case status ([[R21 Shared Case Record|R21]]-BR1); the "visitable from" chip until that time passes ([[R04 Allocation|R4]]-BR9); the open promise's due date, if any; straight-line distance in km from the agent's home pin code ([[R04 Allocation|R4]]-BR4); a badge when the case has unsent outbox items ([[R07 Offline Capability|R7]]-BR9).
3. **R05-BR3 Order.** Default: queue order ([[R02 Risk Scoring and Ranked Queue|R2]]-BR7: score, then DPD, then overdue amount), so the phone and the manager's queue agree. Two exceptions float to the top: promises due today, and promises broken since the last sync ([[R11 Promise-to-Pay and Escalation|R11]]). Cases not yet visitable sink to the bottom, chip shown. "Nearest first" is a toggle, not the default, so there is one definition of priority.
4. **R05-BR4 Case screen.** Borrower details as [[R16 Security and Privacy|R16]]-BR1 allows; amounts split into principal, interest and penal charges ([[Compliance Rules Register#CR-16 Penal charge transparency and no capitalisation|CR-16]]); score with three reasons; the timeline of every event on the case, newest first (calls, visits, nudges, payments, promises, disputes, notes, reassignments) ([[R21 Shared Case Record|R21]]); the agent's own ID card and authorisation letter, one tap away ([[Compliance Rules Register#CR-17 Agent ID, authorisation and customer confidentiality|CR-17]]); the borrower's preferred language ([[Compliance Rules Register#CR-15 Vernacular borrower communication|CR-15]]).
5. **R05-BR5 Allowed actions.** Call through the bridge; check in a visit ([[R06 Visit and Location Tracking|R6]]); log a call or visit outcome (R05-BR7); record a promise ([[R11 Promise-to-Pay and Escalation|R11]]); record a dispute ([[R11 Promise-to-Pay and Escalation|R11]]); collect a payment ([[R09 Payment Collection and Receipt|R9]]); add a text or voice note ([[R20 Borrower Note Capture|R20]]); set a "call when online" reminder when offline ([[R07 Offline Capability|R7]]-BR1).
6. **R05-BR6 Forbidden actions.** Change case status or mark a case paid ([[R10 Payment Confirmation|R10]]); edit amounts or borrower details; see a raw phone number ([[R17 Role Permissions|R17]]-BR2); reassign; contact or check in outside the window or before "visitable from" ([[R15 Audit and Compliance|R15]]-BR5); act on a read-only (reassigned) case ([[R04 Allocation|R4]]-BR13). The app hides these; the server refuses them anyway ([[R17 Role Permissions|R17]]-BR4).
7. **R05-BR7 Outcome codes.** One list for calls and visits, in two parts.
   - *Who was reached:* `BORROWER`, `GUARANTOR`, `OTHER_PERSON` (nothing about the debt is disclosed to them, [[Compliance Rules Register#CR-17 Agent ID, authorisation and customer confidentiality|CR-17]]), `NO_ANSWER` (call), `UNREACHABLE` (switched off, busy), `WRONG_NUMBER`, `NOBODY_HOME` (visit), `ADDRESS_NOT_FOUND`, `SHIFTED`.
   - *Result* (only when borrower or guarantor was reached): `PROMISED` (opens the promise form), `PAID_NOW` (opens the payment form), `CLAIMS_PAID` (opens a dispute of type `PAID_CLAIM`, [[R11 Promise-to-Pay and Escalation|R11]]-BR8), `DISPUTE` (opens the dispute form), `CALLBACK` (with a time inside the window), `REFUSED`, `HARDSHIP` (note required).
   - Codes are a starting point, not sourced; check them in the field interviews (`OQ-06`).
8. **R05-BR8 Language.** App text in English, Hindi and Marathi, chosen by the agent ([[Compliance Rules Register#CR-15 Vernacular borrower communication|CR-15]], `OQ-12`).

## 4. States and transitions

_The statuses this function owns and what moves a record between them. Write "Not applicable" if none._

Not applicable for case status, which [[R21 Shared Case Record|R21]] owns. The app keeps one local flag per case: `EDITABLE → READ_ONLY` when the server reports a reassignment ([[R04 Allocation|R4]]-BR13); the read-only copy is dropped as [[R07 Offline Capability|R7]]-BR3 says.

## 5. Edge cases and failures

_What can go wrong, and what the system does in each case._

1. **Forced OTP logout loops and rapid session timeouts:** Play Store reviews cite `CG Collect` (2★ Jan 2026: infinite login loop) [[Research Report#^src-22|22]], `Canara Loan Recovery` (1★ Aug 2026: *"Everytime fresh login with otp is required"* / *"logs out too quickly"*) [[Research Report#^src-27|27]], `IDFC SmartCollect` (1★ Aug 2026: repeated logouts replaying training videos) [[Research Report#^src-26|26]], and `Vymo` weak-network login loops [[Sources#^src-118|118]] ([[Field App Review Themes]]).
2. **Heating, battery drain, memory bloat, and ANRs on low-end Android phones:** `CG Collect` draws *"Not fast… Mobile Phone Veryy Hot"* [[Research Report#^src-22|22]], `mCollect Prime` draws memory/battery bloat and ANRs [[Research Report#^src-25|25]], and `IDFC SmartCollect` forces frequent memory clears [[Research Report#^src-26|26]]; sub-₹10,000 smartphone price inflation (`+32%` H1 2026 [[Sources#^src-164|164]]) keeps older budget handsets in field use longer ([[Field App Review Themes]], [[P1 Field Recovery Agent]]).
3. **Fragmented portfolio tabs and stale live status:** `Canara Loan Recovery` splits SWL, NPA, and SMA across separate tabs without live recovery visibility [[Research Report#^src-27|27]], while `Collections PWR` reviews cite stale status (*"not moving into PTP after dispo. payment status not updating live"*) and slow in-app call prompts [[Sources#^src-127|127]] ([[Field App Review Themes]]).
4. **Android OS blocking local call recording vs RBI para 100P (`CR-02`) and phone masking:** Android 10 blocked mic call recording and Google Play banned Accessibility-API call recording in May 2022 [[Research Report#^src-80|80]]; opening the phone's native dialer produces zero audio recordings and leaks raw borrower phone numbers in dialer history ([[04 Stress Test]] #1/#2).
5. **English-only UI friction for Indic-first field staff:** Nearly 98% of India's internet users consume Indic content [[Sources#^src-170|170]] and IIBF DRA exams run across regional languages [[Sources#^src-167|167]]; shipping without Hindi/Marathi i18n and outside field testing creates usability blockers ([[04 Stress Test]] #20; `OQ-12` in [[Open Questions]]).
6. **Multi-device logins and offline call prompts:** Allowing concurrent logins across devices risks duplicate sessions (`E4` enforces one active device per agent), while tapping "Call" offline must queue a `"call when online"` reminder rather than failing or falling back to an unmasked personal dialer ([[02 UX Brief#Journeys|02 UX Brief › J2]], [[04 API & Data Brief#Entities (key fields)|04 API & Data Brief › E4]]).

## 6. Compliance rules that apply

_Link each rule in the [[Compliance Rules Register]] and say how this function obeys it._

- [[Compliance Rules Register#CR-02 Call recording and retention|CR-02]]: In-app calling (`S17`) routes through the `TelephonyProvider` bridge (`F21`) with recording-consent notification and retention tracking rather than unrecorded personal dialer calls [[Research Report#^src-1|1]][[04 Stress Test]].
- [[Compliance Rules Register#CR-15 Vernacular borrower communication|CR-15]]: Supports regional agent UI (`en`/`hi`/`mr`) and displays borrower `preferred_language` so field interactions align with borrower comprehension [[Research Report#^src-17|17]][[04 Stress Test]].
- [[Compliance Rules Register#CR-17 Agent ID, authorisation and customer confidentiality|CR-17]]: Displays the agent's authorisation letter and ID card reference on-device and protects borrower/guarantor confidentiality via masked views [[Research Report#^src-17|17]].
- [[Compliance Rules Register#CR-20 Digital-lending pre-contact agent disclosure and data minimisation|CR-20]]: Limits app permissions strictly to foreground check-in GPS, camera (receipts), and mic (consented notes), barring access to phone contacts, call logs, or media [[Research Report#^src-8|8]].

## 7. How competitors do it

_Link notes in `03-competitors`. See [[Competitor Matrix]]._

- [[Manual Spreadsheets and WhatsApp]]: **no** — Agents rely on personal phones, spreadsheets, and ad-hoc messaging [[Research Report#^src-28|28]][[Sources#^src-140|140]].
- [[Credgenics]]: **yes** — `CG Collect` mobile app for field agents in 22+ languages (vendor claim) [[Research Report#^src-22|22]][[Sources#^src-104|104]].
- [[Mobicule mCollect]]: **yes** — Dedicated Android field app (`mCollect Bank`, `mCollect Prime`) [[Research Report#^src-24|24]][[Research Report#^src-25|25]][[Sources#^src-122|122]].
- [[Bank In-House Apps]]: **yes** — Dedicated Android apps for viewing cases, calling, logging visits, and capturing feedback [[Research Report#^src-26|26]][[Sources#^src-126|126]].
- [[DPDzero]]: **unknown** — Markets digitally tracked field advisors [[Sources#^src-108|108]], but no public Play Store listing or lender-usable agent app was found.
- [[Vymo CollectIQ]]: **yes** — Mobile-first pocket CRM with customer context, call/visit auto-logging, and nudges (vendor claim) [[Sources#^src-115|115]][[Sources#^src-117|117]].
- [[Spocto X]]: **partly** — `Field Plus` equips field officers with case prioritization and visit updates [[Sources#^src-112|112]], but no public Play Store listing was found to verify mobile UX.
- [[Channel Vendors]]: **no** — No field recovery agent mobile app.
- [[Enterprise Collections Suites]]: **yes** — Nucleus includes its `mCollect` mobile field app; CreditNirvana includes field routing/modules (vendor claim) [[Sources#^src-136|136]][[Sources#^src-138|138]].

See [[Competitor Matrix]].

## 8. Options and chosen approach

_What we considered, what we chose, and why._

**Current plan (draft, from [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]]):**

React Native app; worklist ordered by score and distance; timeline of every event on the case

**In the demo:** Real

**Differentiators involved:** [[Differentiator Register#D5 Field-Proof App|D5]]

**Options considered:**

1. **React Native (Expo dev build) + `expo-sqlite` + device-bound PIN/biometric session:**
   - *Pros:* Matches the team's TypeScript/React skills, builds a real installable Android APK with native SQLite, GPS (`expo-location`), audio (`expo-audio`), and background tasks [[Research Report#6a. Implementation options for the open decisions|Research Report §6a]][[Research Report#^src-82|82]].
   - *Cons:* Expo WorkManager background sync enforces a 15-minute minimum interval on Android [[Research Report#^src-82|82]]; requires discipline to keep UI lightweight on low-RAM ₹8k phones.
2. **Native Android (Kotlin + Room + WorkManager):**
   - *Pros:* Google's reference offline-first architecture [[Research Report#^src-62|62]] with tightest battery and memory control on low-end Android devices.
   - *Cons:* No team member has demonstrated Kotlin Android experience, threatening delivery across 23 requirements in 7 weeks [[Research Report#6a. Implementation options for the open decisions|Research Report §6a]].
3. **Progressive Web App (React PWA + IndexedDB + Service Worker):**
   - *Pros:* Single codebase shared with web dashboards; fastest initial UI build.
   - *Cons:* Weak browser GPS, audio capture, and background sync on budget Android browsers, and judges may not view a browser tab as a dedicated field app [[Research Report#6a. Implementation options for the open decisions|Research Report §6a]].

Sources: [[Research Report#6a. Implementation options for the open decisions|Research Report §6a]], [[Research Report#^src-62|62]], [[Research Report#^src-82|82]], [[04 Stress Test]] #1/#2/#20.

**Decision:** not yet recorded in [[Decision Log]].

## 9. Dependencies

_What this needs from other requirements, and what needs this._

- Related requirements: [[R04 Allocation|R4]] · [[R06 Visit and Location Tracking|R6]] · [[R07 Offline Capability|R7]] · [[R20 Borrower Note Capture|R20]] · [[R21 Shared Case Record|R21]]
- Draft features that carry it:
  - F5 Agent worklist and case timeline ([[01 Product Brief#Features|Product Brief › Features]])

## 10. Acceptance criteria

_What a judge can see that proves it works. Each line must be testable._

> **Derived by AI on 2026-12-05 from the decided rules; accepted when the note was locked on 2026-12-05.** Each line checks the proposed rules in §3 and changes when they change. The ID (`R05-AC1` …) is proposed as the test ID in [[Test Plan]] and [[Traceability Matrix]]. **Live**: shown in the demo; **Test**: automated test; **Slide**: shown as evidence, not run. These replace the draft lines copied from [[01 Product Brief]].

1. **R05-AC1** (Live) The worklist shows all and only the agent's in-scope cases in one list, in the same order as the manager's queue, with promises due today and promises broken since the last sync on top and not-yet-visitable cases at the bottom with their chip (R05-BR1, R05-BR3).
2. **R05-AC2** (Test) Each row shows the fields in R05-BR2, and no response the app receives contains a raw phone number (R05-BR2, [[R17 Role Permissions|R17]]-BR2).
3. **R05-AC3** (Live) The case screen shows amounts split into principal, interest and penal charges, the score with three reasons, the full timeline newest first, and the agent's ID card and authorisation letter one tap away (R05-BR4).
4. **R05-AC4** (Test) Every forbidden action in R05-BR6 is absent from the app, and the server refuses it when called directly (R05-BR6).
5. **R05-AC5** (Test) An outcome uses only the R05-BR7 codes; a result is accepted only when the borrower or guarantor was reached; `PROMISED`, `PAID_NOW`, `CLAIMS_PAID` and `DISPUTE` open their forms (R05-BR7).
6. **R05-AC6** (Live) Switching the app to Hindi or Marathi changes all app text (R05-BR8).

## 11. Open questions

_Anything unanswered. Tick when answered and move the answer into the section above._

- [x] What does one worklist row show, and how is the list ordered?
  - **Decided 2026-12-05:** accepted as proposed: R05-BR1, R05-BR2, R05-BR3.
- [x] What can an agent do on a case, and what is forbidden?
  - **Decided 2026-12-05:** accepted as proposed: R05-BR4, R05-BR5, R05-BR6.
- [x] Which call and visit outcome codes exist?
  - **Decided 2026-12-05:** accepted as proposed: R05-BR7.

Vault-wide questions live in [[Open Questions]].

## Sources

- [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]]
- [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope]]
