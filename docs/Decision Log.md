---
type: decision-log
event: Quasar 5.0 2027
status: active
created: 2026-11-09
tags: [hackathon, decisions]
---

# Quasar 5.0 2027: Decision Log

> 📖 New to a finance term? Linked words open the [[Glossary]].

| Date | Decision | Owner's words | Notes |
|---|---|---|---|
| 2026-11-09 | Track: FINTECH (RecoverIQ) | (provided the problem statement) | |
| 2026-11-09 | Scope: Prescribed; R1–R24 all locked | "R1-R24 lock all the features." | |
| 2026-11-09 | Build all 23 musts before the Round 1 presentation | "we will need to build all the 23 features ready before the presentation round." | Flagged: confirm with organisers that pre-built code is allowed at the finals |
| 2026-11-09 | Budget ₹0, open-source and free tiers only | "We have zero budget, we will use open-source and free tech only, we have student id" | |
| 2026-11-09 | Goal: win the fintech track · report style: narrative | "Goal is to win the fintech track." / "Report Style - narrative" | |
| 2026-11-09 | Ambiguities [[G6 Measuring Collections#Resolution Rate\|resolved]] by AI as assumptions AS1–AS6 (see Brief) | "All points are unclear, so make the assumptions which can give us the upper edge compare to our competitors" | Each one is also sent to the organisers as an open question; revise if they answer differently |
| 2026-11-09 | Differentiators: options D1+D5 (4.67/4.17), D1+D6, D1 only → **D1 Compliance Guard + D5 Field-proof app** | Selected "D1 + D5 (Recommended)" at the research checkpoint | D2, D4, D8 and D9 are adopted as implementation choices for R10, R13, R2 and R6 (no extra scope) |
| 2026-11-09 | Stack: options React Native + Spring, Kotlin + Spring, PWA + Spring → **React Native (Expo) + Spring Boot + MySQL + Python FastAPI on the RTX 3050** | Selected "React Native + Spring (Recommended)" | **Superseded 2026-12-04** (see below) |
| 2026-11-09 | R8 vs the [[G7 Rules That Protect Borrowers#WhatsApp Business Policy\|WhatsApp]] policy ban on "debt collection": options build + disclose, or build with SMS/email as production → **Build + disclose** | Selected "Build + disclose (Recommended)" | R8 unchanged. WhatsApp runs on the Cloud API test number as an [[G7 Rules That Protect Borrowers#Consent and Opt-In\|opt-in]] utility reminder behind a per-channel switch; the policy limit is stated in the pitch |
| 2026-11-09 | Stress-test fixes applied inside the owner's choices (K2, K6–K21; see Research Report §8) | No owner input needed (cheap fixes within the chosen build) | **Pending owner decision:** S1 finals plan · S2 telephony bridge for [[G7 Rules That Protect Borrowers#Call Recording Rule\|call recording]] (para 100P) · S3 schedule re-baseline (7 Dec gate) · S4 claim policy (mechanisms, not synthetic results) |
| 2026-12-03 | Stack superseded: **React Native (Expo) + Next.js + Spring Boot + PostgreSQL/PostGIS + Python FastAPI** (replaces MySQL / RTX 3050 row of 2026-11-09) | Chose "Outline version (Postgres)" in the deck interview | Used on [[Deck Outline]] Slide 02. **Superseded 2026-12-04** (see below) |
| 2026-12-03 | Idea deck: submit by 5 Dec; dense reference-style panels; base deck is a skeleton the team rewrites (template rule #6); AI images decorative only; native wireframes; mockup-walkthrough video; pricing shown as labelled target | Deck interview answers | See [[Deck Outline]] |
| 2026-12-04 | Deck source: **pp-content wins**; [[Deck Outline]] superseded (keep for layout sketches and cite register only). Numbers: add the Outline's RBL ₹2.27 cr, LocalCircles 61%, LeadSquared ₹38–62, EightyEight 40–60%, IMARC USD 190.9 M | "pp-content wins" · "Use the outline" (for numbers) | See [[PP Content Index]] |
| 2026-12-04 | Stack superseded again: **React Native (Expo) + React/Vite web + FastAPI only (API and AI worker in one codebase) + PostgreSQL/PostGIS**, AI on dev-laptop CPUs (no RTX 3050), replaces the 2026-11-09 and 2026-12-03 rows | Owner's stack table; "the outline should have dev laptops and light CPU model" | PostGIS for allocation distance; one language for API and AI. R-notes and build-pack still describe the old stack |
| 2026-12-04 | AI models (CPU): speech-to-text **AI4Bharat IndicConformer** (fallback faster-whisper); sentiment **XLM-RoBERTa multilingual sentiment** (Cardiff NLP, 3 classes; fallback keyword rules; MuRIL fine-tune later) | "According to you, what to use and why?" (AI recommendation, owner may override) | IndicConformer: 22 Indian languages incl. Marathi; notes are transcribed in the background so CPU speed is acceptable (⚠ measure). XLM-R: small, runs on CPU, trained incl. Hindi; Marathi is zero-shot ⚠ |
| 2026-12-04 | Hosting: **Azure for Students VM, India region, Docker Compose** (replaces Oracle, which needs a card) | "I have azure credits" | No card needed at sign-up (Microsoft offer page); confirm the India region is allowed on the student subscription |
| 2026-12-04 | Training data: keep the **Home Credit** backtest on the slides | "if yes then check the facts and use it" | Gives "backtested on real repayment history" instead of synthetic-only. Licence still unconfirmed (OQ-01) |
| 2026-12-04 | Event timing: submit the deck **today (4 Dec)** because only the first 100 submissions are accepted; presentations start **21 Dec**; working prototype by **21 Dec** | "Only 1st 100 submissions are allowed" · "presentation will start on 21 dec" | Rules changed at short notice; [[Rules]] snapshot is out of date |
| 2026-12-04 | Team: **Code Geass**, 4 members: Nilanchal Jena (leader), Jamil Khan, Mahipal Singh, Neha Bagal | Owner | Brief lists 3 (frozen snapshot) |
| 2026-12-04 | S2 (telephony bridge), S3 (minimal version of every R-id first, depth after; prototype by 21 Dec), S4 (claim mechanisms, not results) **confirmed**; keep all deck claims incl. "tested with 3–5 outside users" and "every lender" wording | "Yes keep all the claims" · "Nope keep it" | |
| 2026-12-04 | Old stack replaced across the vault: Spring Boot → FastAPI, MySQL → PostgreSQL/PostGIS, Next.js → React + Vite, RTX 3050 → CPU, Gemma 3 → XLM-RoBERTa sentiment, Oracle → Azure for Students. Updated: R02, R04, R07, R10, R12, R14, R16, R17, R19, R20, R22, R24, [[P6 Lender as Buyer]], [[Compliance Rules Register]] (CR-09), [[Rulebook - Hackathon Rules]], three integration notes, [[01 Product Brief]], [[03 Technical Brief]], [[04 API & Data Brief]], [[Deck Outline]], current-plan sections of [[Research Report]] (TL;DR, §5 table, §7, §7c, §7d, §7f, §7g, §9) | "Change wherever old stack is written, and update decision log" | Kept as history: §6a options and the 9 Nov checkpoint (marked superseded), the week-by-week plan, stress-test findings K1–K21, source entries, team skills in [[Brief]]. Raw notes [[03 Data and APIs]] and [[04 Stress Test]] carry a superseded banner |
