---
type: requirement
id: R20
priority: must
status: locked
owner: AI
updated: 2026-12-06
tags: [requirement]
---

# R20 Borrower Note Capture

> **Status: researching (drafted by AI, pending teammate review).** Pre-filled on 2026-11-13 from the frozen [[Research Report]]. The "current plan" below is a draft until this note is `locked`. How to fill it in: [[Conventions]].

## 1. What the problem statement says

> "by typing or by voice. Speech-to-text works in multiple local languages … saved to the case with a time stamp" (Essentials)

Source: [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope]], verbatim text in [[Original-Problem-Statement]].

**Our reading:** The agent records what the borrower actually said (why they have not paid, when they promise to pay, their circumstances) in the borrower's own words, by typing or by voice. Voice is turned into text in several local languages, and the note is saved to the case with a time stamp [[Original-Problem-Statement]]. **Why it matters:** a coded outcome ("refused", "PTP") loses the reason, and the next agent or manager needs the reason to choose the right action. The Fair Practices Code expects communication in the borrower's language [[Research Report#^src-17|17]], and field agents in India rarely type comfortably in English on the doorstep. These notes are also the richest input for sentiment ([[R19 Sentiment View|R19]], [[Assumptions#AS3 Sentiment source|AS3]]). **Not settled here:** launch languages, what happens to the audio, and transcript correction (section 11).

## 2. Users, trigger, inputs, outputs

_Who uses it, what starts it, what goes in, what comes out._

- **Personas:** [[P1 Field Recovery Agent|P1]] captures typed or multilingual voice notes on `S18` (online or offline); [[P2 Level-2 Manager|P2]] and [[P3 Level-1 Manager|P3]] read timestamped notes/transcripts on `S4` to understand borrower reasons; [[P5 Borrower|P5]] has their actual explanation preserved accurately in their language ([[R19 Sentiment View|R19]], [[Feature Catalogue|F20]]).
- **Trigger:** Agent opens `Borrower note` (`S18`) on a case (`S15`), types UTF-8 text or records audio with language selection (`O30`, `O31`), triggering server STT (`O40` in [[04 API & Data Brief#Operations|04 API & Data Brief]]).
- **Inputs:** `case_id`, typed UTF-8 note text and/or audio recording (`expo-audio`), selected language code (`hi`, `mr`, `en`, etc.), `captured_at` timestamp, and client UUID (`E13`).
- **Outputs:** Saved `Note` record (`E13`) with language tag, `captured_at`, stored audio reference (`E27`), transcribed text (`O40`), updated case timeline (`S4`, `S15`), and input into sentiment analysis (`R19`) ([[Feature Catalogue|F20]], [[04 API & Data Brief#Entities (key fields)|04 API & Data Brief › E13]]).

## 3. Business rules

_Number each rule `R20-BR1`, `R20-BR2`, … One rule per line, with exact values._

> **Decided by the owner on 2026-12-06 (wave 4 grilling sitting, [[Decision Log]]).** Every rule below was accepted as written. Numbers marked "a starting point, not sourced" are now decisions; field interviews (`OQ-06`) may revise them through the change process in [[Conventions]] §4.

1. **R20-BR1 Languages.** Voice: Hindi and Marathi through IndicConformer; English through faster-whisper `small` int8, because IndicConformer has no English ([[Integration - Speech-to-Text]]). Typed notes: any language and script, stored as UTF-8. Same three languages as the app ([[R05 Agent Mobile App|R5]]-BR8) and the score reasons ([[R02 Risk Scoring and Ranked Queue|R2]]-BR5) ([[Compliance Rules Register#CR-15 Vernacular borrower communication|CR-15]]).
2. **R20-BR2 Choosing the language.** The agent picks it before recording; the default is the borrower's `preferred_language`. No automatic detection in v1.
3. **R20-BR3 Recording limits.** At most **2 minutes** per voice note, mono AAC, which keeps a file under **2 MB**; this is the size limit [[R07 Offline Capability|R7]]-BR8 waits for (a starting point, not sourced).
4. **R20-BR4 Consent.** Before recording, the agent reads a one-line statement in the chosen language ("I will record what you tell me so it is noted correctly on your loan record") and taps "Borrower agreed". Without it, only a typed note is allowed. The consent flag is stored with the note ([[Compliance Rules Register#CR-21 DPDP purpose notice, erasure and 90-day rights SLA|CR-21]]).
5. **R20-BR5 After transcription.** The audio is kept on the server, encrypted, for the retention period in [[R16 Security and Privacy|R16]]-BR2, so a transcript can be checked in a dispute; then it is deleted with a tombstone. It is deleted from the phone once the server confirms the upload by its SHA-256 ([[R07 Offline Capability|R7]]-BR8). Who may play it: [[R16 Security and Privacy|R16]]-BR1. Audio never goes to an outside service in v1 ([[Compliance Rules Register#CR-09 Data stored in India|CR-09]]).
6. **R20-BR6 Transcription.** A background job after upload; three retries. If it still fails, the note keeps its audio with "transcript failed", and the agent may type a summary.
7. **R20-BR7 Corrections.** The agent who captured the note may correct its transcript for **7 days** (a starting point, not sourced). The machine transcript stays as version 1; each correction is a new version with editor and time. The case shows the latest with an "edited" mark and a link to the original; L2 and above see the history. Typed notes are not edited; a correction is a new note (append-only, as [[R07 Offline Capability|R7]]-BR6).
8. **R20-BR8 Time stamps.** `captured_at` is the device time, with the GPS time and upload time beside it ([[R07 Offline Capability|R7]]-BR5).

## 4. States and transitions

_The statuses this function owns and what moves a record between them. Write "Not applicable" if none._

Proposed (see the banner in §3).

- Voice note: `CAPTURED` (on the phone) `→ UPLOADED → TRANSCRIBING → TRANSCRIBED | FAILED`; `FAILED → TRANSCRIBING` on retry (R20-BR6); a `TRANSCRIBED` note gains versions when corrected (R20-BR7). Typed note: `CAPTURED → SYNCED`.

## 5. Edge cases and failures

_What can go wrong, and what the system does in each case._

1. **CPU speed and unverified `int8` repack:** IndicConformer 600M now runs on dev-laptop CPUs ([[Decision Log]] 2026-12-04); its CPU speed is unmeasured (`OQ-02` in [[Open Questions]]), risking slow transcription on stage unless notes are transcribed in the background, sentiment runs batch-only, and the int8 ONNX encoder (~0.62 GB, community repack) is benchmarked early ([[04 Stress Test]] #13; [[Research Report#^src-56|56]]).
2. **Audio blobs stalling `/sync/push` or exceeding payload limits (`413`):** Bundling voice files inside JSON sync blocks fast status updates and trips upload limits (`413 too large`); audio must queue and upload separately (`O31`) with a content-hash idempotency key ([[04 Stress Test]] #14; [[04 API & Data Brief#Operations|04 API & Data Brief › O31]]).
3. **Cloud STT fallback moving borrower audio outside India (`CR-09`):** Falling back to Groq Whisper or non-resident APIs sends borrower audio off-device/outside India and lacks Odia support in Whisper [[Research Report#^src-57|57]]; any cloud fallback must be disclosed and stripped of PII ([[04 Stress Test]] #12).
4. **Noisy doorstep speech, code-mixing, and unmeasured WER:** Real Indian borrower notes mix Hindi/Marathi/English under street noise; measuring WER on ~50 real consented voice notes proves baseline accuracy rather than guessing ([[04 Stress Test]] #9; [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]]).
5. **Non-Latin script truncation and offline reassignment loss:** Typed Devanagari/regional scripts can corrupt without strict UTF-8 handling ([[04 API & Data Brief#Edge cases|04 API & Data Brief]]), and notes captured offline on a reassigned case must still be retained and routed to the new owner ([[04 Stress Test]] #14).

## 6. Compliance rules that apply

_Link each rule in the [[Compliance Rules Register]] and say how this function obeys it._

- [[Compliance Rules Register#CR-15 Vernacular borrower communication|CR-15]]: Captures and transcribes notes in Indian regional languages so borrower explanations are preserved in the borrower's own language [[Research Report#^src-17|17]][[Sources#^src-170|170]].

## 7. How competitors do it

_Link notes in `03-competitors`. See [[Competitor Matrix]]._

- [[Manual Spreadsheets and WhatsApp]]: **no** — Scattered text notes across spreadsheets/personal chats; no multilingual voice-to-text.
- [[Credgenics]]: **partly** — `Swara` uses STT on borrower calls (vendor claim) [[Sources#^src-105|105]] and agents log visit remarks [[Sources#^src-104|104]]; field-agent multilingual voice-note STT is `unknown`.
- [[Mobicule mCollect]]: **partly** — Voice logging and Bhashini voicebots exist (vendor claim) [[Sources#^src-124|124]]; offline field-agent multilingual voice-note STT capture is `unknown`.
- [[Bank In-House Apps]]: **partly** — Typed visit feedback forms exist [[Research Report#^src-26|26]]; multilingual voice-to-text borrower note capture is `no`.
- [[DPDzero]]: **partly** — Logs AI call transcripts and borrower intent (vendor claim) [[Sources#^src-108|108]]; field-agent multilingual voice-note STT is `unknown`.
- [[Vymo CollectIQ]]: **partly** — Captures field customer feedback in CRM (vendor claim) [[Sources#^src-115|115]]; multilingual speech-to-text voice note capture is `unknown`.
- [[Spocto X]]: **partly** — `YuCI` provides real-time call transcription (vendor claim) [[Sources#^src-114|114]]; offline field-agent multilingual voice-note capture is `unknown`.
- [[Channel Vendors]]: **partly** — Transcribes phone calls [[Research Report#^src-32|32]]; no offline field-agent multilingual voice-note capture.
- [[Enterprise Collections Suites]]: **partly** — `Maestro` transcribes and logs voice calls (vendor claim) [[Sources#^src-138|138]]; offline field-agent multilingual voice-note STT is `unknown`.

See [[Competitor Matrix]].

## 8. Options and chosen approach

_What we considered, what we chose, and why._

**Current plan (draft, from [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]]):**

Typed or recorded on the phone (offline-capable; audio queued in the outbox) → IndicConformer (int8 encoder where possible, ⚠ community repack) on the AI service [[Research Report#^src-56|56]] → transcript + language + timestamp saved to the case. We record ~50 real voice notes in Hindi, Marathi and English from friends and family, with consent, and report the measured word error rate

**In the demo:** Real

**External services:** [[Integration - Speech-to-Text]]

**Options considered:**

1. **Offline audio recording (`expo-audio`) + local FastAPI `IndicConformer 600M` (int8 where verified) on CPU in the AI worker** (chosen):
   - *Pros:* MIT licence, covers all 22 scheduled Indian languages including Marathi, Hindi, and Odia [[Research Report#^src-56|56]], runs at ₹0 without sending audio to external clouds, and pairs cleanly with offline outbox upload (`O31`) [[Research Report#5. Data and APIs|Research Report §5]].
   - *Cons:* Hugging Face model is gated (`T&C 06` attribution needed), and CPU speed / community int8 reliability remain unverified (`OQ-02` in [[Open Questions]]).
2. **`faster-whisper large-v2/v3 int8` (or Groq Whisper free tier):**
   - *Pros:* Verified ~2.9 GB int8 VRAM footprint on `faster-whisper` [[Research Report#^src-57|57]] and strong English/Hindi code-mix accuracy [[03 Data and APIs#5. Speech-to-text (Indian languages)|03 Data and APIs §5]].
   - *Cons:* Whisper omits Odia (`or`) completely [[03 Data and APIs#5. Speech-to-text (Indian languages)|03 Data and APIs §5]]; Groq sends borrower audio outside India [[04 Stress Test]] #12.
3. **On-device offline `Vosk` or Cloud Indian STT APIs (`Sarvam` ₹100 free credits / `Bhashini`):**
   - *Pros:* `Vosk` gives instant offline Hindi/Gujarati/Telugu draft transcripts on-phone [[Research Report#^src-58|58]], and `Sarvam` provides ~200 min free credits for Indian languages [[Research Report#^src-59|59]].
   - *Cons:* `Vosk` lacks Marathi, Bengali, Tamil, Kannada, and Odia [[03 Data and APIs#5. Speech-to-text (Indian languages)|03 Data and APIs §5]]; `Sarvam` is credit-capped and external cloud; `Bhashini` onboarding approval timelines are unverified [[03 Data and APIs#5. Speech-to-text (Indian languages)|03 Data and APIs §5]].

Sources: [[Research Report#5. Data and APIs|Research Report §5]], [[Research Report#7a. Requirements coverage (Prescribed mode)|§7a]], [[03 Data and APIs#5. Speech-to-text (Indian languages)|03 Data and APIs §5]], [[04 Stress Test]] #12/#13/#14, [[Research Report#^src-56|56]]–[[Research Report#^src-59|59]].

**Decision:** not yet recorded in [[Decision Log]].

## 9. Dependencies

_What this needs from other requirements, and what needs this._

- Related requirements: [[R05 Agent Mobile App|R5]] · [[R07 Offline Capability|R7]] · [[R19 Sentiment View|R19]]
- Draft features that carry it:
  - F20 Borrower note capture + STT ([[01 Product Brief#Features|Product Brief › Features]])

## 10. Acceptance criteria

_What a judge can see that proves it works. Each line must be testable._

> **Derived by AI on 2026-12-05 from the decided rules; accepted when the note was locked on 2026-12-06.** (Input to [[PRD]] and [[Traceability Matrix]].) Each line checks the proposed rules in §3 and changes when they change. The ID (`R20-AC1` …) is proposed as the test ID in [[Test Plan]] and [[Traceability Matrix]]. **Live**: shown in the demo; **Test**: automated test; **Slide**: shown as evidence, not run. These replace the draft lines copied from [[01 Product Brief]].

1. **R20-AC1** (Live) A Hindi voice note recorded offline syncs and appears on the case with its transcript, language and time stamps; the transcript may be pre-made in the demo (R20-BR1, R20-BR6, R20-BR8).
2. **R20-AC2** (Test) Without "Borrower agreed", recording is disabled and only a typed note is allowed; the consent flag is stored with the note (R20-BR4).
3. **R20-AC3** (Test) Recording stops at 2 minutes and the file is under 2 MB (R20-BR3).
4. **R20-AC4** (Test) After 3 failed transcription attempts the note keeps its audio and shows "transcript failed" (R20-BR6).
5. **R20-AC5** (Test) The capturing agent can correct a transcript for 7 days; each correction is a new version, the machine transcript stays as version 1, and L2 and above see the history (R20-BR7).
6. **R20-AC6** (Test) The phone deletes the audio once the server confirms its SHA-256, and no audio is sent to an outside service (R20-BR5).
7. **R20-AC7** (Slide) Word error rate on about 50 consented clips is reported with `n` only once `OQ-02` is done ([[R24 AI-Driven Approach|R24]]-BR3).

## 11. Open questions

_Anything unanswered. Tick when answered and move the answer into the section above._

- [x] Which languages are supported at launch?
  - **Decided 2026-12-06:** accepted as proposed: R20-BR1, R20-BR2.
- [x] What happens to the audio after transcription (storage, consent, retention)?
  - **Decided 2026-12-06:** accepted as proposed: R20-BR4, R20-BR5.
- [x] Can the agent correct a wrong transcript, and is the original kept?
  - **Decided 2026-12-06:** accepted as proposed: R20-BR7.

Vault-wide questions live in [[Open Questions]].

## Sources

- [[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report §7a]]
- [[Brief#Scope (confirmed by owner, 2026-11-09)|Brief › Scope]]
