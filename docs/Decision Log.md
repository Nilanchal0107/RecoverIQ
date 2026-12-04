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
| 2026-11-09 | Stack: options React Native + Spring, Kotlin + Spring, PWA + Spring → **React Native (Expo) + Spring Boot + MySQL + Python FastAPI on the RTX 3050** | Selected "React Native + Spring (Recommended)" | |
| 2026-11-09 | R8 vs the [[G7 Rules That Protect Borrowers#WhatsApp Business Policy\|WhatsApp]] policy ban on "debt collection": options build + disclose, or build with SMS/email as production → **Build + disclose** | Selected "Build + disclose (Recommended)" | R8 unchanged. WhatsApp runs on the Cloud API test number as an [[G7 Rules That Protect Borrowers#Consent and Opt-In\|opt-in]] utility reminder behind a per-channel switch; the policy limit is stated in the pitch |
| 2026-11-09 | Stress-test fixes applied inside the owner's choices (K2, K6–K21; see Research Report §8) | No owner input needed (cheap fixes within the chosen build) | **Pending owner decision:** S1 finals plan · S2 telephony bridge for [[G7 Rules That Protect Borrowers#Call Recording Rule\|call recording]] (para 100P) · S3 schedule re-baseline (7 Dec gate) · S4 claim policy (mechanisms, not synthetic results) |
| 2026-12-03 | Stack superseded: **React Native (Expo) + Next.js + Spring Boot + PostgreSQL/PostGIS + Python FastAPI** (replaces MySQL / RTX 3050 row of 2026-11-09) | Chose "Outline version (Postgres)" in the deck interview | Used on [[Deck Outline]] Slide 02 |
| 2026-12-03 | Idea deck: submit by 5 Dec; dense reference-style panels; base deck is a skeleton the team rewrites (template rule #6); AI images decorative only; native wireframes; mockup-walkthrough video; pricing shown as labelled target | Deck interview answers | See [[Deck Outline]] |
