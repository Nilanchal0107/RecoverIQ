---
type: requirement
id: R16
priority: must
status: stub
owner: 
updated: 2026-11-13
tags: [requirement]
---

# R16 Security and Privacy

> **Status: stub. Do not build from this note yet.** Pre-filled on 2026-11-13 from the frozen [[Research Report]]. The "current plan" below is a draft until this note is `locked`. How to fill it in: [[Conventions]].

## 1. What the problem statement says

> "least-privilege role-based access, encryption, masked customer data, and a data-retention policy" (Core)

Source: [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope]], verbatim text in [[Original-Problem-Statement]].

**Our reading:** _To research._

## 2. Users, trigger, inputs, outputs

_Who uses it, what starts it, what goes in, what comes out._

- Personas (from draft features): [[P1 Field Recovery Agent|P1]] · [[P3 Level-1 Manager|P3]]

_To research._

## 3. Business rules

_Number each rule `R16-BR1`, `R16-BR2`, … One rule per line, with exact values._

_To research._

## 4. States and transitions

_The statuses this function owns and what moves a record between them. Write "Not applicable" if none._

_To research._

## 5. Edge cases and failures

_What can go wrong, and what the system does in each case._

_To research._

## 6. Compliance rules that apply

_Link each rule in the [[Compliance Rules Register]] and say how this function obeys it._

- [[Compliance Rules Register#CR-02 Call recording and retention|CR-02]]: _To research._
- [[Compliance Rules Register#CR-09 Data stored in India|CR-09]]: _To research._
- [[Compliance Rules Register#CR-10 Masking, logs and breach reporting|CR-10]]: _To research._

## 7. How competitors do it

_Link notes in `03-competitors`. See [[Competitor Matrix]]._

_To research._

## 8. Options and chosen approach

_What we considered, what we chose, and why._

**Current plan (draft, from [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]]):**

Spring Security role-based access; PII columns encrypted (AES-GCM) with an HMAC blind index so `UNIQUE` lookups still work; masked by default (phone `98xxxxxx21`); agents call through the bridge, never the raw number; unmasking logged; retention jobs (6-month call records [[Research Report#^src-1|1]], 1-year logs [[Research Report#^src-9|9]]); TLS. AI service traffic stays inside India where possible; the cloud speech-to-text fallback is disclosed

**In the demo:** Real

**Options considered:** _To research._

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

Vault-wide questions live in [[Open Questions]].

## Sources

- [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]]
- [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope]]
