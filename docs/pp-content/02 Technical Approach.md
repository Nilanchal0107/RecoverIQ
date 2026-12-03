---
type: pitch-slide
slide: 2
status: draft
owner:
updated: 2026-12-04
tags: [pitch, deck, slide]
---

# 02 Technical Approach

Template asks: (a) technologies, tools, frameworks and hardware, (b) system architecture and implementation method, (c) flowcharts, diagrams or technical illustrations.

## Slide headline

**One shared case record, four clients, and a compliance gate every action must pass.**

## On the slide

### Architecture diagram (main visual, about 60% of the slide)

Redraw this flow cleanly ([[Research Report#7c. Architecture|RR §7c]]):

```mermaid
flowchart LR
  subgraph Phone[Agent app · React Native Expo]
    UI[Worklist / Visit / Voice note] --> LDB[(SQLite cache + outbox)]
  end
  subgraph Web[Web dashboards · React]
    D[L2 / L1 / Executive views]
  end
  LDB <-->|sync push / pull| API
  D <--> API
  subgraph Core[Spring Boot core · India region]
    API[REST API + role checks] --> CG{Compliance Guard}
    CG --> N[Nudge engine]
    API --> AL[Allocation · OR-Tools]
    API --> PTP[Promise-to-pay + escalation]
    API --> PAY[Payments + webhook]
    API --> AUD[(Hash-chained audit log)]
    API --> DB[(MySQL · one case record)]
  end
  N --> E[Email] & S[SMS] & W[WhatsApp]
  PAY <-->|payment link / signed webhook| RZP[Razorpay]
  API <--> AI
  subgraph AI[AI service · FastAPI on RTX 3050]
    SC[Risk score + SHAP reasons]
    STT[Indian-language speech-to-text]
    SEN[Sentiment]
  end
```

### Tech stack (right column, compact table)

| Layer | Technology | Why |
|---|---|---|
| Agent app | React Native (Expo), SQLite, expo-location, expo-audio | Real installed Android app with GPS, mic and offline storage; team knows TypeScript |
| Web | React + Vite, Recharts, Leaflet (OpenStreetMap) | Role-based dashboards and live field map |
| Core | Spring Boot 3, JPA, Spring Security | Transactions and unique keys give exactly-once payment posting |
| Database | MySQL 8 | One case record, ledger, audit log |
| AI | Python FastAPI, LightGBM + SHAP, AI4Bharat IndicConformer, Gemma 3 4B (Ollama) | Explainable scores, 22 Indian languages, runs on our own GPU |
| Allocation | Google OR-Tools | Real workload balancing with per-agent capacity |
| Channels | Brevo email, Android SMS gateway, Meta WhatsApp Cloud API | Free tiers, each behind one switchable interface |
| Payments | Razorpay test mode (Cashfree sandbox fallback) | Payment links, signed webhooks |
| Hosting | Oracle Cloud Always Free VM (India region), Docker Compose | Free; data stays in India |
| Hardware | Laptop with NVIDIA RTX 3050 (AI service); budget Android phones (agent app tests) | Self-hosted AI, no per-call API cost |

Sources: [[Research Report#6a. Implementation options for the open decisions|RR §6a]], [[Research Report#5. Data and APIs|RR §5]], [[Decision Log]] (stack chosen 2026-11-09).

### Three engineering ideas (bottom strip, one line each)

1. **Offline outbox:** every agent action is saved on the phone with a unique ID and sent when the network returns; the server ignores repeats. R7 ([[Research Report#7a. Requirements coverage (Prescribed mode)|RR §7a]])
2. **Payment truth:** signed webhook → check signature → record event ID once → post to ledger in one transaction → receipt → reminders cancelled. R10 [[Research Report#^src-46|46]][[Research Report#^src-47|47]]
3. **Compliance Guard, enforced online and verified on sync:** the rule table runs on the phone and on the server; actions carry GPS time; the server re-checks everything on sync. R15, D1 ([[Research Report#8. Stress test|RR §8]] K2)

### Method (one line)

Riskiest parts first (sync, webhooks, speech-to-text, allocation) → a minimal working version of every requirement by 7 Dec → depth after → feature freeze 21 Dec. ([[Research Report#7e. Build order (owner plan, everything working before Round 1)|RR §7e]])

### Credits footer (required by site Terms 03 and 06)

One small line at the bottom: *Uses open-source and free-tier resources: React Native, Spring Boot, MySQL, FastAPI, LightGBM, SHAP, AI4Bharat IndicConformer (MIT), Gemma 3 (Gemma terms), OpenStreetMap (© OSM contributors), OR-Tools, Razorpay test mode. Datasets: Home Credit (licence to confirm). Demo data synthetic.*

## Visual

- The architecture diagram above, redrawn in the template's colours.
- Optional: a prototype screenshot of the agent app showing "3 pending" in the sync queue.

## Speaker notes

- The Compliance Guard is not a screen. It sits in front of every outbound action, so it can't be skipped ([[Research Report#7. MVP plan|RR §7]]).
- Explain the risk score as hybrid: a points scorecard first, then a LightGBM model whose top 3 reasons come from SHAP. Location features are excluded to avoid proxy discrimination ([[Research Report#7a. Requirements coverage (Prescribed mode)|RR §7a]] R2, K20).
- Background sync on Android runs at most every 15 minutes; sync is immediate whenever the app is open or the network returns [[Research Report#^src-82|82]].

## Sources

- Architecture: [[Research Report#7c. Architecture|RR §7c]], [[Architecture]]
- Requirement-by-requirement build: [[Research Report#7a. Requirements coverage (Prescribed mode)|RR §7a]]
- Sync design: [[Offline Sync Spec]], [[Offline-First Sync]]
- Webhook design: [[Idempotency and Webhooks]]

## Before final

- [ ] [[Architecture]] is a `stub`; it must match the diagram before the deck is final.
- [ ] Replace any component not actually built by the deadline, or mark it "planned".
- [ ] Add 1–2 real prototype screenshots.
