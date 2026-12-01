---
type: index
updated: 2026-12-01
tags: [index, customer]
---

# Customers Index

> **Status: researching (all six persona notes drafted by AI on 2026-12-01, pending teammate review and practitioner interviews).** Who we build for and what they want. `P1–P4` use RecoverIQ inside a lender, `P5` is the borrower on the receiving end, and `P6` is the lender as the organisation that evaluates, buys, and complies with outsourcing/recovery mandates.

- [[P1 Field Recovery Agent]]
- [[P2 Level-2 Manager]]
- [[P3 Level-1 Manager]]
- [[P4 Executive]]
- [[P5 Borrower]]
- [[P6 Lender as Buyer]]

## Persona summary

| ID | Who | Surface & device | Primary pain (evidenced) | Primary RecoverIQ value ([[Decision Log]] / [[01 Product Brief]]) | Draft journeys ([[02 UX Brief#Journeys\|UX Brief]]) |
|---|---|---|---|---|---|
| [[P1 Field Recovery Agent\|P1]] | Field recovery agent (in-house or 30–100-agent DRA agency [[Research Report#^src-19\|19]][[Research Report#^src-28\|28]]) | Android mobile app (`S13`–`S22`), budget handset [[02 UX Brief#Personas recap (UX traits)\|02 UX Brief]] | OTP logout loops, daily sync errors, phone heating/battery drain, stale balances & cash attribution fights [[Field App Review Themes]][[Sources#^src-127\|127]] | Field-proof offline SQLite outbox (`D5`), device-bound unlock, unified SMA+NPA queue (`D8`), bridged masked calling (`S2`), multilingual voice notes (`R20`) | `J1` (steps 6–7), `J2` |
| [[P2 Level-2 Manager\|P2]] | Branch / team collections manager supervising agents ([[Assumptions#AS2 Manager seniority\|AS2]]) | Web app (`S1`–`S6`, `S10`, `S12`) + phone [[02 UX Brief#Personas recap (UX traits)\|02 UX Brief]] | Excel/VLOOKUP chaos, blind field ops, unflagged broken PTPs, EOD cash lag, >50% caller churn [[Research Report#1. Problem decoded\|Research Report §1]][[Sources#^src-139\|139]][[Sources#^src-140\|140]] | Deduplicated CSV intake (`R1`), ranked queue (`R2`), pin-code+DPD+IIBF allocation (`R4`), live GPS/escalation inbox (`R6`, `R11`), deposit confirmation (`D2`) | `J1` (steps 2–4, 8–9), `J4` |
| [[P3 Level-1 Manager\|P3]] | Regional manager, policy/governance owner & escalation target ([[Assumptions#AS2 Manager seniority\|AS2]]) | Web app (`S1`, `S2`, `S6`–`S11`) [[02 UX Brief#Personas recap (UX traits)\|02 UX Brief]] | Principal liability for agency conduct (`Bajaj` ₹2.5 cr, `RBL` ₹2.27 cr, `Mahindra` ban [[Research Report#^src-16\|16]][[Research Report#^src-81\|81]]), static emailed reports, black-box AI [[Competitor Matrix]] | Pre-action Compliance Guard (`D1`), configurable default & window rules (`R15`, `R18`), L1-approved learning loop (`R14`), hash-chained audit logs & evidence packs | `J1` (steps 4, 10), `J5` |
| [[P4 Executive\|P4]] | Head of Collections / CRO / CXO across regions & products | Web dashboard / tablet (`S1`, `S2`, `S9`–`S11`) [[02 UX Brief#Personas recap (UX traits)\|02 UX Brief]] | Lagging monthly MIS decks, unsecured efficiency drop (`88%` [[Research Report#^src-18\|18]]), late-bucket agency costs (`40–60%` [[Sources#^src-139\|139]]), state stress blind spots (`CRIF` [[Research Report#^src-6\|6]]) | Real-time multi-portfolio KPIs (`R12`), city/state sentiment map (`R19`), read-only audit assurance without raw PII access (`R16`), 1-branch pilot-to-scale path (`R22`, `R23`) | `J1` (steps 1, 10) |
| [[P5 Borrower\|P5]] | Overdue retail / two-wheeler / personal / card / MFI borrower (or guarantor) | Inbound SMS / email / opted-in WhatsApp + `1600`-series call + Razorpay checkout (`S23`) [[02 UX Brief#Personas recap (UX traits)\|02 UX Brief]] | Odd-hour & post-payment harassment (`CF Collections` [[Sources#^src-128\|128]]), `61%` extortion/data misuse in instant loan apps (`LocalCircles` [[Sources#^src-162\|162]]), anonymous callers, English jargon | `08:00–19:00` guard (`CR-01`), `24 h` pre-visit notice (`CR-03`), per-borrower caps (`CR-06`), vernacular nudges (`FPC ¶10`), instant receipt + nudge auto-stop (`D2`) | `J1` (steps 4–5), `J3` |
| [[P6 Lender as Buyer\|P6]] | Base/middle-layer NBFC (`~9,000` NBFCs [[Research Report#^src-74\|74]]) or UCB (`1,457` UCBs incl. `458` in MH [[Sources#^src-169\|169]]) buying committee | Procurement / Compliance / IT / CFO evaluation [[Research Report#9. Business and impact case\|Research Report §9]] | Enterprise SaaS priced/scoped above mid-tier lenders [[Competitor Matrix]]; existential **1 Jan 2027** RBI conduct & **10 Apr 2026** Outsourcing deadlines [[Research Report#^src-1\|1]][[Sources#^src-168\|168]] | 1-week CSV branch pilot (`R1`, `R23`), India data residency (`CR-09`), direct RE settlement (`CR-08`), RBI audit/exit pack, `₹500–₹1,000`/agent/mo assumption (`OQ-03`) | Pilot onboarding (`R22`, `R23`) |

## Role hierarchy and data-access alignment

- **Four internal roles ([[R17 Role Permissions|R17]]):** Seniority follows [[Assumptions#AS2 Manager seniority|AS2]] (`Agent < L2 Manager < L1 Manager < Executive`), configurable per lender while `Q5` in [[Open Questions]] awaits organiser confirmation.
- **Least privilege ([[R16 Security and Privacy|R16]] · [[04 API & Data Brief#Auth and roles|04 API & Data Brief]]):**
  - `P1` sees only assigned cases, never receives raw borrower phone numbers (calls go through the masked `TelephonyProvider` bridge, pending `S2`), and acts offline via outbox sync (`R7`).
  - `P2` manages branch/team intake, queue overrides, allocation/reassignment, broken PTPs/disputes, branch cash deposit confirmation (`O32`), and logged unmasking (`O9`).
  - `P3` manages regional oversight, owns compliance/default rule configuration (`S7`, `S8`), channel toggles, and L1-only learning-loop model approvals (`O20`), plus logged unmasking (`O9`).
  - `P4` views enterprise-wide KPIs, sentiment maps, leaderboards, audit verification, and evidence packs read-only, with individual borrower PII unmasking blocked (`O9` = `✗`).
  - `P5` has no web/mobile login in the chosen build (`D6 Borrower self-cure page` was scored but not selected in [[Decision Log]]); interaction occurs via compliant nudges, `1600`-series bridged calls, visits, and Razorpay payment links/receipts.

## Cross-persona evidence gaps to close before locking

1. **Primary field validation ([[04 Stress Test]] item #20):** Interview `3–5` local field recovery agents (`P1`), `2–3` NBFC branch collections managers (`P2`), and `1–2` regional compliance/collections heads (`P3`) in Maharashtra to verify daily visit counts (`A9`), budget Android specs, disposition codes, branch span of control, and WhatsApp-group usage.
2. **Buyer & pricing validation ([[Open Questions]] `OQ-03`, `OQ-04`):** Hold at least one pilot discovery call with a small NBFC or Maharashtra UCB (`P6`) to validate the `₹500–₹1,000`/agent/month pricing assumption and RBI Outsourcing (`363`/`293`) due-diligence checklist.
3. **Open project decisions ([[Open Questions]]):** Confirm `Q5` (L1/L2 seniority), `S1` (finals strategy affecting `D6` for `P5`), `S2` (telephony bridge mock scope for `P1`/`P3`/`P5`), `S4` (synthetic claim framing for `P4`), and `OQ-05` (statutory cash-limit citation under Income-tax Act 2025).
4. **Source link hygiene ([[Sources]]):** Verify direct canonical `rbi.org.in`, `pib.gov.in`, `iibf.org.in`, and `iamai.in` URLs for `^src-167`–`^src-170` before moving notes from `researching` to `reviewed` / `locked`.

Draft features (`F1`–`F23`) are in [[01 Product Brief#Features|01 Product Brief › Features]] and draft journeys (`J1`–`J5`) are in [[02 UX Brief#Journeys|UX Brief › Journeys]].
