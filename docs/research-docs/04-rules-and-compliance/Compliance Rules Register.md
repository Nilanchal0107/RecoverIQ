---
type: register
status: researching
owner: AI
updated: 2026-12-05
tags: [register, compliance]
---

# Compliance Rules Register

> **Updated 2026-12-01 (AI synthesis across all seven rulebooks, pending teammate review).** Every outside rule the product must obey, one heading each. Requirement notes link to a rule by its ID instead of restating it, so a rule's wording and configurable values live only here (`one fact, one place` in [[Conventions]] §1).

`CR-01`–`CR-12` were initially copied on 2026-11-13 from [[Research Report#The rules that bind RecoverIQ|Research Report › The rules that bind RecoverIQ]] and cross-checked on 2026-12-01 against verified official texts and statutory summaries; `CR-13`–`CR-24` extract the remaining binding rules from the seven rulebook notes. Status `researched (pending teammate review)` means AI has verified the rule against primary/secondary sources in [[Sources]], and a teammate must inspect before locking.

---

## CR-01 Contact window

- **Clause:** Para `100Y(4)` (`RBI/2026-27/230` NBFC) [[Research Report#^src-1|1]] · Para `454Y(4)` (`RBI/2026-27/223` Bank) [[Research Report#^src-2|2]] · NBFC RBC Directions 2025 `para 91(2)` (MFI `09:00–18:00`) [[Research Report#^src-17|17]] · Pre-2027 baseline `RBI/2022-23/108` [[01 Domain and Regulation#2.1 RBI recovery-agent directions 2026 (final; effective 1 Jan 2027). THE core rulebook|01 Domain §2.1]]
- **Requires:** `"contact / visit the borrower / guarantor only between 08:00 hours and 19:00 hours"`, unless the borrower expressly asks for another time [[Research Report#^src-1|1]]; microfinance loans historically restrict calls to `09:00–18:00` (`para 91(2)` — retention alongside `100Y(4)` unconfirmed in `OQ-07`)
- **Our response (draft):** Every outbound nudge, bridged call, and field visit passes through the Compliance Guard (`D1`, server + replicated device rule table using GPS fix time and re-checked on `/sync/push` per [[04 Stress Test]] #3); borrower-requested time exceptions require logged consent evidence
- **Rulebook:** [[Rulebook - RBI Recovery Agent Directions 2026]]
- **Applies to:** [[R06 Visit and Location Tracking|R6]] · [[R07 Offline Capability|R7]] · [[R08 Digital Nudges|R8]] · [[R15 Audit and Compliance|R15]]
- **Exact values to configure:** `default_contact_window = 08:00–19:00` (borrower local time); `microfinance_contact_window = 09:00–18:00` (configurable per portfolio pending `OQ-07`); `exception_override_requires_consent_log = true`; effective `2027-01-01` (pre-2027 calling baseline `08:00–19:00` already in force)
- **Status:** researched (pending teammate review)

## CR-02 Call recording and retention

- **Clause:** Para `100P` (`RBI/2026-27/230` NBFC) [[Research Report#^src-1|1]] · Para `454P` (`RBI/2026-27/223` Bank) [[Research Report#^src-2|2]][[Sources#^src-171|171]]
- **Requires:** Recovery calls made by employees or agents must be recorded (`content / text of the calls`), the borrower notified that the call is being recorded, time and number of calls documented, and records `"preserved for a period of six months from the date the call was made"` (or until disposal if *sub judice*) [[Research Report#^src-1|1]][[Sources#^src-171|171]]
- **Our response (draft):** Calls run through an in-app `TelephonyProvider` bridge (`F21`, mock in demo, lender's `1600`-series click-to-call provider in production per `S2` in [[Open Questions]]), with a recording-consent announcement, per-case call counter, 6-month retention timer, and `legal_hold` flag for disputed/*sub judice* cases (purges leave tombstones per [[04 Stress Test]] #17)
- **Rulebook:** [[Rulebook - RBI Recovery Agent Directions 2026]]
- **Applies to:** [[R05 Agent Mobile App|R5]] · [[R15 Audit and Compliance|R15]] · [[R16 Security and Privacy|R16]]
- **Exact values to configure:** `call_recording_enabled = true`; `consent_notice_required = true`; `call_recording_retention_months = 6` (min 6 months from call date; note DPDP processing metadata/logs stay `>= 12` months under [[#CR-10 Masking, logs and breach reporting|CR-10]]); `legal_hold_suspends_purge = true`; effective `2027-01-01`
- **Status:** researched (pending teammate review)

## CR-03 Pre-visit notice

- **Clause:** Para `100L` (`RBI/2026-27/230` NBFC) [[Research Report#^src-1|1]] · Para `454L` (`RBI/2026-27/223` Bank) [[Research Report#^src-2|2]][[Sources#^src-172|172]] *(complements [[#CR-20 Digital-lending pre-contact agent disclosure and data minimisation|CR-20]] / Digital Lending `para 8(v)`)*
- **Requires:** Intimate details of the recovery agency to the borrower / guarantor `"at least one day prior to the first visit"` via SMS/email (NBFC: physical letter `>= 3` days prior if neither phone nor email is available) [[Research Report#^src-1|1]][[01 Domain and Regulation#2.1 RBI recovery-agent directions 2026 (final; effective 1 Jan 2027). THE core rulebook|01 Domain §2.1]]
- **Our response (draft):** Auto-send agency name, agent ID, and contact notice on field allocation (`O11`/`O12`); compute and show `"visitable from"` (`notice_sent_at + 24 h`) in the agent worklist (`S14`) and block visit check-in until the window elapses ([[04 Stress Test]] #19)
- **Rulebook:** [[Rulebook - RBI Recovery Agent Directions 2026]]
- **Applies to:** [[R04 Allocation|R4]] · [[R06 Visit and Location Tracking|R6]] · [[R07 Offline Capability|R7]] · [[R15 Audit and Compliance|R15]]
- **Exact values to configure:** `pre_visit_notice_digital_hours = 24` (`>= 1` day before first visit via SMS/email); `pre_visit_notice_postal_days = 3` (if no digital contact); effective `2027-01-01`
- **Status:** researched (pending teammate review)

## CR-04 Certified agents only

- **Clause:** Para `100H–100I` (`RBI/2026-27/230` NBFC) [[Research Report#^src-1|1]] · Para `454H–454I` (`RBI/2026-27/223` Bank) [[Research Report#^src-2|2]][[Sources#^src-171|171]]
- **Requires:** Antecedent verification and engaging `"only those agents who have obtained the certificate from Indian Institute of Banking and Finance (IIBF)"` (100 h / 50 h DRA training + 50% exam pass [[Sources#^src-167|167]]); existing uncertified NBFC agents get `"one year from the effective date"` to qualify [[Research Report#^src-1|1]][[01 Domain and Regulation#2.1 RBI recovery-agent directions 2026 (final; effective 1 Jan 2027). THE core rulebook|01 Domain §2.1]]
- **Our response (draft):** `AgentProfile` (`E5`) stores `iibf_cert_no`, `iibf_valid_until`, and `engaged_before_effective_date`; allocation (`R4`) hard-blocks uncertified agents while allowing legacy NBFC agents within the 1-year grace period with an expiry warning ([[04 Stress Test]] #19)
- **Rulebook:** [[Rulebook - RBI Recovery Agent Directions 2026]]
- **Applies to:** [[R04 Allocation|R4]] · [[R15 Audit and Compliance|R15]]
- **Exact values to configure:** `require_iibf_dra = true`; `legacy_agent_grace_deadline = 2028-01-01` (1 year from `2027-01-01` for pre-existing NBFC agents); effective `2027-01-01`
- **Status:** researched (pending teammate review)

## CR-05 Prompt receipt

- **Clause:** Para `100Y(9)` (`RBI/2026-27/230` NBFC) [[Research Report#^src-1|1]] · Para `454Y(9)` (`RBI/2026-27/223` Bank) [[Research Report#^src-2|2]]
- **Requires:** `"promptly give proper acknowledgement / receipt on collection / recovery of loan dues"` [[Research Report#^src-1|1]]
- **Our response (draft):** Instant digital receipt (SMS/email/opted-in WhatsApp) tied to gateway UTR/payment ID on webhook `PAID` (`R10`); spot cash generates an immediate provisional receipt and pauses nudges while requiring branch/bank deposit confirmation (`O32`) before `PAID` ([[04 Stress Test]] #11)
- **Rulebook:** [[Rulebook - RBI Recovery Agent Directions 2026]]
- **Applies to:** [[R09 Payment Collection and Receipt|R9]] · [[R10 Payment Confirmation|R10]]
- **Exact values to configure:** `issue_digital_receipt_on_confirm = immediate`; `issue_provisional_receipt_on_cash = immediate`; `pause_nudges_on_provisional_cash = true`; effective `2027-01-01`
- **Status:** researched (pending teammate review)

## CR-06 No harsh methods

- **Clause:** Para `100X–100Z` (`RBI/2026-27/230` NBFC) [[Research Report#^src-1|1]] · Para `454Z` (`RBI/2026-27/223` Bank) [[Research Report#^src-2|2]] · NBFC RBC Directions 2025 `para 20` [[Research Report#^src-17|17]]
- **Requires:** No harsh methods: bans minatory/abusive language, posting recordings/details on social media, inappropriate messages, excessive or out-of-hours calls/messages, threatening or anonymous calls, intimidating family/friends/co-workers, violence threats, and misleading representations about the debt [[01 Domain and Regulation#2.1 RBI recovery-agent directions 2026 (final; effective 1 Jan 2027). THE core rulebook|01 Domain §2.1]]
- **Our response (draft):** Pre-approved message templates, per-borrower cross-loan frequency caps ([[04 Stress Test]] #18), identifiable registered/1600/bridge caller IDs, harsh-action/complaint penalties in the fair leaderboard (`D4`), and note/voice sentiment flagging
- **Rulebook:** [[Rulebook - RBI Recovery Agent Directions 2026]]
- **Applies to:** [[R08 Digital Nudges|R8]] · [[R13 Agent Leaderboard|R13]] · [[R15 Audit and Compliance|R15]]
- **Exact values to configure:** `max_contacts_per_borrower_per_day` & `max_contacts_per_borrower_per_week` (no statutory number — law bans `"excessive"`; lender-configurable, **must aggregate per borrower across loans**); `template_only_outbound = true`; `anonymous_caller_id_allowed = false`; effective `2027-01-01` (`para 20` already in force)
- **Status:** researched (pending teammate review)

## CR-07 Grievance mechanism

- **Clause:** Para `100AA` (`RBI/2026-27/230` NBFC) [[Research Report#^src-1|1]] · Para `454AA` (`RBI/2026-27/223` Bank) [[Research Report#^src-2|2]][[Sources#^src-171|171]] · NBFC RBC Directions 2025 `para 92` (at disbursal) [[Research Report#^src-17|17]]
- **Requires:** Dedicated recovery-related grievance mechanism; all recovery communications and notices must explicitly display the Grievance Redressal Officer's (`GRO`) contact details (name, telephone, email, address) [[01 Domain and Regulation#2.1 RBI recovery-agent directions 2026 (final; effective 1 Jan 2027). THE core rulebook|01 Domain §2.1]][[Sources#^src-171|171]]. *(Note: final 6 Aug 2026 text omits the revised draft's blanket recovery freeze on generic pending grievances [[Sources#^src-172|172]].)*
- **Our response (draft):** Mandatory GRO footer on every template (`E28`), dispute routing (`E19` / `AS5`), and automatic pause of outbound nudges while a dispute is `OPEN` (stricter product safeguard beyond the statutory minimum)
- **Rulebook:** [[Rulebook - RBI Recovery Agent Directions 2026]]
- **Applies to:** [[R08 Digital Nudges|R8]] · [[R11 Promise-to-Pay and Escalation|R11]] · [[R15 Audit and Compliance|R15]]
- **Exact values to configure:** `require_gro_footer = true` (`gro_name`, `gro_phone`, `gro_email`, `gro_address` configured per `Lender` `E1`); `pause_nudges_on_open_dispute = true` (`AS5` policy choice); effective `2027-01-01`
- **Status:** researched (pending teammate review)

## CR-08 Repayment direct to the lender

- **Clause:** RBI Digital Lending Directions 2025, `para 9(ii)` and `para 9(iii)` (`RBI/2025-26/36`) [[Research Report#^src-8|8]][[01 Domain and Regulation#2.3 RBI Digital Lending Directions, 2025|01 Domain §2.3]]
- **Requires:** All loan servicing and repayments `"executed by the borrower directly in the RE's bank account"`, and fund flows `"shall not be controlled either directly or indirectly by a third-party, including the LSP"` [[01 Domain and Regulation#2.3 RBI Digital Lending Directions, 2025|01 Domain §2.3]]
- **Our response (draft):** Payment links and QR codes (`F9`) are generated on the lender's own Razorpay/gateway account or lender-owned VPA; RecoverIQ never operates a pool or pass-through account, and `PAID` is set solely by verified webhook/bank confirmation (`D2`)
- **Rulebook:** [[Rulebook - RBI Digital Lending Directions 2025]]
- **Applies to:** [[R09 Payment Collection and Receipt|R9]] · [[R10 Payment Confirmation|R10]]
- **Exact values to configure:** `settlement_account_owner = RE` (`0` LSP/RecoverIQ pool accounts); `paid_requires_gateway_or_bank_confirm = true`; `unique_reference_id_max_chars = 40`; in force since `2025-05-08`
- **Status:** researched (pending teammate review)

## CR-09 Data stored in India

- **Clause:** RBI Digital Lending Directions 2025, `para 13(iv)` (`RBI/2025-26/36`) [[Research Report#^src-8|8]][[01 Domain and Regulation#2.3 RBI Digital Lending Directions, 2025|01 Domain §2.3]]
- **Requires:** `"all data is stored only in servers located within India"`; if any processing occurs outside India, data must be deleted from overseas servers and brought back to India `"within 24 hours of processing"` [[01 Domain and Regulation#2.3 RBI Digital Lending Directions, 2025|01 Domain §2.3]]
- **Our response (draft):** Core API, PostgreSQL, and backups hosted in an Indian cloud region (Azure for Students VM, India region; confirm the region is allowed on the student subscription); production AI/STT runs on India-hosted GPUs or Bhashini; demo topology keeps PII pseudonymised before any dev tunnel/cloud fallback and documents `demo ≠ production` ([[04 Stress Test]] #12)
- **Rulebook:** [[Rulebook - RBI Digital Lending Directions 2025]]
- **Applies to:** [[R16 Security and Privacy|R16]] · [[R22 Mobile-First Auditable Scalable|R22]]
- **Exact values to configure:** `storage_region = India_only` (`ap-mumbai-1` / `ap-hyderabad-1`); `overseas_processing_repatriation_max_hours = 24`; `send_unmasked_pii_offshore = false`; in force since `2025-05-08`
- **Status:** researched (pending teammate review)

## CR-10 Masking, logs and breach reporting

- **Clause:** DPDP Act 2023 `ss.8(5)–(6)` [[Research Report#^src-10|10]] · DPDP Rules 2025 (`G.S.R. 846(E)`), `Rules 6–7` and `Rule 8(3)` [[Research Report#^src-9|9]][[Sources#^src-173|173]]
- **Requires:** Reasonable security safeguards (`encryption, obfuscation, masking or the use of virtual tokens`, access control, backups, processor contracts); retain security/processing logs and personal data **for at least 1 year** (`Rule 6(1)(e)` and `Rule 8(3)` apply to **all** Data Fiduciaries [[Sources#^src-173|173]]); notify affected Data Principals *without delay* and submit a detailed breach report to the Data Protection Board **within 72 hours** (`Rule 7`) [[01 Domain and Regulation#2.5 DPDP Act 2023 + DPDP Rules 2025|01 Domain §2.5]]
- **Our response (draft):** AES-GCM column encryption + HMAC blind indexes, masked PII views (`98XXXXXX21`), RBAC (`R17`), logged unmasking (`O9`), `TelephonyProvider` proxy calling, hash-chained audit logs kept `>= 1` year, and a breach-incident runbook
- **Rulebook:** [[Rulebook - DPDP Rules 2025]]
- **Applies to:** [[R07 Offline Capability|R7]] · [[R15 Audit and Compliance|R15]] · [[R16 Security and Privacy|R16]] · [[R17 Role Permissions|R17]]
- **Exact values to configure:** `pii_encryption = AES-GCM` + `HMAC_blind_index`; `mask_phone_for_agent = true`; `processing_log_min_retention_days = 365` (1 year); `breach_board_report_hours = 72`; `breach_principal_notice = without_delay`; enforceable `2027-05-13` (statutory penalties up to `₹250 crore` / `₹200 crore`)
- **Status:** researched (pending teammate review)

## CR-11 SMS template registration

- **Clause:** TRAI `TCCCPR 2018` · TRAI Direction `2024-08-20` · Second Amendment (`PR 11/2025`, `2025-02-12`) & `-P/-S/-T/-G` suffixes (`2025-05-06`) · Direction `2025-11-18` (`F.No. D-2711/(2)/2024-QoS`) [[Research Report#^src-12|12]][[Sources#^src-174|174]]
- **Requires:** Registered Principal Entity, 6-char headers with operator-appended category suffixes (`-S` service / `-T` transactional for EMI reminders, `-P` promotional, `-G` govt; 1 template per header), typed variable placeholders (`#url#`, `#urlott#`, `#cbn#`, `#numeric#`, `#alphanumeric#`, `#email#`), and **pre-whitelisted URLs, APKs, and callback numbers** scrubbed before delivery [[03 Data and APIs#3. SMS (India)|03 Data and APIs §3]][[Sources#^src-174|174]]
- **Our response (draft):** `MessageTemplate` (`E28`) stores `dlt_entity_id`, `dlt_header`, `dlt_template_id`, and whitelisted payment-link domains for production; prototype runs via `capcom6` Android SMS gateway restricted strictly to an allow-list of team phones (`AS4`), explicitly disclosed as non-DLT demo-only ([[04 Stress Test]] #21)
- **Rulebook:** [[Rulebook - TRAI SMS and DLT Rules]]
- **Applies to:** [[R08 Digital Nudges|R8]] · [[R23 Prototype and Pilot-to-Scale|R23]]
- **Exact values to configure:** `dlt_header_category = -S | -T` (never `-P` for recovery); `dlt_variable_tags = {#url#, #cbn#, #numeric#, #alphanumeric#}`; `dlt_max_vars_default = 3`; `demo_sms_allowlist_only = true`; in force
- **Status:** researched (pending teammate review)

## CR-12 WhatsApp debt-collection ban

- **Clause:** WhatsApp Business Messaging Policy (`Restricted Goods & Services / §4`, `Opt-in`, `§3`) [[Research Report#^src-7|7]][[Sources#^src-177|177]]
- **Requires:** `"Debt collection"` (alongside payday loans, paycheck advances, P2P lending, bail bonds) is a prohibited business category `"irrespective of"` local licences; requires explicit channel-specific opt-in and immediate opt-out compliance, prohibits collecting full card/bank/govt-ID numbers in chat, and limits outside-24 h messages to non-promotional pre-approved **Utility** templates [[03 Data and APIs#2. WhatsApp|03 Data and APIs §2]][[Sources#^src-177|177]]
- **Our response (draft):** Per [[Decision Log]] (**"Build + disclose"**), `R8` keeps WhatsApp behind a per-channel kill switch on the lender's own WABA (test number `<= 5` verified team numbers in demo) for opted-in `UTILITY` EMI reminders using masked IDs only, auto-falling back to SMS/email and disclosing the policy limit (`OQ-11`)
- **Rulebook:** [[Rulebook - WhatsApp Business Messaging Policy]]
- **Applies to:** [[R08 Digital Nudges|R8]]
- **Exact values to configure:** `whatsapp_channel_kill_switch = configurable` (default on in demo test mode); `require_whatsapp_opt_in = true`; `allowed_template_category = UTILITY`; `allow_full_account_or_card_in_chat = false`; `demo_test_recipients_max = 5`; `fallback_channel = SMS`; in force
- **Status:** researched (pending teammate review)

## CR-13 Published recovery agency list

- **Clause:** Para `100K` (`RBI/2026-27/230` NBFC) · Para `454K` (`RBI/2026-27/223` Bank) [[01 Domain and Regulation#2.1 RBI recovery-agent directions 2026 (final; effective 1 Jan 2027). THE core rulebook|01 Domain §2.1]][[Sources#^src-172|172]]
- **Requires:** Lenders must publish an up-to-date list of all empanelled/engaged recovery agencies on their official website (name, corporate/individual type, correspondence address, engagement period, purpose) and update it **within 7 calendar days** of any modification (and promptly on termination) [[Sources#^src-172|172]]
- **Our response (draft):** Maintain an agency/empanelment master table with effective dates, termination timestamps, and a 7-day SLA export/public JSON-HTML feed for the lender's website (flagged in `Feature Catalogue` candidate additions)
- **Rulebook:** [[Rulebook - RBI Recovery Agent Directions 2026]]
- **Applies to:** [[R15 Audit and Compliance|R15]] · [[R22 Mobile-First Auditable Scalable|R22]]
- **Exact values to configure:** `agency_list_website_update_max_days = 7` (calendar days); `update_on_termination = prompt`; required export fields `[name, type, correspondence_address, engagement_period, purpose]`; effective `2027-01-01`
- **Status:** researched (pending teammate review)

## CR-14 Microfinance designated-place collection

- **Clause:** Para `100Y(7)` (`RBI/2026-27/230` NBFC, as amended 2026) [[01 Domain and Regulation#1.3 Who does the collecting|01 Domain §1.3]][[Sources#^src-172|172]]
- **Requires:** Microfinance collection/recovery must take place at a mutually agreed `"designated / central designated place"`; field staff/agents may visit a borrower's residence or workplace **only after two successive missed appearances** at that designated place [[01 Domain and Regulation#2.1 RBI recovery-agent directions 2026 (final; effective 1 Jan 2027). THE core rulebook|01 Domain §2.1]][[Sources#^src-172|172]]
- **Our response (draft):** Portfolio-level `MFI` mode (`E2`) tracks designated-meeting attendance/misses and gates home/work visit allocation (`R4`) and check-in (`R6`) until `consecutive_designated_misses >= 2`
- **Rulebook:** [[Rulebook - RBI Recovery Agent Directions 2026]]
- **Applies to:** [[R04 Allocation|R4]] · [[R06 Visit and Location Tracking|R6]] · [[R15 Audit and Compliance|R15]]
- **Exact values to configure:** `mfi_designated_place_only = true` (when `portfolio.product == MFI`); `mfi_home_visit_min_consecutive_misses = 2`; effective `2027-01-01`
- **Status:** researched (pending teammate review)

## CR-15 Vernacular borrower communication

- **Clause:** RBI NBFC RBC Directions 2025 `para 10` (`RBI/DOR/2025-26/362`) [[Research Report#^src-17|17]][[01 Domain and Regulation#2.2 Fair Practices Code (NBFC RBC Directions 2025; banks have an equivalent)|01 Domain §2.2]] · Commercial Banks RBC Directions 2025 (`RBI/DOR/2025-26/170`, Ch. VIII FPC) [[Sources#^src-171|171]]
- **Requires:** `"All communications to the borrower shall be in the vernacular language or a language as understood by the borrower"` [[01 Domain and Regulation#2.2 Fair Practices Code (NBFC RBC Directions 2025; banks have an equivalent)|01 Domain §2.2]]
- **Our response (draft):** Store `preferred_language` on `Borrower` (`E6`); store multilingual `MessageTemplate` (`E28`) and receipt/notice variants (prototype: English, Hindi, Marathi); support multilingual STT note capture (`R20`) and agent UI i18n (`R5`, [[04 Stress Test]] #20)
- **Rulebook:** [[Rulebook - Fair Practices Code]]
- **Applies to:** [[R05 Agent Mobile App|R5]] · [[R08 Digital Nudges|R8]] · [[R09 Payment Collection and Receipt|R9]] · [[R20 Borrower Note Capture|R20]]
- **Exact values to configure:** `require_template_in_borrower_language = true` (fallback to configurable lender default if unset); prototype languages `[en, hi, mr]` (STT covers 22 scheduled languages); in force
- **Status:** researched (pending teammate review)

## CR-16 Penal charge transparency and no capitalisation

- **Clause:** RBI NBFC RBC Directions 2025 `para 30(1), (6)` (`RBI/DOR/2025-26/362`) [[Research Report#^src-17|17]][[01 Domain and Regulation#2.2 Fair Practices Code (NBFC RBC Directions 2025; banks have an equivalent)|01 Domain §2.2]] · Commercial Banks RBC Directions 2025 (`RBI/DOR/2025-26/170`, Ch. VIII FPC) [[Sources#^src-171|171]]
- **Requires:** Penal charges for default cannot be levied as `"penal interest"` or capitalised (no interest-on-interest), must be reasonable/proportionate, and their `"quantum and reason … shall be clearly disclosed"` [[01 Domain and Regulation#2.2 Fair Practices Code (NBFC RBC Directions 2025; banks have an equivalent)|01 Domain §2.2]][[Sources#^src-171|171]]
- **Our response (draft):** `LoanAccount` (`E7`) and case dues breakdown keep principal, normal interest, and penal charges separated without capitalisation; nudge templates and payment-link summaries display exact overdue + penal charge quantum and reason
- **Rulebook:** [[Rulebook - Fair Practices Code]]
- **Applies to:** [[R01 Case Intake|R1]] · [[R08 Digital Nudges|R8]] · [[R09 Payment Collection and Receipt|R9]]
- **Exact values to configure:** `capitalise_penal_charges = false`; `display_penal_quantum_and_reason = true`; in force
- **Status:** researched (pending teammate review)

## CR-17 Agent ID, authorisation and customer confidentiality

- **Clause:** RBI NBFC RBC Directions 2025 `paras 95–96, 98–99` (`id=12942`) [[Research Report#^src-17|17]][[01 Domain and Regulation#2.2 Fair Practices Code (NBFC RBC Directions 2025; banks have an equivalent)|01 Domain §2.2]] · Para `100Y(1)` / `454Y(1)` (`RBI/2026-27/230`, `/223`) [[01 Domain and Regulation#2.1 RBI recovery-agent directions 2026 (final; effective 1 Jan 2027). THE core rulebook|01 Domain §2.1]]
- **Requires:** Recovery agents must carry a copy of the notice, lender authorisation letter, and ID card showing agency and lender contacts; agents must observe strict customer confidentiality; dues may be discussed `"only with the borrower / guarantor"` [[01 Domain and Regulation#2.1 RBI recovery-agent directions 2026 (final; effective 1 Jan 2027). THE core rulebook|01 Domain §2.1–2.2]]
- **Our response (draft):** Store `auth_letter_ref` and `id_card_no` on `AgentProfile` (`E5`), render digital authorisation view in the agent app (`R5`), enforce PII masking (`R16`), and forbid third-party contact scripts/flows
- **Rulebook:** [[Rulebook - Fair Practices Code]]
- **Applies to:** [[R05 Agent Mobile App|R5]] · [[R15 Audit and Compliance|R15]] · [[R16 Security and Privacy|R16]]
- **Exact values to configure:** `require_agent_auth_letter_and_id = true`; `allow_third_party_dues_disclosure = false` (borrower/guarantor only); in force (`100Y(1)`/`454Y(1)` effective `2027-01-01`)
- **Status:** researched (pending teammate review)

## CR-18 State coercive-recovery overlays

- **Clause:** Tamil Nadu Money Lending Entities (Prevention of Coercive Actions) Act, 2025 (`Act 40 of 2025`, `s.20`) [[Research Report#^src-15|15]][[Sources#^src-176|176]] · Karnataka Micro Loan and Small Loan (Prevention of Coercive Actions) Act, 2025 (`Act 15 of 2025`, `s.1(3)`) [[Research Report#^src-14|14]][[Sources#^src-176|176]]
- **Requires:** Tamil Nadu `Act 40 of 2025 s.20` prohibits coercive actions (harassing family/parents/children, public shaming, trespassing, seizing documents/property) and **explicitly applies to RBI-registered NBFCs and co-op banks** (`3–5` yr imprisonment, `₹5 lakh` fine) [[Sources#^src-176|176]]. Karnataka `Act 15 of 2025 s.1(3)` **explicitly exempts** RBI-regulated banks, BCs, NBFCs, and HFCs, binding unregistered lenders/informal agencies instead [[Sources#^src-176|176]]
- **Our response (draft):** Compliance Guard maps `borrower.pincode -> state` (`E6`) to support state-specific compliance rule overlays (`E21`), enabling Tamil Nadu `s.20` strict escalation/audit tags for NBFC/UCB loans while keeping zero-coercion baseline active nationwide
- **Rulebook:** [[Rulebook - Fair Practices Code]]
- **Applies to:** [[R04 Allocation|R4]] · [[R08 Digital Nudges|R8]] · [[R15 Audit and Compliance|R15]]
- **Exact values to configure:** `state_overlay_key = borrower.state`; `TN_strict_anti_coercion_mode = true` (mandatory for NBFC/co-op cases in Tamil Nadu); `KA_rbi_re_exemption_note = recorded` (zero-coercion `CR-06` still enforced); in force
- **Status:** researched (pending teammate review)

## CR-19 Statutory cash-receipt limit

- **Clause:** Income-tax Act, 2025, `Section 186` and `Section 451` (effective `2026-04-01`, replacing `s.269ST` and `s.271DA` of the 1961 Act) [[Sources#^src-175|175]] · CBDT 2017 NBFC instalment clarification [[01 Domain and Regulation#2.7 Cash collection by agents|01 Domain §2.7]]
- **Requires:** Prohibits receiving `₹2,00,000` or more in cash from a person in a day, in respect of a single transaction, or relating to one event/occasion (`100%` penalty under `s.451`). `s.186(2)` exempts Government, banking companies, post office savings banks, and co-operative banks — **NBFCs remain covered** [[Sources#^src-175|175]]
- **Our response (draft):** Push UPI/QR/payment links first (`R9`); enforce a hard block in app and API at configurable cash threshold (`< ₹2,00,000` per payment and per borrower-day); require GPS stamp, photo, provisional receipt, and branch deposit confirmation (`O32`, [[04 Stress Test]] #11)
- **Rulebook:** [[Rulebook - Fair Practices Code]]
- **Applies to:** [[R09 Payment Collection and Receipt|R9]] · [[R15 Audit and Compliance|R15]]
- **Exact values to configure:** `cash_receipt_max_single_or_daily_inr = 199999` (`< 200000` blocked, configurable per lender/bank policy); in force (`2026-04-01`; verify exact Gazette text per `OQ-05`)
- **Status:** researched (pending teammate review)

## CR-20 Digital-lending pre-contact agent disclosure and data minimisation

- **Clause:** RBI Digital Lending Directions 2025, `para 5(v)`, `para 8(v)`, `para 12(i)–(iv)` (`RBI/2025-26/36`) [[Research Report#^src-8|8]][[01 Domain and Regulation#2.3 RBI Digital Lending Directions, 2025|01 Domain §2.3]]
- **Requires:** On default, REs must communicate recovery-agent details to the borrower via email/SMS **before** the recovery agent contacts the borrower (`para 8(v)`); REs must guide any LSP acting as recovery agent (`para 5(v)`); data collection must be need-based with explicit consent, avoiding phone contacts/call-logs/media harvesting, with explicit consent before sharing PII with third parties (`para 12`) [[01 Domain and Regulation#2.3 RBI Digital Lending Directions, 2025|01 Domain §2.3]]
- **Our response (draft):** Send agent-assignment notification (`SMS`/`email`) upon allocation before *any* first contact (`CALL` or `VISIT`, extending `CR-03`); mobile app requests only camera (receipt photo), microphone (consented notes), and foreground check-in GPS (never contacts, call logs, or background GPS); mask PII before any external AI call
- **Rulebook:** [[Rulebook - RBI Digital Lending Directions 2025]]
- **Applies to:** [[R04 Allocation|R4]] · [[R05 Agent Mobile App|R5]] · [[R08 Digital Nudges|R8]] · [[R16 Security and Privacy|R16]]
- **Exact values to configure:** `send_agent_notice_before_first_contact = true`; `disallow_device_contacts_calllog_media_access = true`; `explicit_consent_for_third_party_ai_pii = true`; in force since `2025-05-08`
- **Status:** researched (pending teammate review)

## CR-21 DPDP purpose notice, erasure and 90-day rights SLA

- **Clause:** DPDP Act 2023 `ss.8(7), 17(1)(a), 17(1)(f)` [[Research Report#^src-10|10]] · DPDP Rules 2025 (`G.S.R. 846(E)`), `Rules 3, 8(1)–(2), 14(3)` [[Research Report#^src-9|9]][[Sources#^src-173|173]]
- **Requires:** Standalone clear-language notice with itemised data/purposes and easy withdrawal (`Rule 3`); Data Principal rights & grievance SLA **not exceeding 90 days** (`Rule 14(3)`); erase when purpose ends unless statutory retention applies (`s.8(7)`, e.g., RBI 6-month recording `CR-02`, 1-year processing logs `Rule 8(3)`, PMLA/tax); `48 h` pre-erasure notice for Third Schedule classes (`Rule 8(2)`). Even where `s.17(1)(a)/(f)` relaxes consent/rights for enforcing legal claims or assessing loan defaulters, `s.8(5)` security safeguards (`CR-10`) remain mandatory [[01 Domain and Regulation#2.5 DPDP Act 2023 + DPDP Rules 2025|01 Domain §2.5]][[Sources#^src-173|173]]
- **Our response (draft):** Policy-driven retention engine (`O37`) checks legal holds and statutory retention minimums before erasing PII, replaces purged audit payloads with cryptographic tombstones so the hash chain verifies (`O25`, [[04 Stress Test]] #17), supports optional 48 h pre-erasure alerts, and tracks a `<= 90`-day rights/grievance SLA
- **Rulebook:** [[Rulebook - DPDP Rules 2025]]
- **Applies to:** [[R15 Audit and Compliance|R15]] · [[R16 Security and Privacy|R16]] · [[R22 Mobile-First Auditable Scalable|R22]]
- **Exact values to configure:** `rights_grievance_max_days = 90`; `pre_erasure_notice_hours = 48` (configurable); `statutory_retention_override = true` (`legal_hold` / RBI / PMLA); `audit_purge_mode = tombstone_preserve_hash`; `Rules 3, 8, 14` enforceable `2027-05-13`
- **Status:** researched (pending teammate review)

## CR-22 TRAI 1600-series BFSI calling and UCC enforcement

- **Clause:** TRAI `PR No. 135/2025` (`2025-11-19`) [[Research Report#^src-11|11]] · TRAI `TCCCPR` Second Amendment (`PR No. 11/2025`, `2025-02-12`) [[Sources#^src-174|174]] · `TCCCPR 2018` Schedule II [[Sources#^src-174|174]]
- **Requires:** Service and transactional voice calls from RBI-regulated lenders must originate from **`1600`-series** numbers (Commercial Banks by `2026-01-01`; Large NBFCs `> ₹5,000 cr` / PBs / SFBs by `2026-02-01`; remaining NBFCs / Co-ops / RRBs by `2026-03-01`); `140`-series promotional traffic restricted to `10:00–21:00`; deceptive communications count as UCC; `7-day` complaint window; `15-day` suspension (1st offence) and `1-year` disconnection + blacklisting across all operators (repeat) [[01 Domain and Regulation#2.6 TRAI TCCCPR 2018 + DLT (SMS and voice)|01 Domain §2.6]][[Sources#^src-174|174]]
- **Our response (draft):** `TelephonyProvider` (`F21`) integrates with the lender's `1600`-series click-to-call provider in production (mock bridge in demo per `S2`), logs originating CLI/provider ID, and enforces RBI's stricter `08:00–19:00` window (`CR-01`) across all calls and nudges
- **Rulebook:** [[Rulebook - TRAI SMS and DLT Rules]]
- **Applies to:** [[R08 Digital Nudges|R8]] · [[R15 Audit and Compliance|R15]] · [[R16 Security and Privacy|R16]]
- **Exact values to configure:** `production_voice_number_series = 1600`; `promotional_140_window = 10:00–21:00` (overridden by `CR-01` `08:00–19:00` for recovery); `ucc_complaint_window_days = 7`; `demo_telephony_mode = mock_bridge` (`S2`); in force (`2026-01-01` to `2026-03-01` deadlines)
- **Status:** researched (pending teammate review)

## CR-23 Hackathon originality, IP and third-party attribution

- **Clause:** Quasar 5.0 `T&C 01–06` (`quasar-vppcoe.vercel.app`) [[Rules#Terms & Conditions (last updated 20 Oct 2026)|Rules › T&C]] · Vybe Driven / Unstop Round 0–1 Rules [[Sources#^src-178|178]] · [[Original-Problem-Statement]] (`R10`, `R13`, `AS6`)
- **Requires:** Team of `2–4` members; Round 0/1 PPT submitted on official template by `2026-12-30`; original work; **permission and acknowledgement for all third-party code, datasets, APIs, and models**; no fabricated agent rankings (`R13`); `PAID` set only on gateway confirmation (`R10`); synthetic data labelled honestly without fake customer PII (`AS6`, `S4`); pre-existing code rule (`Q6`) pending written organiser reply [[Rules]][[Sources#^src-178|178]]
- **Our response (draft):** Keep a clean timestamped repo, add a dedicated *"Third-party resources & licences"* slide (`[[04 Stress Test]] #21`), verify dataset/model licences (`OQ-01`), badge all demo tables/maps as `"synthetic"` / `"demo data"`, and prepare finals plans `(a)`/`(b)` under `S1`
- **Rulebook:** [[Rulebook - Hackathon Rules]]
- **Applies to:** [[R01 Case Intake|R1]] · [[R02 Risk Scoring and Ranked Queue|R2]] · [[R10 Payment Confirmation|R10]] · [[R13 Agent Leaderboard|R13]] · [[R19 Sentiment View|R19]] · [[R23 Prototype and Pilot-to-Scale|R23]]
- **Exact values to configure:** `team_size = 3` (`2..4`); `ppt_deadline = 2026-12-30`; `finals_dates = 2027-01-23..2027-01-24`; `synthetic_data_badge = true`; `allow_fabricated_rankings = false`; `prebuilt_code_allowed = pending_Q6`
- **Status:** researched (pending teammate review)

## CR-24 RBI outsourcing due-diligence and exit portability

- **Clause:** RBI *Managing Risks in Outsourcing Directions, 2025*: `RBI/DOR/2025-26/171` (`DOR.ORG.REC.No.90/21-04-158/2025-26` Commercial Banks), `/293` (UCBs), `/363` (`DOR.ORG.REC.No.282/21-04-158/2025-26` NBFCs), issued `2025-11-28`, legacy contract transition ending `2026-04-10` [[Sources#^src-168|168]]
- **Requires:** REs retain ultimate principal accountability (`"outsource the activity, not the risk"`); cannot outsource core compliance/internal audit functions; must conduct vendor due diligence, maintain a Central Register of outsourced arrangements, enforce right-to-audit/RBI inspection access, sub-contractor disclosure, BCP/DR, and clean exit portability [[Sources#^src-168|168]][[P6 Lender as Buyer]]
- **Our response (draft):** Multi-tenant `lender_id` isolation (`F22`), tamper-evident exportable audit logs + evidence packs (`PDF`/`JSON`/`CSV`, `O8`/`O24`/`O25`), documented sub-processor & India-residency data-flow metadata (`OQ-10`), and full CSV/DB exit export for `P6` buyers
- **Rulebook:** [[Rulebook - RBI Recovery Agent Directions 2026]] · [[Rulebook - Fair Practices Code]]
- **Applies to:** [[R15 Audit and Compliance|R15]] · [[R16 Security and Privacy|R16]] · [[R22 Mobile-First Auditable Scalable|R22]] · [[R23 Prototype and Pilot-to-Scale|R23]]
- **Exact values to configure:** `export_formats_supported = [PDF, JSON, CSV]`; `lender_data_exit_export_available = true`; `subprocessor_disclosure_pack = required` (`OQ-10`); legacy transition ended `2026-04-10`
- **Status:** researched (pending teammate review)

---

## Adding a rule

Use the next free number (`CR-25`, …) with the same fields, and link it from the rulebook note and from every requirement it applies to.
