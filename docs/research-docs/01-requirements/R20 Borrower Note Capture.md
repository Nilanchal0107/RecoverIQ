---
type: requirement
id: R20
priority: must
status: stub
owner: 
updated: 2026-11-13
tags: [requirement]
---

# R20 Borrower Note Capture

> **Status: stub. Do not build from this note yet.** Pre-filled on 2026-11-13 from the frozen [[Research Report]]. The "current plan" below is a draft until this note is `locked`. How to fill it in: [[Conventions]].

## 1. What the problem statement says

> "by typing or by voice. Speech-to-text works in multiple local languages … saved to the case with a time stamp" (Essentials)

Source: [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope]], verbatim text in [[Original-Problem-Statement]].

**Our reading:** _To research._

## 2. Users, trigger, inputs, outputs

_Who uses it, what starts it, what goes in, what comes out._

- Personas (from draft features): [[P1 Field Recovery Agent|P1]]

_To research._

## 3. Business rules

_Number each rule `R20-BR1`, `R20-BR2`, … One rule per line, with exact values._

_To research._

## 4. States and transitions

_The statuses this function owns and what moves a record between them. Write "Not applicable" if none._

_To research._

## 5. Edge cases and failures

_What can go wrong, and what the system does in each case._

_To research._

## 6. Compliance rules that apply

_Link each rule in the [[Compliance Rules Register]] and say how this function obeys it._

_To research._

## 7. How competitors do it

_Link notes in `03-competitors`. See [[Competitor Matrix]]._

_To research._

## 8. Options and chosen approach

_What we considered, what we chose, and why._

**Current plan (draft, from [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]]):**

Typed or recorded on the phone (offline-capable; audio queued in the outbox) → IndicConformer (int8 encoder where possible, ⚠ community repack) on the AI service [[Research Report#^src-56|56]] → transcript + language + timestamp saved to the case. We record ~50 real voice notes in Hindi, Marathi and English from friends and family, with consent, and report the measured word error rate

**In the demo:** Real

**External services:** [[Integration - Speech-to-Text]]

**Options considered:** _To research._

**Decision:** not yet recorded in [[Decision Log]].

## 9. Dependencies

_What this needs from other requirements, and what needs this._

- Related requirements: [[R05 Agent Mobile App|R5]] · [[R07 Offline Capability|R7]] · [[R19 Sentiment View|R19]]
- Draft features that carry it:
  - F20 Borrower note capture + STT ([[01 Product Brief#Features|Product Brief › Features]])

## 10. Acceptance criteria

_What a judge can see that proves it works. Each line must be testable._

- Draft from F20: A Hindi or Marathi note produces a transcript on the case · WER reported on ~50 real samples

_To research._

## 11. Open questions

_Anything unanswered. Tick when answered and move the answer into the section above._

- [ ] Which languages are supported at launch?
- [ ] What happens to the audio after transcription (storage, consent, retention)?
- [ ] Can the agent correct a wrong transcript, and is the original kept?

Vault-wide questions live in [[Open Questions]].

## Sources

- [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]]
- [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope]]
