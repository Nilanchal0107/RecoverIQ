---
type: quality-requirement
id: R24
priority: bonus
status: researching
owner: AI
updated: 2026-12-01
tags: [requirement]
---

# R24 AI-Driven Approach

> **Status: researching (drafted by AI, pending teammate review).** Pre-filled on 2026-11-13 from the frozen [[Research Report]]. The "current plan" below is a draft until this note is `locked`. How to fill it in: [[Conventions]].

## 1. What the problem statement says

> "An AI-driven approach is encouraged, but rule-based logic is equally acceptable" (Business Req.)

Source: [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope]], verbatim text in [[Original-Problem-Statement]].

**Our reading:** Using AI (machine learning, speech recognition, language models) is encouraged but not required: rule-based logic is "equally acceptable" [[Original-Problem-Statement]]. It is the one bonus requirement; the other 23 are musts ([[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope]]). **Why it matters:** AI can add points for innovation, but in lending it must be explainable and must not be the only path, because a manager has to justify each decision and a demo must still work if a model fails. The research found most student entries stop at "Kaggle model + dashboard + SMS" [[Research Report#^src-35|35]][[Research Report#^src-36|36]], so AI on its own does not stand out. Places where the statement already invites AI: scoring ([[R02 Risk Scoring and Ranked Queue|R2]]), the learning loop ([[R14 Learning Loop|R14]]), speech-to-text ([[R20 Borrower Note Capture|R20]]) and sentiment ([[R19 Sentiment View|R19]]). **Not settled here:** where AI is used, its fallbacks, and what accuracy is claimed (section 6).

## 2. What it means in practice

_Turn the wording into something measurable or checkable._

- **Focused AI in four concrete workflow steps (excluding cut bloat):** Restricts AI to scoring (`[[R02 Risk Scoring and Ranked Queue|R2]]`), learning feedback (`[[R14 Learning Loop|R14]]`), multilingual voice-note STT (`[[R20 Borrower Note Capture|R20]]`), and borrower sentiment (`[[R19 Sentiment View|R19]]`), while cutting out-of-scope LLM voice negotiation (`D7`, `CR-02`/`CR-06` risks) and pre-delinquency (`D10`) ([[Differentiator Register]]):
  - *Propensity scoring:* LightGBM trained on `Home Credit` instalment-lateness behaviour [[Research Report#^src-70|70]] (not origination-only `L&T` [[Research Report#^src-69|69]]) emitting top-3 plain-language SHAP reasons (`[[Differentiator Register#D8 Plain-Language Reason Codes|D8]]`) with pin-code/city features excluded (`[[04 Stress Test]]` #20).
  - *Multilingual STT:* `IndicConformer 600M` (22 scheduled Indian languages [[Research Report#^src-56|56]]) running off-handset on the FastAPI AI worker (CPU), verified by measuring WER on `~50` real consented Hindi/Marathi/English recordings (`[[04 Stress Test]]` #9).
  - *Sentiment extraction:* Batch CPU `XLM-RoBERTa` multilingual sentiment (Cardiff NLP), with fine-tuned `MuRIL` [[Research Report#^src-60|60]] later, emitting `{−1, 0, +1}` + driver keywords over `[[Assumptions#AS3 Sentiment source|AS3]]` signals without sending unmasked PII to cloud free tiers that train on inputs (`[[03 Data and APIs#6. Sentiment (Indian languages / Hinglish)|03 Data and APIs §6]]`).
  - *Governed learning loop:* Nightly predicted-vs-actual comparison proposing explainable updates alongside a `5%` random hold-out [[Research Report#^src-43|43]], gated on `[[P3 Level-1 Manager|P3]]` approval (`O20`).
- **Rule-based parity & graceful degradation (`[[Original-Problem-Statement]]`):** Because rule-based logic is *"equally acceptable"* [[Original-Problem-Statement]], every AI endpoint (`O39`–`O41` in [[04 API & Data Brief#Operations|04 API & Data Brief]]) falls back cleanly (deterministic scorecard v1 on `503`, typed notes if STT fails, batch retry on sentiment), and batch sentiment avoids CPU contention with STT (`[[04 Stress Test]]` #13) while keeping budget Android phones light (`[[Field App Review Themes]]`).
- **Honest measurement & licences:** Under `S4` (`[[Open Questions]]`), the prototype demonstrates mechanisms without claiming lift percentages from synthetic outcomes (`[[04 Stress Test]]` #7/#9), backtests scoring on `Home Credit` real history, and verifies dataset/model licences (`OQ-01`, `OQ-02`, `[[04 Stress Test]]` #21).

## 3. Which functions carry it

_The requirements and features that together deliver this quality._

- Related requirements: [[R02 Risk Scoring and Ranked Queue|R2]] · [[R14 Learning Loop|R14]] · [[R19 Sentiment View|R19]] · [[R20 Borrower Note Capture|R20]]
- Draft features that carry it:
  - F2 Risk scoring with reasons ([[01 Product Brief#Features|Product Brief › Features]])
  - F14 Learning loop ([[01 Product Brief#Features|Product Brief › Features]])

## 4. How we prove it to judges

_What is shown live, what is shown on a slide._

- Draft from F2: Every case has a score + ≥ 1 reason · the queue is sorted by score · the score updates on case events
- Draft from F14: No model or weight change goes live without approval · the hold-out is excluded from treatment · the proposal shows its reasons

_To research._

## 5. Approach

_What we plan to do and why._

**Current plan (draft, from [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]]):**

ML score v2 + SHAP, STT, multilingual sentiment model, learning loop

**In the demo:** Real

**Options considered:** _To research._

**Decision:** not yet recorded in [[Decision Log]].

## 6. Open questions

_Anything unanswered. Tick when answered and move the answer into the section above._

- [ ] Where is AI used, and what is the rule-based fallback for each use?
- [ ] How is each AI output explained to its user?
- [ ] What do we claim about accuracy, and what evidence backs each claim?

Vault-wide questions live in [[Open Questions]].

## Sources

- [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]]
- [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope]]
