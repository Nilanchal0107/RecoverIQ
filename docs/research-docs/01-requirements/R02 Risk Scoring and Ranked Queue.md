---
type: requirement
id: R02
priority: must
status: researching
owner: AI
updated: 2026-12-01
tags: [requirement]
---

# R02 Risk Scoring and Ranked Queue

> **Status: researching (drafted by AI, pending teammate review).** Pre-filled on 2026-11-13 from the frozen [[Research Report]]. The "current plan" below is a draft until this note is `locked`. How to fill it in: [[Conventions]].

## 1. What the problem statement says

> "calculate a dynamic score for every case, with reasons, using rulebased logic or AI, and rank the work queue by priority" (Core)

Source: [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope]], verbatim text in [[Original-Problem-Statement]].

**Our reading:** Each case gets a number saying how likely it is to need effort or to pay, plus the reasons behind that number, and the work queue is sorted by it [[Original-Problem-Statement]]. "Dynamic" means the score changes as the case changes (a payment, a broken promise, a new DPD) rather than being computed once [[Original-Problem-Statement]]. Rule-based points or AI are both acceptable [[Original-Problem-Statement]]. **Why it matters:** the statement's core complaint is that "every delinquent account is treated alike" [[Original-Problem-Statement]]; a ranked queue is how a team with limited agents works the right accounts first. Reasons matter because an agent or manager who cannot see why a case ranks high will not trust the order, and only one prior student prototype offered explainable scores [[Research Report#^src-37|37]]. See [[G4 Collecting the Money#Risk Score and Scorecard|risk score]]. **Not settled here:** inputs, scale, and what counts as high or low (section 11).

## 2. Users, trigger, inputs, outputs

_Who uses it, what starts it, what goes in, what comes out._

