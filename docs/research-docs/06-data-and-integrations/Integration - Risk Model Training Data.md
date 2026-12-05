---
type: integration
status: locked
owner: AI
updated: 2026-12-06
tags: [integration]
---

# Integration - Risk Model Training Data

> **Status: locked (2026-12-06, wave 5 grilling sitting, [[Decision Log]]).** Owner decisions are recorded below; questions only a teammate or an outsider can answer were moved out under the lock rule in [[Conventions]] §4. Change it only through that section's change process.

## 1. Snapshot

- **Need:** Risk-model training and backtest ([[Research Report#7a. Requirements coverage (Prescribed mode)|R2]], [[Research Report#7a. Requirements coverage (Prescribed mode)|R14]])
- **Primary option:** Home Credit Default Risk (Kaggle) for the backtest ([[Decision Log]] 2026-12-04)
- **Fallback:** L&T Vehicle Loan Default (Kaggle); synthetic data only
- **Catch:** Licence ⚠ not checked (`OQ-01`); not true collections data
- **Evidence:** [[Research Report#^src-69|69]][[Research Report#^src-70|70]]
- **Used by:** [[R02 Risk Scoring and Ranked Queue|R2]] · [[R14 Learning Loop|R14]]

## 2. What we need from it

- Real repayment history to backtest the risk score, so the deck can say "backtested on real repayment history" ([[Decision Log]] 2026-12-04).
- Fields that map to the signals our score uses: days past due, missed or partial instalments, payment timing ([[R02 Risk Scoring and Ranked Queue|R2]]).
- A licence that allows use in a hackathon project and a public demo.

## 3. Chosen provider and why

**Home Credit Default Risk** ([[Decision Log]] 2026-12-04). It has instalment-payment history tables, which fit collections behaviour better than L&T's first-EMI default label [[Research Report#^src-70|70]][[Research Report#^src-69|69]].

## 4. Limits, quotas and cost

- Cost: ₹0 (Kaggle account needed).
- Table names, columns and row counts: **not verified** on 2026-12-05 (Kaggle pages render with JavaScript and returned only their titles).

## 5. Account, keys and setup steps

_Steps only. Never put a key or password in the vault._

1. A teammate logs in to Kaggle, opens the competition's **Rules** tab and copies the data-use clause into this note (`OQ-01`).
2. If allowed: accept the rules, download with the Kaggle CLI, keep the files out of the repository (size and licence).

## 6. Requests and responses we rely on

To fill after step 1: the instalment table's columns (due date, payment date, amount due, amount paid) and how we derive DPD from them.

## 7. Failure modes and fallback

| Failure | Handling |
|---|---|
| Licence forbids use outside the competition | Drop the "backtested on real data" claim from the deck and use synthetic outcomes only ([[Integration - Seed Data]]); tell the owner, since the claim is on the slides |
| Columns do not support a DPD-style backtest | Use L&T if its licence allows; else synthetic |

## 8. Licence and permission

_The event's terms require permission for third-party APIs and datasets ([[Rules]], T&C 06)._

- Home Credit: **unknown** (`OQ-01`). L&T dataset: **unknown** (`OQ-01`).
- Organiser permission for third-party datasets: not yet asked ([[Compliance Rules Register#CR-23 Hackathon originality, IP and third-party attribution|CR-23]]).

## 9. Open questions

- [x] `OQ-01` Home Credit data-use wording: needs a logged-in Kaggle account. Moved to `OQ-01` in [[Open Questions]]; until it clears, no backtest is claimed ([[R24 AI-Driven Approach|R24]]-BR3).
- [x] `OQ-01` L&T dataset licence: same, `OQ-01`.
- [x] Instalment table: `installments_payments.csv`, 13,605,401 rows and 8 columns, one row per instalment payment of a previous loan [[Sources#^src-223|223]]. The column definitions are in `HomeCredit_columns_description.csv`; copying them is a **team task** with the download, once `OQ-01` clears.
- [x] Organiser permission for a Kaggle dataset (T&C 06): an organiser question, moved under `Q4` in [[Open Questions]] and [[Compliance Rules Register#CR-23 Hackathon originality, IP and third-party attribution|CR-23]].

## Sources

- [[Research Report#5. Data and APIs|Research Report §5]]
- [[03 Data and APIs]]
- [[Research Report#^src-69|69]] · [[Research Report#^src-70|70]]
