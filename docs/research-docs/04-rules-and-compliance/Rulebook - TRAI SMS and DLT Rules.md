---
type: rulebook
status: researching
owner: AI
updated: 2026-12-01
tags: [compliance, rulebook]
---

# Rulebook - TRAI SMS and DLT Rules

> **Status: researching (drafted by AI on 2026-12-01, pending teammate review).** TRAI's commercial-communication, DLT template/URL whitelisting, SMS header suffix, and `1600`-series BFSI calling mandates. First pass: [[01 Domain and Regulation#2.6 TRAI TCCCPR 2018 + DLT (SMS and voice)|01 Domain and Regulation §2.6]] and [[03 Data and APIs#3. SMS (India)|03 Data and APIs §3]].

## 1. What it is

- **Issuer:** Telecom Regulatory Authority of India (`TRAI`) [[Research Report#^src-11|11]][[Research Report#^src-12|12]].
- **Official titles & instruments:**
  - *Telecom Commercial Communications Customer Preference Regulations, 2018 (`TCCCPR 2018`)*, notified 19 Jul 2018, in force 28 Feb 2019 — created the mandatory Distributed Ledger Technology (`DLT`) scrubbing framework [[03 Data and APIs#3. SMS (India)|03 Data and APIs §3]].
  - *TRAI Direction dated 20 August 2024* — mandated DLT whitelisting of URLs, APKs, OTT links, and callback numbers [[01 Domain and Regulation#2.6 TRAI TCCCPR 2018 + DLT (SMS and voice)|01 Domain §2.6]].
  - *TCCCPR (Second Amendment) Regulations, 2025* (`PR No. 11/2025`, 12 Feb 2025) — tightened `140`/`1600` numbering separation, complaint windows, deceptive-communication definitions, and disconnection/blacklisting penalties [[Research Report#^src-11|11]][[Sources#^src-174|174]].
  - *SMS Header Suffix Rollout* (6 May 2025, under the Feb 2025 framework) — mandatory `-P`, `-S`, `-T`, `-G` category suffixes appended by operators [[01 Domain and Regulation#2.6 TRAI TCCCPR 2018 + DLT (SMS and voice)|01 Domain §2.6]][[Sources#^src-174|174]].
  - *TRAI Direction dated 18 November 2025* (`F.No. D-2711/(2)/2024-QoS`, `Directions_18112025_0.PDF`) — replaced generic `{#var#}` tags with typed variable pre-tagging and whitelist scrubbing [[Research Report#^src-12|12]][[Sources#^src-174|174]].
  - *TRAI Direction dated 19 November 2025* (`PR No. 135/2025`) — phased onboarding of RBI-regulated lenders onto **`1600`-series** voice numbers (`1 Jan 2026` Commercial Banks; `1 Feb 2026` Large NBFCs `> ₹5,000 cr`, PBs, SFBs; `1 Mar 2026` remaining NBFCs, Co-ops, RRBs; `~485` entities already onboarded by Nov 2025; later `1601` series launched Aug/Nov 2026 for non-BFSI sectors) [[Research Report#^src-11|11]][[Sources#^src-174|174]].
- **Who it binds:** Every telecom Access Provider and every **Principal Entity** (lender/business) or Registered Telemarketer sending commercial SMS or voice calls in India [[01 Domain and Regulation#2.6 TRAI TCCCPR 2018 + DLT (SMS and voice)|01 Domain §2.6]].
- **Official text links:** [TCCCPR 2018](https://www.trai.gov.in/sites/default/files/2024-09/RegulationUcc19072018.pdf) · [20 Aug 2024 Direction](https://trai.gov.in/sites/default/files/Direction_20082024.pdf) · [12 Feb 2025 PR 11/2025](https://cms.trai.gov.in/sites/default/files/2025-02/PR_No.11of2025.pdf) · [18 Nov 2025 Direction](https://trai.gov.in/sites/default/files/2025-11/Directions_18112025_0.PDF) · [19 Nov 2025 PR 135/2025](https://trai.gov.in/sites/default/files/2025-11/PR_No.135of2025.pdf) [[01 Domain and Regulation#2.6 TRAI TCCCPR 2018 + DLT (SMS and voice)|01 Domain §2.6]].

## 2. Clauses that affect us

Authoritative rule statements and exact configurable values live in [[Compliance Rules Register]]; below are the specific rules shaping RecoverIQ's SMS and telephony design:

- **DLT Principal Entity, Header Suffixes (`-P/-S/-T/-G`) & Content Templates (`TCCCPR 2018`; Feb/May 2025):** Senders must register their Principal Entity, 6-character alphanumeric headers, and exact content templates on an operator DLT portal; non-matching SMS are blocked during scrubbing [[03 Data and APIs#3. SMS (India)|03 Data and APIs §3]]. Operators append **`-P`** (Promotional), **`-S`** (Service), **`-T`** (Transactional), or **`-G`** (Government) from 6 May 2025; one template cannot link to multiple headers [[03 Data and APIs#3. SMS (India)|03 Data and APIs §3]][[Sources#^src-174|174]]. EMI reminders and payment-link nudges belong under Service (`-S`) or Transactional (`-T`), not Promotional. See [[Compliance Rules Register#CR-11 SMS template registration|CR-11]].
- **Typed Variable Pre-Tagging & Whitelisted URLs/Callbacks (`Directions 20 Aug 2024 & 18 Nov 2025`):** Generic `{#var#}` placeholders may no longer carry links or phone numbers; variables must be typed (`#url#`, `#urlott#`/APK, `#cbn#`, `#numeric#`, `#alphanumeric#`, `#email#`), templates with `> 3` variables require special justification, and every payment-link domain or callback number must be **pre-whitelisted** on DLT (30–60 day operator enforcement rollout from Nov 2025) [[03 Data and APIs#3. SMS (India)|03 Data and APIs §3]][[Sources#^src-174|174]]. See [[Compliance Rules Register#CR-11 SMS template registration|CR-11]].
- **1600-Series BFSI Calling Mandate (`PR 135/2025`, `PR 11/2025`):** All RBI-regulated banks, NBFCs, co-op banks, and RRBs had to migrate service and transactional voice calls (including recovery tele-calling) onto the **`1600`-series** by **1 Jan / 1 Feb / 1 Mar 2026**; `140`-series is strictly promotional [[01 Domain and Regulation#2.6 TRAI TCCCPR 2018 + DLT (SMS and voice)|01 Domain §2.6]][[Sources#^src-174|174]]. Dialing borrowers from unverified 10-digit SIMs in production violates both TRAI `1600` rules and RBI's anonymous-call ban (`CR-06`). See [[Compliance Rules Register#CR-22 TRAI 1600-series BFSI calling and UCC enforcement|CR-22]].
- **UCC Complaint Window & Disconnection Penalties (`TCCCPR Second Amendment, PR 11/2025`):** Borrowers can file Unsolicited Commercial Communication (`UCC`) complaints within **7 days** (up from 3 days); deceptive communications count as UCC; first violation triggers a **15-day** outgoing telecom suspension, and repeat violation triggers **1-year disconnection and blacklisting across all operators** [[01 Domain and Regulation#2.6 TRAI TCCCPR 2018 + DLT (SMS and voice)|01 Domain §2.6]][[Sources#^src-174|174]]. See [[Compliance Rules Register#CR-22 TRAI 1600-series BFSI calling and UCC enforcement|CR-22]].
- **Promotional vs Transactional/Service Hours (`TCCCPR 2018 Schedule II`):** TRAI restricts Promotional traffic to **`10:00–21:00`**, while Transactional and Service-implicit notifications are technically exempt 24/7 [[Sources#^src-174|174]] — **however, RBI `CR-01` overrides TRAI with the stricter `08:00–19:00` limit** for all recovery nudges and calls.
- **Prototype limitation ([[03 Data and APIs#3. SMS (India)|03 Data and APIs §3]], [[04 Stress Test]] #21):** Student teams cannot register a Principal Entity/DLT header before the hackathon (`~10` business days + business entity KYC; Twilio India also prohibits `"money/loan"` content [[Research Report#^src-53|53]]). Demo uses `capcom6` Android SMS gateway restricted to an **allow-list of team phones** (`AS4`), storing DLT template IDs and whitelisted payment-link domains for production readiness.

## 3. Clauses not yet read

- **Schedule I / Schedule II consent-acquisition templates & digital-consent registry (`DCA`) rules in `TCCCPR 2018` and `Feb 2025` amendments:** Exact technical API flow between a lender's Consent Acquisition platform (`DCA`) and operator DLT scrubbers for `Service-Explicit` consent revocation.
- **Financial disincentives & auto-dialer silent-call caps in `Regulation_12022025.pdf`:** The scanned PDF prevented full clause extraction of per-complaint operator penalty tiers and predictive-dialer silent-call thresholds (`01 Domain §2.6`) [[01 Domain and Regulation#2.6 TRAI TCCCPR 2018 + DLT (SMS and voice)|01 Domain §2.6]].
- **Telemarketer registration (`NBFC RBC para 101`):** Exact DoT OSP / telemarketer registration boundary when RecoverIQ acts as software SaaS used by the lender's own `1600` provider vs a third-party agency call centre.

## 4. Open questions

- [ ] Inspect OCR text of `Regulation_12022025.pdf` (`PR 11/2025`) to verify exact auto-dialer / silent-call thresholds and whether `Service-Explicit` vs `Service-Implicit` classifications affect overdue EMI payment links.
- [ ] Confirm with a pilot lender (`OQ-04` / `P6`) how their existing DLT Principal Entity and `1600`-series telephony provider (`Exotel` / `Ozonetel` / bank PRI) expose DLT `template_id` and `entity_id` metadata to RecoverIQ (`CR-11`, `CR-22`).
- [ ] Verify exact DLT annual registration fees and per-SMS unit pricing (`04 Stress Test` Test 3; `OQ-09` in [[Open Questions]]).

## Sources

- [[Research Report#^src-11|11]] · [[Research Report#^src-12|12]] · [[Research Report#^src-52|52]] · [[Research Report#^src-53|53]]
- [[Sources#^src-174|174]]
- [[01 Domain and Regulation#2.6 TRAI TCCCPR 2018 + DLT (SMS and voice)|01 Domain and Regulation §2.6]] · [[03 Data and APIs#3. SMS (India)|03 Data and APIs §3]]
