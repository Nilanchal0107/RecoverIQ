---
type: requirement
id: R15
priority: must
status: stub
owner: 
updated: 2026-11-13
tags: [requirement]
---

# R15 Audit and Compliance

> **Status: stub. Do not build from this note yet.** Pre-filled on 2026-11-13 from the frozen [[Research Report]]. The "current plan" below is a draft until this note is `locked`. How to fill it in: [[Conventions]].

## 1. What the problem statement says

> "log every action and enforce contact-time and fairpractice rules" (Core)

Source: [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope]], verbatim text in [[Original-Problem-Statement]].

**Our reading:** _To research._

## 2. Users, trigger, inputs, outputs

_Who uses it, what starts it, what goes in, what comes out._

- Personas (from draft features): [[P1 Field Recovery Agent|P1]] · [[P2 Level-2 Manager|P2]] · [[P3 Level-1 Manager|P3]]

_To research._

## 3. Business rules

_Number each rule `R15-BR1`, `R15-BR2`, … One rule per line, with exact values._

_To research._

## 4. States and transitions

_The statuses this function owns and what moves a record between them. Write "Not applicable" if none._

_To research._

## 5. Edge cases and failures

_What can go wrong, and what the system does in each case._

_To research._

## 6. Compliance rules that apply

_Link each rule in the [[Compliance Rules Register]] and say how this function obeys it._

- [[Compliance Rules Register#CR-01 Contact window|CR-01]]: _To research._
- [[Compliance Rules Register#CR-02 Call recording and retention|CR-02]]: _To research._
- [[Compliance Rules Register#CR-03 Pre-visit notice|CR-03]]: _To research._

## 7. How competitors do it

_Link notes in `03-competitors`. See [[Competitor Matrix]]._

_To research._

## 8. Options and chosen approach

_What we considered, what we chose, and why._

**Current plan (draft, from [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]]):**

Append-only, hash-chained audit log (tamper-evident; retention purges leave a tombstone with its hash, so the chain survives). **Compliance Guard (D1)**:
• blocks out-of-window contact;
• enforces 24 h notice before the first visit and shows a "visitable from" time;
• allocates only IIBF-certified agents, honouring the 1-year grace for existing agents;
• adds the grievance footer [[Research Report#^src-1|1]].
**Enforced online, verified on sync:** the rule table ships to the phone and is checked locally, actions carry the GPS fix time (harder to fake than the phone clock), and the server re-checks everything on sync and flags late violations.
**Calls (para 100P):** agents call through an in-app `TelephonyProvider`. The number is never shown to the agent. In the demo, a mock bridge stores a consented recording with a 6-month retention timer. In production the slot takes the lender's 1600-series click-to-call provider [[Research Report#^src-11|11]]. Ordinary Android apps cannot record calls themselves [[Research Report#^src-80|80]]. In-person visits can be recorded with consent through the app microphone

**In the demo:** Real

**Differentiators involved:** [[Differentiator Register#D1 Compliance Guard|D1]]

**Options considered:** _To research._

**Decision:** not yet recorded in [[Decision Log]].

## 9. Dependencies

_What this needs from other requirements, and what needs this._

- Related requirements: [[R06 Visit and Location Tracking|R6]] · [[R08 Digital Nudges|R8]] · [[R16 Security and Privacy|R16]]
- Draft features that carry it:
  - F15 Compliance Guard + evidence pack (D1) ([[01 Product Brief#Features|Product Brief › Features]])
  - F16 Hash-chained audit log ([[01 Product Brief#Features|Product Brief › Features]])
  - F21 Telephony bridge ([[01 Product Brief#Features|Product Brief › Features]])

## 10. Acceptance criteria

_What a judge can see that proves it works. Each line must be testable._

- Draft from F15: An out-of-window action is blocked online and flagged on sync if done offline · the evidence pack lists every contact with its check result
- Draft from F16: Tampering with a row breaks verification · a purge keeps the chain valid
- Draft from F21: Agent never sees the number · recording exists for each bridged call in the demo · **TBD — owner decision needed (S2)**

_To research._

## 11. Open questions

_Anything unanswered. Tick when answered and move the answer into the section above._

- [ ] Which actions are logged, and what does each log entry contain?
- [ ] Which rules are hard blocks and which are warnings?
- [ ] What goes into an evidence pack, and who may export it?

Vault-wide questions live in [[Open Questions]].

## Sources

- [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]]
- [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope]]
