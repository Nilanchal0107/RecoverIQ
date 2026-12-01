---
type: rulebook
status: researching
owner: AI
updated: 2026-12-01
tags: [compliance, rulebook]
---

# Rulebook - WhatsApp Business Messaging Policy

> **Status: researching (drafted by AI on 2026-12-01, pending teammate review).** Meta's platform rules prohibiting `"debt collection"` while defining opt-in and Utility template rules — creating a direct policy conflict with locked requirement `R8` resolved via **"Build + disclose"** in [[Decision Log]]. First pass: [[01 Domain and Regulation#2.8 WhatsApp Business Messaging Policy (updated 23 Sep 2026)|01 Domain and Regulation §2.8]] and [[03 Data and APIs#2. WhatsApp|03 Data and APIs §2]].

## 1. What it is

- **Issuer:** Meta Platforms, Inc. (WhatsApp LLC) [[Research Report#^src-7|7]].
- **Official titles & references:**
  - *WhatsApp Business Messaging Policy* (latest snapshot noted 23 Sep 2026; cross-referencing *Meta Commerce Policy* restricted goods/services) [[Research Report#^src-7|7]][[01 Domain and Regulation#2.8 WhatsApp Business Messaging Policy (updated 23 Sep 2026)|01 Domain §2.8]][[Sources#^src-177|177]].
  - *WhatsApp Business Platform Template Categorization & Pricing Guidelines* (per-message template billing effective 1 Jul 2025; service and utility-in-window billing updates effective 1 Oct 2026) [[Research Report#^src-51|51]][[03 Data and APIs#2. WhatsApp|03 Data and APIs §2]].
- **Who it binds:** Every business, Business Solution Provider (`BSP`), and developer operating a WhatsApp Business Account (`WABA`) or using the WhatsApp Business Cloud API [[Research Report#^src-7|7]].
- **Owner decision in force:** At the 2026-11-09 checkpoint in [[Decision Log]], the owner selected **"Build + disclose"** (`R8` remains unchanged; WhatsApp runs on Meta's Cloud API test number as an opt-in `UTILITY` payment reminder behind a per-channel kill switch, with SMS/email fallback and explicit policy disclosure in the pitch).
- **Official text links:** [WhatsApp Business Messaging Policy](https://business.whatsapp.com/policy) [[Research Report#^src-7|7]] · [Cloud API Get Started](https://developers.facebook.com/docs/whatsapp/cloud-api/get-started/) [[Research Report#^src-50|50]] · [WhatsApp Pricing](https://developers.facebook.com/docs/whatsapp/pricing/) [[Research Report#^src-51|51]].

## 2. Clauses that affect us

Authoritative rule statements and exact configurable values live in [[Compliance Rules Register]]; below are the governing platform rules and compliance boundaries:

- **Prohibition on debt collection (`Restricted Goods & Services / Policy §4`):** Lists *"Payday loans, paycheck advances, peer-to-peer lending, **debt collection**, and bail bonds"* as prohibited, stating *"These prohibitions apply **irrespective of** the global or local licenses, registrations, or other approvals your business may hold"* [[Research Report#^src-7|7]][[01 Domain and Regulation#2.8 WhatsApp Business Messaging Policy (updated 23 Sep 2026)|01 Domain §2.8]][[Sources#^src-177|177]].
  - **First-party Utility vs agency dunning nuance (unconfirmed by Meta; `OQ-11`):** Third-party collection agencies sending dunning campaigns under an agency WABA face immediate template rejection or account bans. By contrast, original lenders (banks/NBFCs) routinely use **Utility** templates on their own WABA for factual active-account payment/EMI alerts — though Meta does not explicitly document *"overdue notices"* under Utility examples, and any promotional/coercive wording triggers reclassification or bans [[03 Data and APIs#2. WhatsApp|03 Data and APIs §2]][[Sources#^src-177|177]]. See [[Compliance Rules Register#CR-12 WhatsApp debt-collection ban|CR-12]].
- **Explicit WhatsApp opt-in & immediate opt-out (`Messaging Policy`):** Businesses may message a person only after receiving **explicit opt-in permission specifically agreeing to receive WhatsApp messages** from that business (collecting a phone number on a loan application alone does not suffice), and must provide and immediately honour clear opt-out mechanisms [[01 Domain and Regulation#2.8 WhatsApp Business Messaging Policy (updated 23 Sep 2026)|01 Domain §2.8]][[Sources#^src-177|177]]. See [[Compliance Rules Register#CR-12 WhatsApp debt-collection ban|CR-12]].
- **No sensitive financial/ID data in chat (`Policy §3`):** Prohibits requesting or transmitting full payment-card numbers, full bank/financial account numbers, or government ID numbers directly inside WhatsApp threads [[03 Data and APIs#2. WhatsApp|03 Data and APIs §2]][[Sources#^src-177|177]]. Templates must show masked identifiers only (`CR-10`) and offload payments to hosted Razorpay links (`CR-08`).
- **Pre-approved Utility templates & pricing (`Cloud API`):** Business-initiated messages outside a 24 h user-initiated service window require pre-approved **Utility** templates (`non-promotional`, strictly factual: due amount, masked ref, due date, payment link, GRO footer). Since 1 Jul 2025 templates are billed per delivered message, and from **1 Oct 2026** free service messages are capped at `1,000`/month per business number with in-window utility templates billed [[03 Data and APIs#2. WhatsApp|03 Data and APIs §2]].
- **Unofficial client ban:** Unofficial libraries (`Baileys`, `whatsapp-web.js`) violate WhatsApp Terms of Service and carry ban risk [[03 Data and APIs#2. WhatsApp|03 Data and APIs §2]] — excluded from RecoverIQ's architecture.

## 3. Clauses not yet read

- **Exact India INR/USD Utility template rate card (`developers.facebook.com/docs/whatsapp/pricing/`):** Linked external rate-card sheet was not fetched (`03 Data and APIs §2`) [[03 Data and APIs#2. WhatsApp|03 Data and APIs §2]], leaving WhatsApp unit cost unresolved for `OQ-09`.
- **Meta Business Verification & WABA BSP onboarding enforcement practices (`OQ-11`):** How Indian BSPs (`Exotel`, `Gupshup`, `Karix`) and Meta automated template reviewers treat NBFC overdue EMI reminders vs pre-due reminders in live production (`Channel Vendors`).
- **WhatsApp Business Terms of Service & regional India grievance officer rules (`IT Rules 2021`):** Not audited beyond the Business Messaging Policy summary.

## 4. Open questions

- [ ] **Resolve `OQ-11` in [[Open Questions]]:** Confirm where Meta / Indian BSPs draw the enforcement line between allowed first-party Utility EMI reminders and prohibited `"debt collection"` for NBFC WABAs (and submit the demo Utility template on the Cloud API test number in week 1 per [[04 Stress Test]] #16).
- [ ] **Check `OQ-09` in [[Open Questions]]:** Fetch Meta's official India Utility template rate (post-1 Oct 2026 pricing) for the `R12` cost-per-recovery default table.
- [ ] Verify the exact 23 Sep 2026 WhatsApp Business Messaging Policy revision changelog to confirm no new BFSI restrictions were added.

## Sources

- [[Research Report#^src-7|7]] · [[Research Report#^src-50|50]] · [[Research Report#^src-51|51]]
- [[Sources#^src-177|177]]
- [[Decision Log]] · [[01 Domain and Regulation#2.8 WhatsApp Business Messaging Policy (updated 23 Sep 2026)|01 Domain and Regulation §2.8]] · [[03 Data and APIs#2. WhatsApp|03 Data and APIs §2]]