- **Personas:** [[P2 Level-2 Manager|P2]] inspects the ranked branch queue (`S3`, `S4`) to prioritise work (`F2`); [[P1 Field Recovery Agent|P1]] works the priority-sorted mobile worklist (`S14`); [[P3 Level-1 Manager|P3]] reviews score fairness and model updates ([[R14 Learning Loop|R14]]).
- **Trigger:** Case intake/update ([[R01 Case Intake|R1]] / `O26`), payment/PTP/visit/call case events, or scheduled DPD aging calling the scoring endpoint (`O39` in [[04 API & Data Brief#Operations|04 API & Data Brief]]).
- **Inputs:** Behavioural case and loan features — DPD, bounce count, missed EMIs, PTP kept/broken history, and contactability/response history ([[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]]); location/pin-code/city features are excluded to prevent proxy bias ([[04 Stress Test]] #20).
- **Outputs:** Numeric priority `Score` (`0–100` in draft `E9`), active `model_version_id` (`E25`), top-3 plain-language reasons in the user's language ([[Differentiator Register#D8 Plain-Language Reason Codes|D8]]), and a priority-ordered queue (`S3`, `S14`) ([[Feature Catalogue|F2]], [[04 API & Data Brief#Entities (key fields)|04 API & Data Brief › E9]]).

## 3. Business rules

_Number each rule `R02-BR1`, `R02-BR2`, … One rule per line, with exact values._

_To research._

## 4. States and transitions

_The statuses this function owns and what moves a record between them. Write "Not applicable" if none._

_To research._

## 5. Edge cases and failures

_What can go wrong, and what the system does in each case._

1. **Origination-dataset feature mismatch:** Kaggle's L&T Vehicle Loan Default dataset predicts first-EMI default at origination using LTV, bureau, and demographic fields rather than overdue-collection features (bounces, DPD, PTP history) [[Research Report#^src-69|69]], breaking SHAP reason alignment unless behavioural instalment tables (`Home Credit`) are used [[Research Report#^src-70|70]] ([[04 Stress Test]] #8).
2. **Geographic proxy discrimination:** Including pin code or city in the risk model acts as a proxy for caste or community in India and skews high-risk field routing toward specific localities ([[04 Stress Test]] #20 / Quick checks; [[Differentiator Register#D8 Plain-Language Reason Codes|D8]]).
3. **AI service downtime (`503`) or tunnel drop:** If the Python FastAPI/LightGBM service is offline or unreachable over the dev tunnel, queue scoring stalls unless an automatic deterministic rules-scorecard fallback runs in Spring Boot ([[04 API & Data Brief#Operations|04 API & Data Brief › O39]]; [[Research Report#7f. Demo safety|Research Report §7f]]).
4. **Fragmented SMA/NPA tabs hiding unified priority:** `Canara Loan Recovery` reviews show SWL, SMA, and NPA portfolios split across separate tabs rather than one dynamic work queue [[Field App Review Themes]][[Research Report#^src-27|27]].
5. **Opaque vendor scores without reasons:** Commercial suites market AI scoring without documented plain-language reason codes ([[Competitor Matrix]]), hurting manager (`P2`/`P3`) auditability and trust ([[P3 Level-1 Manager]]).
6. **Unverified Kaggle dataset licence terms:** Using L&T or Home Credit datasets without checking competition/dataset terms risks violating hackathon third-party attribution rules (`T&C 06`) ([[04 Stress Test]] #8/#21; `OQ-01` in [[Open Questions]]).

## 6. Compliance rules that apply

_Link each rule in the [[Compliance Rules Register]] and say how this function obeys it._

- [[Compliance Rules Register#CR-23 Hackathon originality, IP and third-party attribution|CR-23]]: Any external ML training dataset (`Home Credit` / `L&T`) and scoring library must have verified licences (`OQ-01`) and attribution, with synthetic demo outputs labelled honestly [[Rules#Terms & Conditions (last updated 20 Oct 2026)|Rules › T&C]][[04 Stress Test]].

## 7. How competitors do it

_Link notes in `03-competitors`. See [[Competitor Matrix]]._

- [[Manual Spreadsheets and WhatsApp]]: **no** — No dynamic scoring; accounts are worked flatly or by "gut feel" [[Sources#^src-140|140]].
- [[Credgenics]]: **yes** — ML recoverability and reachability scoring prioritizes accounts (vendor claim) [[Sources#^src-101|101]]; plain-language agent reason codes are `unknown`.
- [[Mobicule mCollect]]: **yes** — AI/ML risk categorization (High/Medium/Low) and scoring (vendor claim) [[Sources#^src-121|121]][[Sources#^src-125|125]]; plain-language agent reason codes are `unknown`.
- [[Bank In-House Apps]]: **no** — `Canara` reviews note static SWL/NPA/SMA tabs rather than one dynamic priority-scored worklist [[Research Report#^src-27|27]].
- [[DPDzero]]: **yes** — Propensity-to-pay and behavioral cohorting prioritizes accounts (vendor claim) [[Sources#^src-108|108]]; plain-language reason codes are `unknown`.
- [[Vymo CollectIQ]]: **yes** — AI/ML prioritization and risk profiling rank field queues (vendor claim) [[Sources#^src-116|116]][[Sources#^src-117|117]]; plain-language reason codes are `unknown`.
- [[Spocto X]]: **yes** — `Spocto Score` prioritizes high-risk/high-propensity accounts on upload (vendor claim) [[Sources#^src-111|111]]; plain-language reason codes are `unknown`.
- [[Channel Vendors]]: **no** — Relies on upstream lender CRM/LMS for delinquency risk scoring.
- [[Enterprise Collections Suites]]: **yes** — Classification queues, ML scoring, and 3-month EWS forecasting (vendor claim) [[Sources#^src-135|135]][[Sources#^src-137|137]]; plain-language agent reason codes are `unknown`.

See [[Competitor Matrix]].

## 8. Options and chosen approach

_What we considered, what we chose, and why._

**Current plan (draft, from [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]]):**

v1 points scorecard (DPD, bounces, PTP history, contactability) with reason strings → v2 LightGBM trained on Home Credit [[G1 Money and Loans#Instalment|instalment]] behaviour [[Research Report#^src-70|70]] (L&T [[Research Report#^src-69|69]] is a first-EMI default dataset and doesn't match collections), SHAP top-3 reasons in plain words (D8). Pin code, city and other location features are **excluded** from the model (proxy-discrimination risk). Score recomputed on every case event

**In the demo:** Real (model trained on a proxy dataset; stated)

**Differentiators involved:** [[Differentiator Register#D8 Plain-Language Reason Codes|D8]]

**External services:** [[Integration - Risk Model Training Data]]

**Options considered:**

1. **Deterministic points scorecard only:**
   - *Pros:* Explainable from day 1 with zero external training data or GPU dependency, similar to `Lejit`'s deterministic 0–100 score [[Research Report#^src-37|37]].
   - *Cons:* Static rule weights do not learn non-linear patterns (`R14`, `R24` AI bonus) [[Research Report#6a. Implementation options for the open decisions|Research Report §6a]].
2. **ML-only LightGBM trained on origination data (L&T):**
   - *Pros:* Uses Indian loan features [[Research Report#^src-69|69]] and meets `R24` AI expectations.
   - *Cons:* L&T predicts first-EMI origination default rather than delinquent recovery [[04 Stress Test]]; fails if the AI microservice is unavailable; uncalibrated scores lack auditability [[Research Report#^src-40|40]].
3. **Hybrid pipeline (Scorecard v1 fallback + LightGBM/SHAP v2 on Home Credit instalment history, excluding location):**
   - *Pros:* Works reliably with v1 fallback (`503`-safe), delivers calibrated AI scores + top-3 plain-language SHAP reasons (`D8`), fits `R14` manager approval, and excludes location proxy bias (`K9`, `K20`) [[Research Report#6a. Implementation options for the open decisions|Research Report §6a]][[Research Report#^src-70|70]][[04 Stress Test]].
   - *Cons:* Requires managing a Python AI service and confirming Home Credit licence terms (`OQ-01`) [[Open Questions]].

Sources: [[Research Report#6a. Implementation options for the open decisions|Research Report §6a]], [[Research Report#7a. Requirements coverage (Prescribed mode)|§7a]], [[04 Stress Test]] #8/#20, [[Differentiator Register#D8 Plain-Language Reason Codes|D8]], [[Research Report#^src-37|37]][[Research Report#^src-40|40]][[Research Report#^src-69|69]][[Research Report#^src-70|70]].

**Decision:** not yet recorded in [[Decision Log]].

## 9. Dependencies

_What this needs from other requirements, and what needs this._

- Related requirements: [[R01 Case Intake|R1]] · [[R03 Channel Decision|R3]] · [[R14 Learning Loop|R14]] · [[R24 AI-Driven Approach|R24]]
- Draft features that carry it:
  - F2 Risk scoring with reasons ([[01 Product Brief#Features|Product Brief › Features]])

## 10. Acceptance criteria

_What a judge can see that proves it works. Each line must be testable._

- Draft from F2: Every case has a score + ≥ 1 reason · the queue is sorted by score · the score updates on case events

_To research._

## 11. Open questions

_Anything unanswered. Tick when answered and move the answer into the section above._

- [ ] Which inputs feed the score, and what weight does each carry in the first version?
- [ ] What is the score scale, and what counts as high versus low?
- [ ] When is a score recalculated, and how is each reason worded for the user?

Vault-wide questions live in [[Open Questions]].

## Sources

- [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]]
- [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope]]
