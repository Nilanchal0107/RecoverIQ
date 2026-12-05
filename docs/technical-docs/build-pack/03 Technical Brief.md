---
type: build-pack
event: Quasar 5.0 2027
doc: 03 Technical Brief
feeds: TRD
status: draft
created: 2026-11-09
tags: [hackathon, build-pack, trd]
---

# 03 Technical Brief: RecoverIQ

> 📖 New to a finance term? Linked words open the [[Glossary]].

> An offline-first collections platform. A FastAPI core over PostgreSQL/PostGIS holds the single case record. A React Native agent app syncs through an [[G5 Paying Back#Double Posting and Idempotency|idempotent]] outbox. An AI worker in the same Python codebase handles scoring, speech-to-text and sentiment on CPU. A Compliance Guard gates every outbound action. Budget ₹0. Stack chosen by the owner ([[Decision Log]], 2026-12-04).

## Architecture
```mermaid
flowchart LR
  subgraph Phone[Agent app · React Native Expo]
    UI[S13–S22] --> LDB[(SQLite cache + outbox + rule table)]
  end
  Web[Web · React + Vite · S1–S12] <--> API
  LDB <-->|/sync/push · /sync/pull| API
  subgraph Core[FastAPI · Azure for Students VM, India region]
    API[REST + RBAC] --> CG{Compliance Guard}
    CG --> N[Nudge orchestrator]
    CG --> TEL[TelephonyProvider]
    API --> AL[Allocation · OR-Tools]
    API --> PTP[PTP / escalation scheduler]
    API --> PAY[Payments · webhook · poller]
    API --> AUD[(Hash-chained audit)]
    API --> DB[(PostgreSQL + PostGIS)]
  end
  N --> X5[Brevo] & X4[Android SMS gateway] & X3[WhatsApp Cloud API]
  PAY <--> X1[Razorpay test mode]
  API <-->|job queue| AI
  subgraph AI[AI worker · same codebase · CPU]
    SC[Score: scorecard + LightGBM/SHAP]
    STT[IndicConformer]
    SEN[XLM-RoBERTa sentiment batch]
  end
```

| Component | Responsibility | Tech | Why over the obvious alternative | Owner on team |
|---|---|---|---|---|
| Agent app | S13–S22; local-first; outbox; device rule check | React Native (Expo dev build), expo-sqlite, expo-location, expo-audio, expo-background-task | Team knows TypeScript; Kotlin isn't in its skills; a PWA is weaker for GPS and background sync | Suggested: Mahipal (2nd: Nilanchal), TBD — owner to confirm |
| Core API | Cases, scoring client, [[G4 Collecting the Money#Allocation\|allocation]], [[G4 Collecting the Money#PTP (Promise to Pay)\|PTP]], payments, sync, RBAC | FastAPI, SQLAlchemy, JWT role checks | The team knows it best; one language for API and AI; PostgreSQL transactions + unique keys give exactly-once | Suggested: Nilanchal (2nd: Mahipal) |
| Compliance Guard | Pre-checks every contact, visit, call, allocation and [[G4 Collecting the Money#Nudge\|nudge]]; [[G7 Rules That Protect Borrowers#Audit Trail and Evidence Pack\|evidence pack]] | FastAPI service + `compliance_rule` table (rules as data) | A gate can't be bypassed, unlike a report; product-specific windows are just new rows | Suggested: Nilanchal (2nd: Mahipal) |
| Allocation | Filters + optimisation + rebalance | Google OR-Tools (Python) + PostGIS distances, greedy fallback | Real capacity-constrained balancing | Suggested: Jamil (2nd: Nilanchal) |
| AI service | Score v2 + SHAP; STT; sentiment batch | Python worker (same codebase), LightGBM, SHAP, IndicConformer, XLM-RoBERTa sentiment | ₹0, private, CPU only (dev laptops / VM); cloud only as fallback | Suggested: Jamil (2nd: Nilanchal) |
| Web | Role dashboards and config | React + Vite + Recharts + Leaflet (OSM attribution) | Team knows React | Suggested: Mahipal / Nilanchal |
| Channels | Email, SMS, WhatsApp | X5, X4, X3 behind one `Channel` interface + mock | ₹0; swappable | Suggested: Nilanchal |
| Telephony | Bridged call, [[G7 Rules That Protect Borrowers#Consent and Opt-In\|consented]] [[G7 Rules That Protect Borrowers#Call Recording Rule\|recording]], [[G7 Rules That Protect Borrowers#Data Retention\|retention]] | `TelephonyProvider` interface; mock implementation | Ordinary Android apps can't record calls (RR [80]); production uses a [[G7 Rules That Protect Borrowers#1600 and 140 Number Series\|1600]]-series provider. **TBD — owner decision needed (S2)** | TBD |
| Hosting | Public HTTPS ([[G5 Paying Back#Payment Confirmation\|webhooks]]), [[G7 Rules That Protect Borrowers#Data Localisation\|India region]] | Azure for Students VM (India region) + Docker Compose + Caddy | Student credits, no card; fallback: local Compose + zrok | Suggested: Jamil |

## Stack
| Layer | Choice | Reason |
|---|---|---|
| Mobile | React Native (Expo dev build) | Owner choice; team's TypeScript |
| Web | React + Vite, Recharts, Leaflet | Team skills |
| Backend | Python 3.11 + FastAPI + SQLAlchemy (API and AI worker in one codebase) | The team knows it best; one language |
| DB | PostgreSQL + PostGIS | Distance queries for allocation |
| AI | LightGBM, SHAP, NeMo/IndicConformer, XLM-RoBERTa sentiment (all CPU) | Jamil's ML background; ₹0; no GPU |
| Hosting | Azure for Students VM (India region) | Free; data stays in India ([[G2 Who Lends and Who Sets the Rules#Digital Lending, LSP and DLA\|Digital Lending]] 13(iv)) |

## External dependencies
| X-id | Name | Purpose | Docs | Auth | Free tier / limits | Setup | Fallback |
|---|---|---|---|---|---|---|---|
| X1 | [[G5 Paying Back#Payment Gateway\|Razorpay]] [[G5 Paying Back#Test Mode and Sandbox\|test mode]] | [[G5 Paying Back#Payment Link\|Payment links]], webhooks | razorpay.com/docs/payments/quickstart/ | Key ID/secret; webhook secret | No [[G7 Rules That Protect Borrowers#KYC (Know Your Customer)\|KYC]] for test mode; webhook disabled after 24 h of failures | 0.5–1 day | X2 or mock gateway with signed webhooks |
| X2 | Cashfree sandbox | Fallback gateway | cashfree.com/docs/payments/online/resources/sandbox-environment | App ID/secret | Sandbox before KYC | 1 day | Mock |
| X3 | Meta WhatsApp Cloud API | WhatsApp nudge | developers.facebook.com/docs/whatsapp/cloud-api/get-started/ | System user token | Test number; 5 verified recipients; template approval; **policy bans debt collection** | 0.5–1 day + approval | Mock inbox + `wa.me` link |
| X4 | capcom6 android-sms-gateway | SMS from a team SIM | github.com/capcom6/android-sms-gateway | Basic auth | SIM tariff; allow-list team phones; not [[G7 Rules That Protect Borrowers#DLT (Distributed Ledger Technology)\|DLT]] | 2–4 h | Logged mock |
| X5 | Brevo | Email | help.brevo.com (free plan) | API key | 300/day | 2 h | Resend / Gmail SMTP |
| X6 | IndicConformer 600M | STT | huggingface.co/ai4bharat/indic-conformer-600m-multilingual | Gated Hugging Face access | MIT; VRAM ⚠ (int8 repack ⚠) | 1 day | X16 Sarvam / Groq (disclose) |
| X7 | XLM-RoBERTa sentiment (Cardiff NLP) | Sentiment labels | huggingface.co/cardiffnlp/twitter-xlm-roberta-base-sentiment | Local | CPU; batch only; Marathi zero-shot ⚠ | 2 h | Fine-tuned MuRIL / keyword baseline |
| X8 | Home Credit Default Risk | Score v2 training/backtest | kaggle.com/competitions/home-credit-default-risk/data | Kaggle rules acceptance | Licence ⚠ check | 1 day | L&T (origination proxy) / [[G4 Collecting the Money#Risk Score and Scorecard\|scorecard]] only |
| X9 | Faker `en_IN` | Synthetic cases | faker.readthedocs.io/en/master/locales/en_IN.html | — | MIT | 0.5 day | — |
| X10 | Azure for Students | Hosting | azure.microsoft.com/pricing/offers/ms-azr-0170p | Student email, no card | $100 credit, 12 months; India region on student subscription ⚠ | 0.5 day | Local Compose + zrok |
| X11 | OSRM + Geofabrik Western India | Road distance | github.com/Project-OSRM/osrm-backend | — | Self-hosted; 211 MB extract | 0.5 day | Haversine |
| X12 | OSM tiles via Leaflet | Web maps | operations.osmfoundation.org/policies/tiles/ | — | Attribution; no bulk or offline caching | 1 h | Static map |
| X13 | zrok | Tunnel for local fallback (webhooks to a laptop) | zrok.io | Account | Free tier ⚠ limits not checked | 1 h | Azure VM public HTTPS |
| X14 | Google OR-Tools | Assignment | developers.google.com/optimization | — | Apache-2.0; Python wheel ⚠ smoke-test on the VM | 0.5 day | Greedy |
| X15 | All India Pincode Directory | Pin-code centroids | data.gov.in/catalog/all-india-pincode-directory | — | Lat/long ⚠ (secondary sources) | 0.5 day | Geocode district centroids |
| X16 | Sarvam AI | STT fallback | docs.sarvam.ai | API key | ₹100 credit (~200 min) | 1 h | Groq Whisper |
| X17 | Expo SDK modules | Location, audio, SQLite, background task | docs.expo.dev | — | Background task floor 15 min, not guaranteed | — | Foreground sync on open |
| X18 | 1600-series telephony provider | Production call bridge + recording | [[G7 Rules That Protect Borrowers#TRAI and TCCCPR\|TRAI]] PR 135/2025 | — | Not used in the demo | — | Mock (F21) |

## Data model draft (fields in doc 04)
| E-id | Entity | Key relations | Source |
|---|---|---|---|
| E1 | Lender | 1–n E2 | Seeded |
| E2 | [[G1 Money and Loans#Portfolio\|Portfolio]] (product) | n–1 E1; 1–n E7 | Seeded |
| E3 | Region / Branch | tree under E1 | Seeded |
| E4 | User (role) | n–1 E3 | Seeded / admin |
| E5 | AgentProfile | 1–1 E4 | Seeded |
| E6 | Borrower (PII encrypted) | 1–n E7 | X9 synthetic |
| E7 | LoanAccount | n–1 E6, E2; unique (lender, account_no) | F1 import |
| E8 | Case | 1–1 open per E7 | F1 |
| E9 | Score | n–1 E8; model_version → E25 | F2 |
| E10 | Allocation | n–1 E8, E5 | F4 |
| E11 | ContactAttempt (call/nudge) | n–1 E8; compliance result | F8, F21 |
| E12 | Visit | n–1 E8, E5 | F6 |
| E13 | Note | n–1 E8; audio → E27 | F20 |
| E14 | PromiseToPay | n–1 E8 | F11 |
| E15 | PaymentLink | n–1 E8; unique [[G5 Paying Back#UTR (Unique Transaction Reference)\|reference_id]] | F9 |
| E16 | Payment / LedgerEntry | n–1 E8 | F10 |
| E17 | ProcessedWebhookEvent | unique event_id | F10 |
| E18 | [[G5 Paying Back#Receipt\|Receipt]] | 1–1 E16 | F9 |
| E19 | [[G4 Collecting the Money#Dispute\|Dispute]] | n–1 E8 | F11 |
| E20 | [[G4 Collecting the Money#Escalation\|Escalation]] | n–1 E8 | F11 |
| E21 | ComplianceRule | n–1 E2 (per product) | F15 |
| E22 | AuditEvent (hash chain) | references any entity | F16 |
| E23 | SyncChange (idempotency record) | n–1 E4 device | F7 |
| E24 | DefaultRule (versioned) | n–1 E2 | F18 |
| E25 | ModelVersion / LearningProposal | — | F14 |
| E26 | SentimentAggregate (view) | over E13, E11, E14 | F19 |
| E27 | Recording | n–1 E11 or E12 | F21 |
| E28 | MessageTemplate | n–1 E1; language | F8 |

## Non-functional requirements
| Area | Requirement |
|---|---|
| Performance (demo scale) | 2,000 cases, 10 agents; queue loads < 2 s; webhook → PAID visible < 5 s; sync of 20 changes < 5 s on 4G |
| Offline | All P1 actions except calling and [[G5 Paying Back#QR Code Payment\|QR]] payment work offline; outbox survives an app kill |
| Security | TLS; AES-GCM for PII + HMAC blind index; least privilege per role; unmasking audited |
| Privacy / regulation | Data in an Indian region (Digital Lending 2025, 13(iv)); [[G7 Rules That Protect Borrowers#DPDP Act\|DPDP]] Rules 6–8: [[G7 Rules That Protect Borrowers#Data Masking\|masking]], logs ≥ 1 year, [[G7 Rules That Protect Borrowers#Data Breach Reporting\|breach]] response; [[G2 Who Lends and Who Sets the Rules#RBI (Reserve Bank of India)\|RBI]] para 100P: recordings 6 months; payments settle to the lender's account (9(ii)); [[G7 Rules That Protect Borrowers#WhatsApp Business Policy\|WhatsApp]] policy disclosed |
| Accessibility | Agent UI in Hindi, Marathi and English; large touch targets; readable in sunlight (high contrast) |
| Auditability | Every state change produces an E22 event; the chain is verifiable |

## AI component detail
| Component | Model / pipeline | Verification | Cost per call | Fallback |
|---|---|---|---|---|
| Score v1 | Points scorecard ([[G3 When Payments Stop#DPD (Days Past Due)\|DPD]], [[G3 When Payments Stop#Bounce\|bounces]], PTP history, contactability) → reasons | Fixture tests | ₹0 | — |
| Score v2 | LightGBM on Home Credit [[G1 Money and Loans#Instalment\|instalment]] features; SHAP top 3 → reason templates; location features excluded | Backtest AUC on a held-out split (report it honestly); reason sanity review | ₹0 (local) | v1 |
| Learning loop | Nightly predicted vs actual → weight or model proposal → manager approval; 5% random [[G4 Collecting the Money#Uplift and Hold-Out Group\|hold-out]] | Mechanism demo only (S4 policy) | ₹0 | Manual weight edit with approval |
| STT | IndicConformer multilingual; language picked by the agent | WER on ~50 real consented samples | ₹0 (local) | Sarvam / Groq (disclosed: data leaves the device) |
| Sentiment | XLM-RoBERTa → {−1, 0, +1} + driver keywords in batch (CPU) | Spot-check 100 labels by hand | ₹0 | MuRIL fine-tune / keyword baseline |

## AI 20/80 split
| AI scaffolds | Team must design and own |
|---|---|
| Entities, DTOs, controllers, React and RN screens, chart wiring, OR-Tools sample, HMAC helper, LightGBM/SHAP boilerplate | Case, PTP and payment state machines; idempotency and conflict rules; Compliance Guard rule mapping to RBI paragraphs; scoring features and reason wording; allocation cost function; evidence-pack contents; honesty labels |

## Risks and fallbacks (from RR §8)
| K-id | Risk | Severity | Mitigation | Demo fallback |
|---|---|---|---|---|
| K1 | Call recording / masked calling gap | High | F21 bridge | Mock bridge recording |
| K2 | Guard bypass offline | High | Device rules + GPS time + re-check on sync | Show a flagged late violation |
| K3 | Pre-built-code rule unknown | High | Organiser question Q6; plans (a)/(b) | — |
| K4 | Back-loaded schedule | High | 7 Dec minimal-everything gate | Cut list (RR §7g) |
| K5 | Synthetic results mistaken for evidence | Med | Mechanism only; WER and backtest on real data | Honesty slide |
| K6 | Bus factor | High | A second person per critical path | — |
| K7 | Demo clock pollutes audit log | Med | Live rule edit; scoped `simulated_now` | — |
| K8 | Cash path | Med | Provisional → deposit → paid | — |
| K10 | Data residency / Azure India region on student subscription | Med | India home region from day 1 | Local Compose |
| K11 | CPU-only AI | Med | Batch sentiment; background STT; int8 encoder | Cloud STT (disclosed) |
| K12 | Background sync limits | Med | Foreground sync; honest wording | Manual "sync now" |
| K13 | Webhook disabled | Med | Poller + pre-demo check | Mock gateway |
| K19 | OR-Tools install on the VM | Low | Early smoke test | Greedy |

## Build plan (RR §7e)
| Week | Milestone |
|---|---|
| 1 (10–16 Nov) | Data model, seed, F1, F17 basics; India-region server; X1 webhook end to end; X3 template submitted; RN shell on a phone |
| 2 (17–23 Nov) | F2 v1, F3, F4 greedy, F18, F5 online, F8 email + SMS; OR-Tools ARM test |
| 3 (24–30 Nov) | F7, F6, F9 (+ cash path), F11, F13 v1 |
| 4 (1–7 Dec) | F15 (server + device), F21 mock, F16, F17 encryption, F8 WhatsApp, F20, F12 v1, F19 v1, F14 skeleton. **Gate: a minimal version of every R-id** |
| 5 (8–14 Dec) | F2 v2, F4 OR-Tools, F14 hold-out, F12 polish, WER measurement |
| 6 (15–21 Dec) | **Feature freeze 21 Dec**; polish J1; agent UI translations; 3–5 outside testers |
| 7 (22–30 Dec) | Deck + 90 s video + RBI→code slide + licences slide; submit by 28 Dec |
| Finals | Plan (a) or (b): **TBD — owner decision needed (S1)** |
