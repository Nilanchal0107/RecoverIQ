---
type: register
updated: 2026-11-13
tags: [register, compliance]
---

# Compliance Rules Register

Every outside rule the product must obey, one heading each. Requirement notes link to a rule by its ID instead of restating it, so a rule's wording and values live only here.

CR-01 to CR-12 were copied on 2026-11-13 from [[Research Report#The rules that bind RecoverIQ|Research Report › The rules that bind RecoverIQ]]. Status `draft` means the clause has not been re-read against the official text by a teammate.

## CR-01 Contact window

- **Clause:** Para 100Y(4) [[Research Report#^src-1|1]]
- **Requires:** "contact / visit the borrower / [[G1 Money and Loans#Guarantor|guarantor]] only between 08:00 hours and 19:00 hours", unless the borrower asks otherwise
- **Our response (draft):** Every call, visit and nudge passes through a contact-window check. Exceptions are logged with the borrower's request
- **Rulebook:** [[Rulebook - RBI Recovery Agent Directions 2026]]
- **Applies to:** [[R08 Digital Nudges|R8]] · [[R15 Audit and Compliance|R15]]
- **Exact values to configure:** _To research._
- **Status:** draft

## CR-02 Call recording and retention

- **Clause:** Para 100P [[Research Report#^src-1|1]]
- **Requires:** Recovery calls recorded; borrower told; "preserved for a period of six months"; time and number of calls documented
- **Our response (draft):** Recording-consent prompt in the call log, a [[G7 Rules That Protect Borrowers#Data Retention|retention]] timer, and a call counter per case
- **Rulebook:** [[Rulebook - RBI Recovery Agent Directions 2026]]
- **Applies to:** [[R15 Audit and Compliance|R15]] · [[R16 Security and Privacy|R16]]
- **Exact values to configure:** _To research._
- **Status:** draft

## CR-03 Pre-visit notice

- **Clause:** Para 100L [[Research Report#^src-1|1]]
- **Requires:** Agency details sent "at least [[G7 Rules That Protect Borrowers#Pre-Visit Notice|one day prior]] to the first visit"
- **Our response (draft):** Auto-notice by SMS or email when a field case is allocated; the visit check-in is blocked for 24 h
- **Rulebook:** [[Rulebook - RBI Recovery Agent Directions 2026]]
- **Applies to:** [[R04 Allocation|R4]] · [[R15 Audit and Compliance|R15]]
- **Exact values to configure:** _To research._
- **Status:** draft

## CR-04 Certified agents only

- **Clause:** Para 100I [[Research Report#^src-1|1]]
- **Requires:** Only IIBF-certified agents (existing agents get one year)
- **Our response (draft):** Allocation filters out uncertified agents
- **Rulebook:** [[Rulebook - RBI Recovery Agent Directions 2026]]
- **Applies to:** [[R04 Allocation|R4]]
- **Exact values to configure:** _To research._
- **Status:** draft

## CR-05 Prompt receipt

- **Clause:** Para 100Y(9) [[Research Report#^src-1|1]]
- **Requires:** "promptly give proper acknowledgement / receipt"
- **Our response (draft):** Instant receipt on gateway confirmation
- **Rulebook:** [[Rulebook - RBI Recovery Agent Directions 2026]]
- **Applies to:** [[R09 Payment Collection and Receipt|R9]]
- **Exact values to configure:** _To research._
- **Status:** draft

## CR-06 No harsh methods

- **Clause:** Para 100Z [[Research Report#^src-1|1]]
- **Requires:** No harsh methods, including out-of-hours calls or messages
- **Our response (draft):** [[G7 Rules That Protect Borrowers#Frequency Cap|Frequency caps]], template-only messages, a harsh-action counter
- **Rulebook:** [[Rulebook - RBI Recovery Agent Directions 2026]]
- **Applies to:** [[R08 Digital Nudges|R8]] · [[R13 Agent Leaderboard|R13]]
- **Exact values to configure:** _To research._
- **Status:** draft

## CR-07 Grievance mechanism

- **Clause:** Para 100AA [[Research Report#^src-1|1]]
- **Requires:** [[G7 Rules That Protect Borrowers#Grievance Redressal and GRO|Grievance]] mechanism; grievance officer details on recovery communications
- **Our response (draft):** Grievance footer on every nudge; [[G4 Collecting the Money#Dispute|dispute]] routing
- **Rulebook:** [[Rulebook - RBI Recovery Agent Directions 2026]]
- **Applies to:** [[R11 Promise-to-Pay and Escalation|R11]]
- **Exact values to configure:** _To research._
- **Status:** draft

## CR-08 Repayment direct to the lender

- **Clause:** Digital Lending 2025, 9(ii) [[Research Report#^src-8|8]]
- **Requires:** Repayment "directly in the [[G2 Who Lends and Who Sets the Rules#Regulated Entity (RE)|RE]]'s bank account"
- **Our response (draft):** [[G5 Paying Back#Payment Link|Payment links]] are created on the lender's own gateway account; RecoverIQ never holds money
- **Rulebook:** [[Rulebook - RBI Digital Lending Directions 2025]]
- **Applies to:** [[R09 Payment Collection and Receipt|R9]]
- **Exact values to configure:** _To research._
- **Status:** draft

## CR-09 Data stored in India

- **Clause:** Digital Lending 2025, 13(iv) [[Research Report#^src-8|8]]
- **Requires:** Data "stored only in servers located within India"
- **Our response (draft):** Host in an Indian region
- **Rulebook:** [[Rulebook - RBI Digital Lending Directions 2025]]
- **Applies to:** [[R16 Security and Privacy|R16]]
- **Exact values to configure:** _To research._
- **Status:** draft

## CR-10 Masking, logs and breach reporting

- **Clause:** DPDP Rules 2025, Rules 6–8 [[Research Report#^src-9|9]]
- **Requires:** Masking or tokenisation; logs kept at least 1 year; [[G7 Rules That Protect Borrowers#Data Breach Reporting|breach]] reported within 72 h
- **Our response (draft):** Masked views, an audit log, a retention policy
- **Rulebook:** [[Rulebook - DPDP Rules 2025]]
- **Applies to:** [[R16 Security and Privacy|R16]]
- **Exact values to configure:** _To research._
- **Status:** draft

## CR-11 SMS template registration

- **Clause:** TRAI TCCCPR / DLT [[Research Report#^src-11|11]][[Research Report#^src-12|12]]
- **Requires:** Registered SMS templates, headers and (since Nov 2025) whitelisted links
- **Our response (draft):** Demo uses an Android SMS gateway; DLT registration listed as a production step
- **Rulebook:** [[Rulebook - TRAI SMS and DLT Rules]]
- **Applies to:** [[R08 Digital Nudges|R8]]
- **Exact values to configure:** _To research._
- **Status:** draft

## CR-12 WhatsApp debt-collection ban

- **Clause:** WhatsApp Business Messaging Policy [[Research Report#^src-7|7]]
- **Requires:** "Debt collection" is a prohibited business category "irrespective of" licences
- **Our response (draft):** **Conflicts with [[Research Report#7a. Requirements coverage (Prescribed mode)|R8]].** See the checkpoint
- **Rulebook:** [[Rulebook - WhatsApp Business Messaging Policy]]
- **Applies to:** [[R08 Digital Nudges|R8]]
- **Exact values to configure:** _To research._
- **Status:** draft

## Adding a rule

Use the next free number (`CR-13`, …) with the same fields, and link it from the rulebook note and from every requirement it applies to.
