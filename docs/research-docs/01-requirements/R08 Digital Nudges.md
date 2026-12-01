---
type: requirement
id: R08
priority: must
status: researching
owner: AI
updated: 2026-12-01
tags: [requirement]
---

# R08 Digital Nudges

> **Status: researching (drafted by AI, pending teammate review).** Pre-filled on 2026-11-13 from the frozen [[Research Report]]. The "current plan" below is a draft until this note is `locked`. How to fill it in: [[Conventions]].

## 1. What the problem statement says

> "SMS, WhatsApp, and email nudges with secure payment links while enforcing frequency caps and quiet hours" (Core)

Source: [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope]], verbatim text in [[Original-Problem-Statement]].

**Our reading:** Automatic reminders to borrowers by SMS, WhatsApp and email, each carrying a secure [[G5 Paying Back#Payment Link|payment link]], limited by a [[G7 Rules That Protect Borrowers#Frequency Cap|frequency cap]] (how many messages) and quiet hours (when not to send) [[Original-Problem-Statement]]. See [[G4 Collecting the Money#Nudge|nudge]]. **Why it matters:** nudges are what lets low-risk cases pay without a visit ([[R03 Channel Decision|R3]]). The limits are law, not politeness: RBI allows contact only 08:00–19:00 ([[Compliance Rules Register#CR-01 Contact window|CR-01]]) and forbids harsh methods including excessive messaging ([[Compliance Rules Register#CR-06 No harsh methods|CR-06]]); SMS must use registered templates ([[Compliance Rules Register#CR-11 SMS template registration|CR-11]]). A known conflict: WhatsApp's business policy bans debt collection as a category ([[Compliance Rules Register#CR-12 WhatsApp debt-collection ban|CR-12]]) [[Research Report#^src-7|7]]. Reviews also show borrowers harassed after they had already paid [[Research Report#Low-star review themes (field-agent apps)|Research Report §4 review themes]]. **Not settled here:** cap values, templates, and stop triggers (section 11). Live vs simulated channels: [[Assumptions#AS4 Live versus simulated channels|AS4]].

**Assumptions in force:** [[Assumptions#AS4 Live versus simulated channels|AS4]]

## 2. Users, trigger, inputs, outputs

_Who uses it, what starts it, what goes in, what comes out._

- **Personas:** [[P5 Borrower|P5]] receives vernacular SMS, WhatsApp Utility, and email nudges carrying payment links (`S23`, `J3`); [[P2 Level-2 Manager|P2]] sends ad-hoc nudges from `S4` (`O6`) and checks blocked attempts; [[P3 Level-1 Manager|P3]] configures rules, templates, and per-channel kill switches (`S7`, `O17`, `O18`).
- **Trigger:** Case routed to `DIGITAL` self-cure ([[R03 Channel Decision|R3]]), scheduled cadence step, or manual manager trigger on `S4` (`O6` in [[04 API & Data Brief#Operations|04 API & Data Brief]]).
- **Inputs:** Case and dues breakdown (`E7`, `E8`), `Borrower` contact details, `preferred_language`, and opt-in flags (`E6`), `MessageTemplate` (`E28` with GRO footer and payment link), `ComplianceRule` table (`E21`), and active channel toggle states (`O18`).
- **Outputs:** Dispatched SMS / WhatsApp / email `ContactAttempt` (`E11` = `SENT`/`DELIVERED`) or blocked attempt (`BLOCKED` + `compliance_rule_ids[]`), automatic channel fallback on disabled channels (`503`), and `AuditEvent` (`E22`) ([[Feature Catalogue|F8]], [[04 API & Data Brief#Operations|04 API & Data Brief › O6, O18]]).

## 3. Business rules

_Number each rule `R08-BR1`, `R08-BR2`, … One rule per line, with exact values._

_To research._

## 4. States and transitions

_The statuses this function owns and what moves a record between them. Write "Not applicable" if none._

_To research._

## 5. Edge cases and failures

_What can go wrong, and what the system does in each case._

1. **WhatsApp Business Policy ban and 5-recipient test limit:** Meta's policy bars `"debt collection"` `"irrespective of"` licences [[Research Report#^src-7|7]][[Sources#^src-177|177]]; overdue templates risk rejection or re-categorisation, and the Cloud API test number reaches at most 5 pre-verified recipients [[Research Report#^src-50|50]] ([[04 Stress Test]] #16; `OQ-11` in [[Open Questions]]).
2. **TRAI DLT blocks and personal-SIM SMS exposure:** Commercial Indian SMS requires DLT entity/header/template registration plus pre-whitelisted URLs [[Research Report#^src-12|12]][[Sources#^src-174|174]], while Twilio India bans loan content [[Research Report#^src-53|53]]; using an Android SMS gateway (`capcom6`) outside a strict team-phone allow-list violates TRAI rules ([[04 Stress Test]] Quick checks).
3. **Post-payment and post-auto-debit borrower harassment:** `CF Collections` borrower reviews report 3 daily early-morning calls despite successful monthly auto-debit [[Sources#^src-128|128]], and manual EOD reconciliation leaves reminders firing after payment [[Sources#^src-141|141]] ([[Field App Review Themes]], [[04 Stress Test]] #11).
4. **Frequency caps counted per loan instead of per borrower:** Borrowers holding multiple loans (`6.6%` PAR 31–180 for MFI borrowers with `>3` lenders [[Sources#^src-165|165]]) receive multiplied nudges unless caps aggregate per borrower ([[04 Stress Test]] #18).
5. **Demo clock tampering and channel outage (`503`):** Changing a global system clock to 19:05 writes fake timestamps into the audit chain (edit the rule end time live instead) ([[04 Stress Test]] #10), while disabled/failing channels require fallback to the next allowed channel ([[04 API & Data Brief#Edge cases|04 API & Data Brief]]).
6. **Untested vernacular translations:** Sending English-only fee notices obscures dues, while unreviewed Hindi/Marathi templates risk misleading wording (`OQ-12` in [[Open Questions]]; [[04 Stress Test]] #20).

## 6. Compliance rules that apply

_Link each rule in the [[Compliance Rules Register]] and say how this function obeys it._

- [[Compliance Rules Register#CR-01 Contact window|CR-01]]: Blocks every outbound nudge outside the portfolio's active contact window before sending [[Research Report#^src-1|1]].
- [[Compliance Rules Register#CR-06 No harsh methods|CR-06]]: Enforces template-only messaging and cross-loan per-borrower frequency caps to prevent excessive contact [[Research Report#^src-1|1]][[04 Stress Test]].
- [[Compliance Rules Register#CR-07 Grievance mechanism|CR-07]]: Requires Grievance Redressal Officer contact details on every template and pauses nudges while a dispute is open [[Research Report#^src-1|1]][[Assumptions#AS5 Promise-to-pay routing|AS5]].
- [[Compliance Rules Register#CR-11 SMS template registration|CR-11]]: Stores DLT entity, header suffix, template ID, and whitelisted URL domain metadata for production while restricting demo Android SMS sends to an allow-list [[Research Report#^src-12|12]][[Sources#^src-174|174]].
- [[Compliance Rules Register#CR-12 WhatsApp debt-collection ban|CR-12]]: Gates WhatsApp behind a per-channel kill switch, enforces explicit opt-in and `UTILITY` payment-reminder templates with masked IDs, and discloses the Meta ban [[Research Report#^src-7|7]][[Decision Log]].
- [[Compliance Rules Register#CR-15 Vernacular borrower communication|CR-15]]: Renders templates in the borrower's `preferred_language` [[Research Report#^src-17|17]].
- [[Compliance Rules Register#CR-16 Penal charge transparency and no capitalisation|CR-16]]: Ensures payment reminders clearly disclose overdue principal/interest and any penal charge quantum and reason [[Research Report#^src-17|17]].
- [[Compliance Rules Register#CR-18 State coercive-recovery overlays|CR-18]]: Applies borrower-state anti-coercion overlays (such as Tamil Nadu) to outbound messaging checks [[Sources#^src-176|176]].
- [[Compliance Rules Register#CR-20 Digital-lending pre-contact agent disclosure and data minimisation|CR-20]]: Triggers mandatory SMS/email agent disclosure before first agent contact and avoids requesting sensitive IDs in chat [[Research Report#^src-8|8]].
- [[Compliance Rules Register#CR-22 TRAI 1600-series BFSI calling and UCC enforcement|CR-22]]: Ensures any callback numbers or linked voice outreach referenced in nudges obey TRAI `1600`-series and UCC rules [[Research Report#^src-11|11]][[Sources#^src-174|174]].

## 7. How competitors do it

_Link notes in `03-competitors`. See [[Competitor Matrix]]._

- [[Manual Spreadsheets and WhatsApp]]: **no** — Ad-hoc personal WhatsApp/SMS violates [[Compliance Rules Register#CR-11 SMS template registration|DLT (CR-11)]], lacks [[Compliance Rules Register#CR-01 Contact window|quiet hours (CR-01)]], and has no global [[Compliance Rules Register#CR-06 No harsh methods|frequency caps (CR-06)]].
- [[Credgenics]]: **yes** — SMS, WhatsApp, email, IVR, and `Swara` voicebot with payment links (vendor claim) [[Research Report#^src-20|20]][[Sources#^src-105|105]].
- [[Mobicule mCollect]]: **yes** — WhatsApp, RCS, SMS, email, IVR, and multilingual voice bots (vendor claim) [[Sources#^src-121|121]][[Sources#^src-124|124]].
- [[Bank In-House Apps]]: **partly** — `IDFC`/`IDBI` send payment links via SMS/email [[Research Report#^src-26|26]][[Sources#^src-126|126]]; automated frequency-capped multi-channel nudging is `no` (`CF Collections` drew harassment complaints despite active auto-debit [[Sources#^src-128|128]]).
- [[DPDzero]]: **yes** — Automated WhatsApp, SMS, RCS, IVR, and Voice AI in 8+ languages with caps and time windows (vendor claim) [[Sources#^src-108|108]].
- [[Vymo CollectIQ]]: **partly** — Mentions omnichannel orchestration (vendor claim) [[Sources#^src-117|117]]; borrower-level quiet hours, frequency caps, and DLT/WhatsApp self-cure messaging are `unknown`.
- [[Spocto X]]: **yes** — `Smart Collect`, `YuVoice`, and `YuVin` send omnichannel links, voicebots, and video messages (vendor claim) [[Sources#^src-111|111]].
- [[Channel Vendors]]: **yes** — Core capability: SMS, WhatsApp, RCS, IVR, voicebots, calling-window and DND/consent checks (vendor claim) [[Research Report#^src-31|31]][[Sources#^src-132|132]][[Sources#^src-133|133]].
- [[Enterprise Collections Suites]]: **yes** — SMS, WhatsApp, email, IVR, and `Maestro` multilingual AI voice bots (vendor claim) [[Sources#^src-136|136]][[Sources#^src-138|138]].

See [[Competitor Matrix]].

## 8. Options and chosen approach

_What we considered, what we chose, and why._

**Current plan (draft, from [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]]):**

Nudge orchestrator → channel adapters: Brevo email [[Research Report#^src-54|54]], Android SMS gateway [[Research Report#^src-52|52]] (sends only to an allow-list of team phones), WhatsApp Cloud API test number [[Research Report#^src-50|50]] (template submitted in week 1). Caps counted **per borrower**, not per loan, and quiet hours enforced by the Compliance Guard. Per-channel kill switch

**In the demo:** Real sends; WhatsApp to 5 test numbers; SMS not DLT-registered (stated)

**Differentiators involved:** [[Differentiator Register#D1 Compliance Guard|D1]]

**External services:** [[Integration - WhatsApp]] · [[Integration - SMS]] · [[Integration - Email]]

**Options considered:**

1. **Unified `Channel` orchestrator with free sandboxes (Brevo email, allow-listed `capcom6` Android SMS gateway, WhatsApp Cloud API test number + Utility switch) behind Compliance Guard:**
   - *Pros:* Demonstrates all three channels live at ₹0 (`AS4`), keeps WhatsApp toggleable and policy-disclosed (`Decision Log`), and enforces `CR-01`/`CR-06`/`CR-07` uniformly before dispatch [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]][[Research Report#^src-50|50]][[Research Report#^src-52|52]][[Research Report#^src-54|54]].
   - *Cons:* WhatsApp test number caps at 5 verified phones [[Research Report#^src-50|50]], and Android SMS is non-DLT demo-only requiring explicit allow-listing [[03 Data and APIs#3. SMS (India)|03 Data and APIs §3]].
2. **SMS + Email only (omitting live WhatsApp sends):**
   - *Pros:* Avoids Meta's `"debt collection"` policy restriction (`CR-12`) altogether [[Research Report#^src-7|7]].
   - *Cons:* Leaves the prompt's explicit `"SMS, WhatsApp, and email nudges"` requirement unfulfilled in live stage demos [[Research Report#6c. Weighted scoring (top 6)|Research Report §6c Checkpoint]].
3. **Unofficial WhatsApp libraries (`Baileys` / `whatsapp-web.js`) or paid CPaaS (`Twilio` / `Exotel` / `Fast2SMS`):**
   - *Pros:* No 5-recipient limit via unofficial bots; DLT-ready production routing on commercial Indian CPaaS.
   - *Cons:* Unofficial WhatsApp clients violate ToS and risk account bans [[03 Data and APIs#2. WhatsApp|03 Data and APIs §2]]; Twilio India prohibits loan content and requires DLT sender IDs [[Research Report#^src-53|53]]; commercial CPaaS violates the ₹0 budget.

Sources: [[Research Report#5. Data and APIs|Research Report §5]], [[Research Report#6c. Weighted scoring (top 6)|§6c Checkpoint]], [[Research Report#7a. Requirements coverage (Prescribed mode)|§7a]], [[03 Data and APIs]], [[Decision Log]], [[Research Report#^src-7|7]][[Research Report#^src-50|50]][[Research Report#^src-52|52]]–[[Research Report#^src-54|54]].

**Decision:** not yet recorded in [[Decision Log]].

## 9. Dependencies

_What this needs from other requirements, and what needs this._

- Related requirements: [[R03 Channel Decision|R3]] · [[R09 Payment Collection and Receipt|R9]] · [[R15 Audit and Compliance|R15]]
- Draft features that carry it:
  - F8 Nudge orchestrator ([[01 Product Brief#Features|Product Brief › Features]])
  - F15 Compliance Guard + evidence pack (D1) ([[01 Product Brief#Features|Product Brief › Features]])

## 10. Acceptance criteria

_What a judge can see that proves it works. Each line must be testable._

- Draft from F8: A cap or window breach is blocked with a reason · each channel can be toggled · [[G7 Rules That Protect Borrowers#Grievance Redressal and GRO|grievance]] footer present
- Draft from F15: An out-of-window action is blocked online and flagged on sync if done offline · the evidence pack lists every contact with its check result

_To research._

## 11. Open questions

_Anything unanswered. Tick when answered and move the answer into the section above._

- [ ] What are the exact frequency caps and quiet hours, and what is the source for each number?
- [ ] Which templates exist per channel and language, and what triggers each?
- [ ] What stops nudges (payment, promise to pay, dispute, opt-out)?
- [ ] Does R8 v1 apply [[Compliance Rules Register#CR-18 State coercive-recovery overlays|CR-18]] state overlays and [[Compliance Rules Register#CR-20 Digital-lending pre-contact agent disclosure and data minimisation|CR-20]] first-contact agent disclosure templates automatically (`OQ-16` in [[Open Questions]])?

Vault-wide questions live in [[Open Questions]].

## Sources

- [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]]
- [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope]]
