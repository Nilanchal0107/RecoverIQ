---
type: integration
status: locked
owner: AI
updated: 2026-12-06
tags: [integration]
---

# Integration - Seed Data

> **Status: locked (2026-12-06, wave 5 grilling sitting, [[Decision Log]]).** Owner decisions are recorded below; questions only a teammate or an outsider can answer were moved out under the lock rule in [[Conventions]] §4. Change it only through that section's change process.

## 1. Snapshot

- **Need:** Seed cases ([[Research Report#7a. Requirements coverage (Prescribed mode)|R1]])
- **Free primary option:** Faker `en_IN` + our own DPD, EMI and outcome generator
- **Fallback:** —
- **Catch:** Must be labelled synthetic ([[Assumptions#AS6 Data|AS6]]); Faker's default postcode does not match the state
- **Evidence:** [[Research Report#^src-71|71]] · [[Sources#^src-203|203]]
- **Used by:** [[R01 Case Intake|R1]] and every function shown in the demo

## 2. What we need from it

- Realistic Indian overdue-loan cases: borrower name, phone, address, pin code, city, state, loan, EMI, DPD bucket, payment history ([[Assumptions#AS6 Data|AS6]]).
- Pin codes that exist and match their state and city, so allocation by pin code and distance works ([[Integration - Maps and Distance]]).
- Agents, managers and a role hierarchy to allocate to ([[Assumptions#AS2 Manager seniority|AS2]]).
- Repeatable: same seed gives the same data.
- Every record visibly marked synthetic.

## 3. Chosen provider and why

**Faker** (MIT) [[Sources#^src-203|203]] for names, phones and street text, plus our own generator for loan fields.

Facts from the `en_IN` address provider source [[Sources#^src-203|203]]:

- `postcode()` is a random 6-digit number (format `######`). City, state and postcode are picked **independently**, so they do not match each other.
- `pincode_in_state(state_abbr, include_union_territories=False)` (alias `postcode_in_state`) gives a pin code inside the state's PIN range, e.g. MH 400000–402999 and 404000–449999, KA 560000–599999. Delhi is a union territory and needs `include_union_territories=True`. Some ranges overlap (BR/JH, UK/UP).
- The `cities` list (~500 names) has no state mapping and has quirks (duplicates, a trailing space).

So a pin code from Faker is in the right range for its state but is not guaranteed to be a real, assigned pin code, and has no coordinates.

**Decided 2026-12-06:** draw (pin code, city, district, state, coordinates) together from a real pin-code directory (the same dataset [[Integration - Maps and Distance]] needs), and use Faker only for people and street text.

## 4. Limits, quotas and cost

| Item | Value | Source |
|---|---|---|
| Cost | ₹0 | [[Sources#^src-203\|203]] |
| Size | 2 regions, 4 branches, 10 agents, 2,000 cases ([[R22 Mobile-First Auditable Scalable\|R22]]-BR1); states Maharashtra, Uttar Pradesh, Tamil Nadu | — |
| Licence | MIT | [[Sources#^src-203\|203]] |

## 5. Account, keys and setup steps

_Steps only. Never put a key or password in the vault._

1. `pip install faker`; create `Faker("en_IN")` and call `seed(<fixed number>)` for repeatability.
2. Generator script lives with the application code; it writes through the same intake path as real files ([[R01 Case Intake|R1]]), so the demo also exercises validation.

## 6. Requests and responses we rely on

Not applicable (local library). Field mapping to our schema waits for the data model (wave 2, doc 6).

## 7. Failure modes and fallback

| Failure | Handling |
|---|---|
| Pin code does not match state or city | Real directory (§3), or `pincode_in_state` at minimum [[Sources#^src-203\|203]] |
| A generated phone number belongs to a real person | Nudges are sent only to the team allow-list ([[Integration - SMS]], [[Integration - WhatsApp]]) |
| Data looks real in screenshots | Synthetic label on every screen and export |

## 8. Licence and permission

_The event's terms require permission for third-party APIs and datasets ([[Rules]], T&C 06)._

- Faker: MIT [[Sources#^src-203|203]]. Generated data is ours.
- Labelled synthetic per the project constraint and [[Assumptions#AS6 Data|AS6]].

## 9. Open questions

- [x] Size and states: 2 regions, 4 branches, 10 agents, 2,000 cases ([[R22 Mobile-First Auditable Scalable|R22]]-BR1). States: **Maharashtra** (Marathi, the MFI portfolio, most cases), **Uttar Pradesh** (Hindi), **Tamil Nadu** (the [[Compliance Rules Register#CR-18 State coercive-recovery overlays|CR-18]] overlay; English templates). Each state has enough borrowers for the `n` ≥ 10 rule of [[R19 Sentiment View|R19]]-BR3 (decided 2026-12-06).
- [x] Synthetic label: [[R01 Case Intake|R1]]-BR9.
- [x] Pin-code directory: shared with [[Integration - Maps and Distance]] (data.gov.in, GODL); only pin codes with real coordinates are seeded.
- [x] Payment patterns, five: always on time; sometimes late; chronically late; recent shock (new bounces); stopped after the first EMIs. The seeded chance of paying falls as risk rises, so [[R02 Risk Scoring and Ranked Queue|R2]] and [[R14 Learning Loop|R14]] have a signal to learn (decided 2026-12-06).

## Sources

- [[Research Report#5. Data and APIs|Research Report §5]]
- [[03 Data and APIs]]
- [[Research Report#^src-71|71]] · [[Sources#^src-203|203]]
