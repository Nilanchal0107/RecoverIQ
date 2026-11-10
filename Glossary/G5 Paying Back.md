---
type: glossary
chapter: 5
tags: [glossary, finance, payments]
---

# G5 · Paying Back

← [[G4 Collecting the Money]] · [[Glossary]] · Next: [[G6 Measuring Collections]]

> **Scene.** Ravi finally says yes, he'll pay. Now the money has to travel from his account to Asha Finance's, and *everyone* has to agree that it really arrived exactly once. This chapter is about the payment rails, and about "payment truth".

The happy path in RecoverIQ:

```mermaid
sequenceDiagram
  participant R as Ravi
  participant G as Payment gateway
  participant RIQ as RecoverIQ
  participant L as Lender's bank account
  RIQ->>R: Nudge with payment link
  R->>G: Pays via UPI
  G->>L: Money settles into lender's own account
  G->>RIQ: Signed confirmation (webhook)
  RIQ->>RIQ: Mark PAID once, post to ledger
  RIQ->>R: Instant receipt, stop further nudges
```

---

## Auto-Debit and Mandate
<!--seen: \bauto-?debits?\b|\bmandates?\b-->

> **Scene.** On the day of disbursal, Ravi signed a form allowing Asha Finance to pull ₹9,170 from his bank account on every 5th.

**Root cause:** relying on borrowers to remember to pay every month guarantees misses.

