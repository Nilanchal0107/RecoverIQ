---
type: requirement
id: R19
priority: must
status: locked
owner: AI
updated: 2026-12-06
tags: [requirement]
---

# R19 Sentiment View

> **Status: researching (drafted by AI, pending teammate review).** Pre-filled on 2026-11-13 from the frozen [[Research Report]]. The "current plan" below is a draft until this note is `locked`. How to fill it in: [[Conventions]].

## 1. What the problem statement says

> "Sentiment is aggregated by city and by state as well the individual person" (Essentials)

Source: [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope]], verbatim text in [[Original-Problem-Statement]].

**Our reading:** A view of borrower repayment mood, positive or negative, for each person and rolled up by city and by state [[Original-Problem-Statement]]. **Why it matters:** managers and executives can spot where stress is building, for example a state where many borrowers report crop loss, and plan before accounts roll into worse buckets. Regional stress is real: microfinance loans 31–180 days overdue rose from 2.1% to 6.4% of the portfolio between Mar and Dec 2024 [[Research Report#^src-6|6]]. The statement does not say where sentiment comes from [[Research Report#1. Problem decoded|Research Report §1]]; [[Assumptions#AS3 Sentiment source|AS3]] takes every borrower signal (notes, call and visit outcomes, nudge replies, PTP results), which ties this to [[R20 Borrower Note Capture|R20]]. **Not settled here:** inputs and scale, roll-up rules and minimum sample size, and what a viewer does with it (section 11).

**Assumptions in force:** [[Assumptions#AS3 Sentiment source|AS3]]

## 2. Users, trigger, inputs, outputs

_Who uses it, what starts it, what goes in, what comes out._

- **Personas:** [[P4 Executive|P4]] inspects state/city repayment mood on the choropleth map (`S9`, `F19`); [[P3 Level-1 Manager|P3]] drills down to regional/city stress and grievance spikes (`S9`); [[P2 Level-2 Manager|P2]] inspects person-level sentiment and reasons on case detail (`S4`).
- **Trigger:** Scheduled sentiment batch job (`O38`) classifies new text signals via the AI service (`O41`), or `P3`/`P4` drills down across geographic levels on `S9` (`O22` in [[04 API & Data Brief#Operations|04 API & Data Brief]]).
- **Inputs:** Pseudonymised borrower signals per [[Assumptions#AS3 Sentiment source|AS3]] — captured borrower notes/transcripts (`E13`, [[R20 Borrower Note Capture|R20]]), call/visit outcomes (`E11`), nudge replies, and PTP kept/broken outcomes (`E14`) — joined with borrower `city` and `state` (`E6`).
- **Outputs:** Person-level sentiment scores (`-1` / `0` / `+1`) with plain-language reason strings (`E13`), `SentimentAggregate` roll-ups by city and state (`E26`, showing `mean`, sample count `n`, and top reasons), and an interactive choropleth map (`S9`) badged `"demo data"` ([[Feature Catalogue|F19]], [[02 UX Brief#Screen inventory|02 UX Brief › S9]]).

## 3. Business rules

_Number each rule `R19-BR1`, `R19-BR2`, … One rule per line, with exact values._

> **Decided by the owner on 2026-12-06 (wave 4 grilling sitting, [[Decision Log]]).** Every rule below was accepted as written. Numbers marked "a starting point, not sourced" are now decisions; field interviews (`OQ-06`) may revise them through the change process in [[Conventions]] §4.

1. **R19-BR1 Signals and scale** ([[Assumptions#AS3 Sentiment source|AS3]]). Each signal scores −1, 0 or +1:

   | Signal | How it is scored |
   |---|---|
   | Note text or transcript ([[R20 Borrower Note Capture\|R20]]) | Sentiment model ([[Integration - Sentiment Model]]); confidence below **0.6** counts as 0 |
   | Reply to a nudge (WhatsApp, SMS) | Same model |
   | Call or visit outcome ([[R05 Agent Mobile App\|R5]]-BR7) | `PROMISED`, `PAID_NOW` +1 · `CALLBACK` 0 · `REFUSED`, `HARDSHIP` −1 · no contact (`NO_ANSWER`, `WRONG_NUMBER` …) is not a signal |
   | Promise ([[R11 Promise-to-Pay and Escalation\|R11]]-BR3) | `KEPT` +1 · `PARTIALLY_KEPT` 0 · `BROKEN` −1 |

   Each signal stores its reason: the note excerpt (first 80 characters, personal data masked) with the label and confidence, or the outcome code. The model version is stored with every label.
2. **R19-BR2 Person score.** Mean of the person's signals in the last **90 days**, each weighted by recency (half-life **30 days**), giving −1 to +1. Bands: Negative below −0.33, Neutral, Positive above +0.33 (a starting point, not sourced).
3. **R19-BR3 City and state roll-up.** Over borrowers with at least one signal in 90 days: the share Negative / Neutral / Positive and the mean, with `n` always shown. A city or state with **n < 10** borrowers is shown grey, "too few to show" (a starting point, not sourced); this also stops a small town's tile from pointing at one person. State comes from the borrower's pin code. Top 3 reasons: the most frequent outcome codes among Negative borrowers.
4. **R19-BR4 What people do with it.** It informs, it does not act:
   - Executive and L1: a watch-list of cities and states where the Negative share rose **10** points or more against the previous 30 days (a starting point, not sourced); from there, open the case list, or raise a threshold change through [[R14 Learning Loop|R14]]-BR2.
   - L2 and the agent: the person's band and reasons on the case, to choose the approach (for example, `HARDSHIP` → refer for restructuring).
   - Sentiment is never a score input ([[R02 Risk Scoring and Ranked Queue|R2]]-BR2) and never raises contact frequency, so a distressed borrower is not chased harder ([[Compliance Rules Register#CR-06 No harsh methods|CR-06]]).
5. **R19-BR5 Who sees what.** Agent: own cases' person band. L2: branch. L1: region map and lists. Executive: lender map, aggregates only ([[R17 Role Permissions|R17]]-BR3).
6. **R19-BR6 Running it.** A nightly batch on new signals only, never alongside speech-to-text (§5 case 2); a "Run now" button in demo mode. If the model is unavailable, keyword rules score the text and the label says "rules". The map carries the "demo data" badge and the OSM attribution ([[Compliance Rules Register#CR-23 Hackathon originality, IP and third-party attribution|CR-23]]).

## 4. States and transitions

_The statuses this function owns and what moves a record between them. Write "Not applicable" if none._

Not applicable. Sentiment is a value with history.

## 5. Edge cases and failures

_What can go wrong, and what the system does in each case._

1. **Synthetic sentiment "self-portrait" inventing real-state claims:** If an LLM generates synthetic notes and another LLM scores them, state views invent conclusions about real states (e.g., *"Maharashtra is negative"*); must seed priors from cited CRIF state delinquency data [[Research Report#^src-6|6]], display sample counts `n`, and badge the map `"demo data"` ([[04 Stress Test]] #9 / Quick checks).
2. **CPU contention with STT:** AI runs on dev-laptop CPUs only ([[Decision Log]] 2026-12-04), so sentiment must run as a nightly batch and never alongside live IndicConformer STT ([[04 Stress Test]] #13).
3. **Code-mixed Hinglish and Indic text misclassification:** Borrowers and agents mix Hindi, Marathi, and English scripts; benchmark accuracy must be checked manually rather than assuming zero-shot perfection ([[03 Data and APIs#6. Sentiment (Indian languages / Hinglish)|03 Data and APIs §6]]; [[Research Report#5. Data and APIs|Research Report §5]]).
4. **Cloud LLM free-tier PII exposure:** Sending unmasked notes to Gemini's free tier leaks borrower context because Google docs state free-tier data is *"Used to improve our products"* [[03 Data and APIs#6. Sentiment (Indian languages / Hinglish)|03 Data and APIs §6]]; PII must stay local or masked ([[04 Stress Test]] #12).
5. **Small-sample city noise and OSM tile limits:** Cities with only 1–2 notes skew averages unless minimum `n` is displayed or gated (open in §11), and web map tiles must carry OSM attribution without bulk caching [[Research Report#^src-66|66]].

## 6. Compliance rules that apply

_Link each rule in the [[Compliance Rules Register]] and say how this function obeys it._

- [[Compliance Rules Register#CR-23 Hackathon originality, IP and third-party attribution|CR-23]]: Requires labelling synthetic sentiment maps honestly as demo data (`S4`), attributing open models (`XLM-RoBERTa` sentiment / `MuRIL`) and seeded CRIF state sources, and avoiding invented performance claims [[Rules#Terms & Conditions (last updated 20 Oct 2026)|Rules › T&C]][[04 Stress Test]].

## 7. How competitors do it

_Link notes in `03-competitors`. See [[Competitor Matrix]]._

- [[Manual Spreadsheets and WhatsApp]]: **no** — No borrower sentiment tracking or geographic aggregation.
- [[Credgenics]]: **partly** — `Swara` and analytics analyze call sentiment and intent (vendor claim) [[Sources#^src-105|105]]; city/state geographic sentiment aggregation is `unknown`.
- [[Mobicule mCollect]]: **partly** — Vocal sentiment/tone analysis on voice calls triggers human escalation (vendor claim) [[Sources#^src-124|124]][[Sources#^src-125|125]]; city/state geographic sentiment aggregation is `unknown`.
- [[Bank In-House Apps]]: **no** — No borrower sentiment analysis or city/state view documented.
- [[DPDzero]]: **partly** — Voice AI detects live intent, refusal, and distress during calls (vendor claim) [[Sources#^src-108|108]]; city/state sentiment aggregation is `unknown`.
- [[Vymo CollectIQ]]: **unknown** — No city/state borrower sentiment aggregation documented.
- [[Spocto X]]: **partly** — `YuCI` monitors real-time conversational risk/tone (vendor claim) [[Sources#^src-114|114]]; city/state sentiment aggregation is `unknown`.
- [[Channel Vendors]]: **partly** — Voicebots detect call tone/intent [[Research Report#^src-32|32]]; no geographic city/state borrower sentiment map.
- [[Enterprise Collections Suites]]: **partly** — `Maestro` performs call-level emotion and intent detection (vendor claim) [[Sources#^src-138|138]]; city/state sentiment aggregation is `unknown`.

See [[Competitor Matrix]].

## 8. Options and chosen approach

_What we considered, what we chose, and why._

**Current plan (draft, from [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]]):**

Every borrower note, call outcome and nudge reply is labelled −1 / 0 / +1 by a small multilingual sentiment model (XLM-RoBERTa, Cardiff NLP) on CPU in a nightly batch (not alongside speech-to-text) ([[Decision Log]] 2026-12-04) → aggregated per person, city and state → shown on a choropleth map with the reasons behind each label (AS3). The synthetic data generator is seeded from cited state stress figures (e.g. [[G2 Who Lends and Who Sets the Rules#Credit Bureau and Credit Score|CRIF]] [[Research Report#^src-6|6]]), so the map is not a self-portrait of random noise; it is labelled as a demo

**In the demo:** Real pipeline; synthetic notes (stated)

**External services:** [[Integration - Sentiment Model]]

**Options considered:**

1. **Chosen (2026-12-04): batch CPU `XLM-RoBERTa` multilingual sentiment (`cardiffnlp/twitter-xlm-roberta-base-sentiment`, `{−1, 0, +1}` + driver keywords) → SQL person/city/state roll-up + Leaflet choropleth:**
   - *Pros:* ₹0, ready-made (no labelled dataset needed), small enough for laptop CPUs, three classes map directly to `{−1, 0, +1}`, keeps borrower text off external clouds; trained on tweets in 8 languages including Hindi.
   - *Cons:* Marathi and Hinglish are zero-shot ⚠, so spot-check ~100 labels by hand; reasons come from driver keywords, not generated text.
2. **Fine-tuned `MuRIL` (`google/muril-base-cased`) or `IndicBERT v2` classifier:**
   - *Pros:* Apache-2.0 / MIT licence, fast batch and CPU-friendly inference (avoiding GPU contention with STT), and built for 17–23 Indian languages including transliterated Hinglish [[Research Report#^src-60|60]][[03 Data and APIs#6. Sentiment (Indian languages / Hinglish)|03 Data and APIs §6]].
   - *Cons:* No labelled Indic debt-collections sentiment dataset exists off the shelf, requiring bootstrapping labels via Gemma/Qwen first [[03 Data and APIs#6. Sentiment (Indian languages / Hinglish)|03 Data and APIs §6]].
3. **Cloud LLM free tier (`Gemini` / `Groq`) on masked text:**
   - *Pros:* No local compute load.
   - *Cons:* Gemini free-tier inputs are used to improve Google products [[03 Data and APIs#6. Sentiment (Indian languages / Hinglish)|03 Data and APIs §6]], and external transit triggers data-residency concerns (`CR-09`, [[04 Stress Test]] #12).
4. **Batch local Ollama Gemma 3 4B (`{−1, 0, +1, reason}`)** (the 2026-11-09 choice, dropped):
   - *Pros:* Plain-language reasons alongside scores (`S9`), 140+ languages [[Research Report#^src-61|61]].
   - *Cons:* Needs ~3.4 GB of GPU memory; too slow on the laptop CPUs the team now uses ([[Decision Log]] 2026-12-04).

Sources: [[Research Report#5. Data and APIs|Research Report §5]], [[Research Report#7a. Requirements coverage (Prescribed mode)|§7a]], [[03 Data and APIs#6. Sentiment (Indian languages / Hinglish)|03 Data and APIs §6]], [[04 Stress Test]] #9/#13, [[Research Report#^src-60|60]][[Research Report#^src-61|61]].

**Decision:** not yet recorded in [[Decision Log]].

## 9. Dependencies

_What this needs from other requirements, and what needs this._

- Related requirements: [[R12 Dashboards|R12]] · [[R20 Borrower Note Capture|R20]]
- Draft features that carry it:
  - F19 Sentiment pipeline + map ([[01 Product Brief#Features|Product Brief › Features]])

## 10. Acceptance criteria

_What a judge can see that proves it works. Each line must be testable._

> **Derived by AI on 2026-12-05 from the decided rules; accepted when the note was locked on 2026-12-06.** (Input to [[PRD]] and [[Traceability Matrix]].) Each line checks the proposed rules in §3 and changes when they change. The ID (`R19-AC1` …) is proposed as the test ID in [[Test Plan]] and [[Traceability Matrix]]. **Live**: shown in the demo; **Test**: automated test; **Slide**: shown as evidence, not run. These replace the draft lines copied from [[01 Product Brief]].

1. **R19-AC1** (Test) Each signal type is scored as the R19-BR1 table says; model confidence below 0.6 counts as 0; every label stores its reason and model version (R19-BR1).
2. **R19-AC2** (Test) A person's score is the recency-weighted mean of the last 90 days (half-life 30 days), banded at −0.33 and +0.33 (R19-BR2).
3. **R19-AC3** (Live) The map shows state and city shares with `n`; an area with `n` < 10 is grey, "too few to show"; drill-down shows the top 3 reasons; the map carries the "demo data" badge and the OSM attribution (R19-BR3, R19-BR6).
4. **R19-AC4** (Test) Sentiment is never a score input and never raises contact frequency ([[R02 Risk Scoring and Ranked Queue|R2]]-BR3, R19-BR4).
5. **R19-AC5** (Test) Each role sees the level R19-BR5 gives it; the Executive sees aggregates only (R19-BR5).
6. **R19-AC6** (Test) With the model unavailable, keyword rules score the text and the label says "rules"; the batch never runs while speech-to-text is running (R19-BR6).

## 11. Open questions

_Anything unanswered. Tick when answered and move the answer into the section above._

- [x] Which inputs produce sentiment, and on what scale?
  - **Decided 2026-12-06:** accepted as proposed: R19-BR1, R19-BR2.
- [x] How are person scores rolled up to city and state (minimum sample size)?
  - **Decided 2026-12-06:** accepted as proposed: R19-BR3.
- [x] What does a manager or executive do with the view?
  - **Decided 2026-12-06:** accepted as proposed: R19-BR4, R19-BR5.

Vault-wide questions live in [[Open Questions]].

## Sources

- [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]]
- [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope]]