**Concept:** a **mandate** is a standing permission from the borrower to the lender to **auto-debit** (pull) a fixed or capped amount on a schedule. In India the rails are [[#NACH and e-NACH]] and [[#UPI AutoPay]].

**The catch:** a pull only works if the money is in the account on that day. If it isn't, the result is a [[G3 When Payments Stop#Bounce|bounce]].

**Seen in:** [[Research Report#Low-star review themes (field-agent apps)|Research Report › Low-star review themes (field-agent apps)]] · [[01 Domain and Regulation#1.1 The delinquency lifecycle (plain language)|01 Domain and Regulation › 1.1 The delinquency lifecycle (plain language)]] · [[01 Domain and Regulation#1.3 Who does the collecting|01 Domain and Regulation › 1.3 Who does the collecting]] · [[01 Domain and Regulation#1.4 Glossary (plain definitions)|01 Domain and Regulation › 1.4 Glossary (plain definitions)]] · [[01 Domain and Regulation#3. Market size and pain numbers|01 Domain and Regulation › 3. Market size and pain numbers]] · [[01 Domain and Regulation]] · [[02 Landscape and Prior Art]] · [[02 Landscape and Prior Art#5. Differentiator candidates (each tied to a gap found)|02 Landscape and Prior Art › 5. Differentiator candidates (each tied to a gap found)]]

## NACH and e-NACH
<!--seen: \be-?NACH\b|\bNACH\b-->

**Plain meaning:** **NACH** (National Automated Clearing House) is [[G2 Who Lends and Who Sets the Rules#NPCI|NPCI's]] system for bulk, recurring debits and credits. EMIs, SIPs and salaries all run on it. **e-NACH** is the version where the mandate is signed online (net banking, debit card or Aadhaar) instead of on paper.

**Seen in:** [[01 Domain and Regulation#1.1 The delinquency lifecycle (plain language)|01 Domain and Regulation › 1.1 The delinquency lifecycle (plain language)]] · [[01 Domain and Regulation#1.4 Glossary (plain definitions)|01 Domain and Regulation › 1.4 Glossary (plain definitions)]] · [[01 Domain and Regulation#3. Market size and pain numbers|01 Domain and Regulation › 3. Market size and pain numbers]] · [[01 Domain and Regulation]] · [[01 Domain and Regulation#6. Could not verify / open items|01 Domain and Regulation › 6. Could not verify / open items]] · [[02 Landscape and Prior Art#2a. India|02 Landscape and Prior Art › 2a. India]]

## UPI (Unified Payments Interface)
<!--seen: \bUPI\b(?! AutoPay)-->

**Plain meaning:** India's instant bank-to-bank payment system, run by NPCI and used through apps like PhonePe, Google Pay and Paytm. You pay to a [[#VPA (UPI ID)|UPI ID]] or a [[#QR Code Payment|QR code]], and the money moves within seconds, any time of day. For collections, this means Ravi can pay from his phone the moment he's convinced.

**Seen in:** [[Research Report#5. Data and APIs|Research Report › 5. Data and APIs]] · [[Research Report#7b. Golden path (J1, about 5 minutes, first aha within 60 s)|Research Report › 7b. Golden path (J1, about 5 minutes, first aha within 60 s)]] · [[01 Domain and Regulation#1.3 Who does the collecting|01 Domain and Regulation › 1.3 Who does the collecting]] · [[01 Domain and Regulation#2.3 RBI Digital Lending Directions, 2025|01 Domain and Regulation › 2.3 RBI Digital Lending Directions, 2025]] · [[01 Domain and Regulation#2.7 Cash collection by agents|01 Domain and Regulation › 2.7 Cash collection by agents]] · [[03 Data and APIs#1. Payment gateways (test or sandbox mode)|03 Data and APIs › 1. Payment gateways (test or sandbox mode)]] · [[03 Data and APIs#Razorpay details (verified)|03 Data and APIs › Razorpay details (verified)]] · [[04 Stress Test#Stress test|04 Stress Test › Stress test]] · *(+3 more sections)*

## UPI AutoPay
<!--seen: \bUPI AutoPay\b|\bAutoPay\b-->

**Plain meaning:** a [[#Auto-Debit and Mandate|mandate]] set up inside a UPI app, so recurring payments are pulled automatically. It's the newer, phone-native alternative to e-NACH.

**Seen in:** [[01 Domain and Regulation#1.1 The delinquency lifecycle (plain language)|01 Domain and Regulation › 1.1 The delinquency lifecycle (plain language)]] · [[01 Domain and Regulation#1.4 Glossary (plain definitions)|01 Domain and Regulation › 1.4 Glossary (plain definitions)]] · [[01 Domain and Regulation#3. Market size and pain numbers|01 Domain and Regulation › 3. Market size and pain numbers]] · [[01 Domain and Regulation#6. Could not verify / open items|01 Domain and Regulation › 6. Could not verify / open items]]

## VPA (UPI ID)
<!--seen: \bVPAs?\b|\bUPI IDs?\b-->

**Plain meaning:** Virtual Payment Address, the "ravi@okbank"-style UPI ID. Under the Digital Lending rules, the VPA Ravi pays to must belong to the **lender**, never to an agent or an app company (see [[#Pool Account]]). Test gateways give fake VPAs like `success@razorpay` for demos.

**Seen in:** [[Research Report#5. Data and APIs|Research Report › 5. Data and APIs]] · [[01 Domain and Regulation#2.3 RBI Digital Lending Directions, 2025|01 Domain and Regulation › 2.3 RBI Digital Lending Directions, 2025]] · [[03 Data and APIs#1. Payment gateways (test or sandbox mode)|03 Data and APIs › 1. Payment gateways (test or sandbox mode)]] · [[03 Data and APIs#Cashfree test VPAs|03 Data and APIs › Cashfree test VPAs]]

## QR Code Payment
<!--seen: \bQR\b-->

**Plain meaning:** a square code that encodes a UPI payee and amount. Priya shows it on her phone, and Ravi scans and pays. It's safer than cash because the payment is digital, timestamped and goes straight to the lender.

**Seen in:** [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report › 7a. Requirements coverage (Prescribed mode)]] · [[Research Report#7c. Architecture|Research Report › 7c. Architecture]] · [[01 Domain and Regulation#2.7 Cash collection by agents|01 Domain and Regulation › 2.7 Cash collection by agents]] · [[01 Product Brief#Features|01 Product Brief › Features]] · [[02 UX Brief#Journeys|02 UX Brief › Journeys]] · [[02 UX Brief#Screen inventory|02 UX Brief › Screen inventory]] · [[03 Technical Brief#Non-functional requirements|03 Technical Brief › Non-functional requirements]] · [[04 API & Data Brief#Operations|04 API & Data Brief › Operations]]

## Re-Presentation
<!--seen: \bre-presentation\b|\bre-present\w*-->

**Plain meaning:** trying the failed auto-debit *again* on a later date, often around payday. It's a cheap first step after a technical bounce.

**Seen in:** [[01 Domain and Regulation#1.1 The delinquency lifecycle (plain language)|01 Domain and Regulation › 1.1 The delinquency lifecycle (plain language)]] · [[01 Domain and Regulation#1.3 Who does the collecting|01 Domain and Regulation › 1.3 Who does the collecting]]

## Payment Gateway
<!--seen: \bpayment gateways?\b|\bgateways?\b|\bPG\b|\bRazorpay\b|\bCashfree\b-->

> **Scene.** Asha Finance wants Ravi to be able to pay by UPI, card or net banking from one link, without building any of that itself.

**Concept:** a **payment gateway** (PG), for example Razorpay or Cashfree, is a company that accepts online payments on a business's behalf. It handles UPI, cards and net banking, then **settles** the money into the business's bank account. (In payments, "settlement" means *the money landing in the merchant's account*. It has nothing to do with an [[G4 Collecting the Money#OTS (One-Time Settlement)|OTS]].)

**Why it matters here:** the gateway is the **only trustworthy witness** that money really moved. That's why RecoverIQ marks a case paid only on the gateway's word (see [[#Payment Confirmation]]).

**Seen in:** [[Brief]] · [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope (confirmed by owner, 2026-11-09)]] · [[Brief#Working assumptions (delegated by owner)|Brief › Working assumptions (delegated by owner)]] · [[Brief#Sponsors & prize tracks|Brief › Sponsors & prize tracks]] · [[Research Report#TL;DR|Research Report › TL;DR]] · [[Research Report#1. Problem decoded|Research Report › 1. Problem decoded]] · [[Research Report#2. Domain in 60 seconds|Research Report › 2. Domain in 60 seconds]] · [[Research Report#The rules that bind RecoverIQ|Research Report › The rules that bind RecoverIQ]] · *(+42 more sections)*

## Payment Link
<!--seen: \bpayment links?\b-->

**Plain meaning:** a URL created by the gateway for one specific payment ("Pay ₹9,170 to Asha Finance for loan #123"). Ravi taps it and pays by any method. Each link carries a unique reference that ties the payment back to the case. Links can expire, be cancelled, or be paid in part.

**Seen in:** [[Brief]] · [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope (confirmed by owner, 2026-11-09)]] · [[Research Report#The rules that bind RecoverIQ|Research Report › The rules that bind RecoverIQ]] · [[Research Report#5. Data and APIs|Research Report › 5. Data and APIs]] · [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report › 7a. Requirements coverage (Prescribed mode)]] · [[Research Report#7b. Golden path (J1, about 5 minutes, first aha within 60 s)|Research Report › 7b. Golden path (J1, about 5 minutes, first aha within 60 s)]] · [[Research Report#Q&A by archetype (draft answers use only facts from this report)|Research Report › Q&A by archetype (draft answers use only facts from this report)]] · [[01 Domain and Regulation#1.1 The delinquency lifecycle (plain language)|01 Domain and Regulation › 1.1 The delinquency lifecycle (plain language)]] · *(+20 more sections)*

## Partial Payment
<!--seen: \bpartial(?:ly)?[ _-]?pa(?:id|yments?)\b-->

**Plain meaning:** the borrower pays only part of what's due. It reduces arrears but may not cure DPD, because the oldest instalment is still unpaid, and it can mean a PTP was only partly kept. The system must record it honestly. It's neither "paid" nor "nothing".

**Seen in:** [[04 API & Data Brief#Edge cases|04 API & Data Brief › Edge cases]]

## Payment Confirmation
<!--seen: \bpayment confirm\w*|\bconfirm\w* (?:by|from) the (?:payment )?gateway\b|\bwebhooks?\b|\bpayment truth\b-->

> **Scene.** Ravi shows Priya a screenshot that says "Paid ✅". Did the money really arrive?

**Without it:**
1. Screenshots can be faked, and UPI payments sometimes stay "pending" for hours.
2. If an agent's tap marks a case "paid", a case can be shown paid when no money has arrived.
3. Ravi keeps getting reminders *after* paying, which feels like harassment.

**Root cause:** the borrower and the agent are not neutral, reliable witnesses of the payment. Only the money system is.

❓ *So how do we solve this?*

**Concept:** the case becomes **PAID only when the payment gateway confirms it**. The gateway sends a signed message (a "webhook") to RecoverIQ, and RecoverIQ checks the signature before trusting it. A backup poller asks the gateway directly in case a message is lost.

**How it fixes it:** "paid" now means *money is in the lender's account*. The receipt and the stop-the-nudges step both trigger from that same confirmation.

**The catch:** gateways send the same message more than once. That's the next problem: [[#Double Posting and Idempotency]].

**Takeaway:** *Paid means **"the gateway says so"**. A screenshot or a tap doesn't count.*

**Go deeper:** [[Idempotency and Webhooks]] (primer)

**Seen in:** [[Brief]] · [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope (confirmed by owner, 2026-11-09)]] · [[Brief#Working assumptions (delegated by owner)|Brief › Working assumptions (delegated by owner)]] · [[Research Report#TL;DR|Research Report › TL;DR]] · [[Research Report#1. Problem decoded|Research Report › 1. Problem decoded]] · [[Research Report#Past hackathon and open-source projects|Research Report › Past hackathon and open-source projects]] · [[Research Report#5. Data and APIs|Research Report › 5. Data and APIs]] · [[Research Report#6b. Differentiator candidates (impact × effort)|Research Report › 6b. Differentiator candidates (impact × effort)]] · *(+37 more sections)*

## UTR (Unique Transaction Reference)
<!--seen: \bUTR\b|\btransaction reference\b|\breference_id\b-->

**Plain meaning:** the unique ID that banks give each transfer. It's the payment's fingerprint. Receipts quote it, and if Ravi disputes a payment, the UTR settles the argument.

**Seen in:** [[01 Domain and Regulation#2.1 RBI recovery-agent directions 2026 (final; effective 1 Jan 2027). THE core rulebook|01 Domain and Regulation › 2.1 RBI recovery-agent directions 2026 (final; effective 1 Jan 2027). THE core rulebook]] · [[03 Technical Brief#Data model draft (fields in doc 04)|03 Technical Brief › Data model draft (fields in doc 04)]] · [[04 API & Data Brief#Entities (key fields)|04 API & Data Brief › Entities (key fields)]] · [[04 API & Data Brief#Operations|04 API & Data Brief › Operations]]

## Double Posting and Idempotency
<!--seen: \bdouble[- ]posting\b|\bduplicate posting\b|\bidempoten\w*|\bdedupe\w*|\bexactly[- ]once\b-->

**Plain meaning:** **double posting** is recording the same payment twice. The ledger then shows ₹18,340 received when only ₹9,170 came in. **Idempotency** means "doing it twice has the same effect as doing it once". RecoverIQ stores each gateway event ID once (it's a unique key), so a replayed message changes nothing.

**Go deeper:** [[Idempotency and Webhooks]] (primer)

**Seen in:** [[Brief]] · [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope (confirmed by owner, 2026-11-09)]] · [[Research Report#1. Problem decoded|Research Report › 1. Problem decoded]] · [[Research Report#2. Domain in 60 seconds|Research Report › 2. Domain in 60 seconds]] · [[Research Report#Competitor table|Research Report › Competitor table]] · [[Research Report#5. Data and APIs|Research Report › 5. Data and APIs]] · [[Research Report#6a. Implementation options for the open decisions|Research Report › 6a. Implementation options for the open decisions]] · [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report › 7a. Requirements coverage (Prescribed mode)]] · *(+16 more sections)*

## Ledger
<!--seen: \bledger\b-->

**Plain meaning:** the book of record for money: every amount due, paid and charged, line by line, in time order. Dashboards and receipts read from the ledger, and only confirmed payments get written to it.

**Seen in:** [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report › 7a. Requirements coverage (Prescribed mode)]] · [[Research Report#7c. Architecture|Research Report › 7c. Architecture]] · [[Research Report#7d. AI 20/80 split|Research Report › 7d. AI 20/80 split]] · [[Research Report#Q&A by archetype (draft answers use only facts from this report)|Research Report › Q&A by archetype (draft answers use only facts from this report)]] · [[03 Data and APIs#Razorpay details (verified)|03 Data and APIs › Razorpay details (verified)]] · [[04 Stress Test#Stress test|04 Stress Test › Stress test]] · [[01 Product Brief#Features|01 Product Brief › Features]]

## Reconciliation
<!--seen: \breconcil\w*-->

> **Scene.** At month end, RecoverIQ shows ₹42 lakh collected, but the bank statement shows ₹41.6 lakh.

**Root cause:** money is recorded in several systems (agent app, gateway, bank, ledger), and they drift apart: delayed events, failed payments, refunds, cash not yet deposited.

**Concept:** **reconciliation** means matching the records line by line (for example by [[#UTR (Unique Transaction Reference)|UTR]]) and explaining every difference.

**Takeaway:** *Reconciliation is **making the systems agree on the same money**.*

**Seen in:** [[Research Report#6b. Differentiator candidates (impact × effort)|Research Report › 6b. Differentiator candidates (impact × effort)]] · [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report › 7a. Requirements coverage (Prescribed mode)]] · [[Research Report#Findings and what we did|Research Report › Findings and what we did]] · [[Research Report#Q&A by archetype (draft answers use only facts from this report)|Research Report › Q&A by archetype (draft answers use only facts from this report)]] · [[02 Landscape and Prior Art]] · [[04 Stress Test#Stress test|04 Stress Test › Stress test]] · [[04 Stress Test#Cheap fixes inside the owner's choices|04 Stress Test › Cheap fixes inside the owner's choices]] · [[01 Product Brief#Features|01 Product Brief › Features]] · *(+1 more sections)*

## Receipt
<!--seen: \breceipts?\b-->

**Plain meaning:** proof given to the borrower that money was received. It shows the amount, date, reference and who collected it. From 2027, RBI requires a receipt for **every** collection. RecoverIQ sends one instantly, generated from the gateway's confirmation.

**Seen in:** [[Brief]] · [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope (confirmed by owner, 2026-11-09)]] · [[Research Report#1. Problem decoded|Research Report › 1. Problem decoded]] · [[Research Report#The rules that bind RecoverIQ|Research Report › The rules that bind RecoverIQ]] · [[Research Report#6b. Differentiator candidates (impact × effort)|Research Report › 6b. Differentiator candidates (impact × effort)]] · [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report › 7a. Requirements coverage (Prescribed mode)]] · [[Research Report#7b. Golden path (J1, about 5 minutes, first aha within 60 s)|Research Report › 7b. Golden path (J1, about 5 minutes, first aha within 60 s)]] · [[Research Report#7c. Architecture|Research Report › 7c. Architecture]] · *(+18 more sections)*

## Cash Collection Rules
<!--seen: \bcash\b(?= (?:collect|cap|entr|receiv|limit))|\b269ST\b|\bcash ≥|\bcash collection\b-->

**Plain meaning:** taking cash is risky. It can be lost, it's easy to dispute, and it's easy to steal. Income-tax law (s.269ST) bars receiving **₹2 lakh or more in cash** from one person in a day or for one transaction. Your notes found no separate RBI cash cap for agents. RecoverIQ therefore pushes UPI/QR first, and every cash entry gets a receipt, a GPS stamp and a photo.

**Seen in:** [[Research Report#Competitor table|Research Report › Competitor table]] · [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report › 7a. Requirements coverage (Prescribed mode)]] · [[01 Domain and Regulation#2.0 Map of instruments (as of 9 Nov 2026)|01 Domain and Regulation › 2.0 Map of instruments (as of 9 Nov 2026)]] · [[01 Domain and Regulation#2.7 Cash collection by agents|01 Domain and Regulation › 2.7 Cash collection by agents]] · [[01 Domain and Regulation#6. Could not verify / open items|01 Domain and Regulation › 6. Could not verify / open items]] · [[02 Landscape and Prior Art]] · [[02 Landscape and Prior Art#3. The manual workaround today|02 Landscape and Prior Art › 3. The manual workaround today]] · [[04 Stress Test#Stress test|04 Stress Test › Stress test]] · *(+1 more sections)*

## Pool Account
<!--seen: \bpool(?:ed)? accounts?\b|\bpass-through\b-->

**Plain meaning:** an account where a middleman collects many people's money before passing it on. RBI's Digital Lending Directions **forbid** this for loan repayments. Money must go **directly into the lender's own account**. So RecoverIQ creates links on the lender's gateway account and never touches the money.

**Seen in:** [[Research Report#1. Problem decoded|Research Report › 1. Problem decoded]] · [[Research Report#Unit economics and ROI|Research Report › Unit economics and ROI]] · [[01 Domain and Regulation#2.3 RBI Digital Lending Directions, 2025|01 Domain and Regulation › 2.3 RBI Digital Lending Directions, 2025]]

## Test Mode and Sandbox
<!--seen: \btest mode\b|\bsandbox\b-->

**Plain meaning:** a gateway's practice environment. It behaves like the real thing, but no real money moves. It lets you demo "Ravi pays → case turns PAID" safely, using test UPI IDs.

**Seen in:** [[Brief]] · [[Brief#Working assumptions (delegated by owner)|Brief › Working assumptions (delegated by owner)]] · [[Brief#Sponsors & prize tracks|Brief › Sponsors & prize tracks]] · [[Brief#Flags|Brief › Flags]] · [[Research Report#1. Problem decoded|Research Report › 1. Problem decoded]] · [[Research Report#5. Data and APIs|Research Report › 5. Data and APIs]] · [[Research Report#7. MVP plan|Research Report › 7. MVP plan]] · [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report › 7a. Requirements coverage (Prescribed mode)]] · *(+13 more sections)*
