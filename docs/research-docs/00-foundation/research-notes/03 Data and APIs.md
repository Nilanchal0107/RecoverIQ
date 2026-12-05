---
type: research-notes
event: Quasar 5.0 2027
created: 2026-11-09
status: raw
tags: [hackathon, research]
---

# 03 Data and APIs: what actually works at ₹0

> 📖 New to a finance term? Linked words open the [[Glossary]].

> **Stack superseded 2026-12-04:** this raw research assumed Spring Boot + MySQL and an RTX 3050. The current stack (FastAPI + PostgreSQL/PostGIS, AI on CPU, Azure hosting) is in [[Decision Log]]. Tool facts below still hold.

Scope: the free and open-source data, APIs and infrastructure for a collections / [[G3 When Payments Stop#Due Date and Overdue|overdue]]-account platform built by students on ₹0 budget, using Android phones and RTX 3050 laptops (4–6 GB VRAM).
Method: official docs fetched 2026-11-09. **⚠ unverified** marks a claim that rests only on a secondary source or could not be confirmed on an official page. **"not stated"** means the official page does not give the figure.
Setup times are **team estimates**, not [[G8 Business and Market Words#Incumbent and Vendor|vendor]] claims.

---

## 1. Payment gateways (test or sandbox mode)

| Option | What it gives | Free? / limits | Signup / [[G7 Rules That Protect Borrowers#KYC (Know Your Customer)\|KYC]] blocker | Setup est. | Docs |
|---|---|---|---|---|---|
| **[[G5 Paying Back#Payment Gateway\|Razorpay]] [[G5 Paying Back#Test Mode and Sandbox\|Test Mode]]** | [[G5 Paying Back#Payment Link\|Payment Links]] API (`POST /v1/payment_links`), Orders/Checkout, [[G5 Paying Back#Payment Confirmation\|webhooks]], test [[G5 Paying Back#UPI (Unified Payments Interface)\|UPI]] | Test mode is free. Rate limits not stated | Quickstart says "Start integration immediately without KYC completion" and lets you use test mode "during the KYC verification process". Live mode needs KYC (24–48 h). Test keys start with `rzp_test_`. | 0.5–1 day | https://razorpay.com/docs/payments/quickstart/ |
| **Cashfree Sandbox** | PG orders, test UPI [[G5 Paying Back#VPA (UPI ID)\|VPAs]], webhooks ("mirrors production payment modes, refunds, webhooks") | Free. No time limit on test mode (from search snippet of quickstart/FAQ) | Docs snippet: sandbox keys "can be accessed immediately once your account is set up, even before production KYC". Keys start with `TEST_`. | 1 day | https://www.cashfree.com/docs/payments/online/resources/sandbox-environment · https://www.cashfree.com/docs/payments/quickstart-guide |
| **PhonePe PG UAT** | Sandbox host `api-preprod.phonepe.com/apis/pg-sandbox` plus the PhonePe Simulator app | Free | The v1 UAT docs say to ask the PhonePe Integration team for a Merchant ID. Registration goes through business.phonepe.com/pg/register. **Likely needs a business to be onboarded ⚠ unverified** | Days (waiting on humans) | https://developer.phonepe.com/payment-gateway/uat-testing-go-live/uat-sandbox |
| **Paytm staging** | Staging MID and keys, test wallet and cards | Free | Docs: "Generate your staging account credentials from the dashboard". Whether dashboard access needs KYC is **⚠ unverified** (a third-party guide says yes). The staging host differs between docs (securegw-stage.paytm.in vs securestage.paytmpayments.com). | 1–3 days | https://www.paytmpayments.com/docs/getting-started · https://paytmpayments.com/docs/testing-integration/ |
| **Stripe India** | n/a | n/a | **Blocked:** "Stripe is available by invite only in India… businesses from India can't sign up… must request an invite". Accounts must be registered businesses, not individuals. | n/a | https://docs.stripe.com/india-accept-international-payments |

### Razorpay details (verified)
- **Test UPI:** `success@razorpay` / `failure@razorpay`. Cancelling a test payment is recorded as success. https://razorpay.com/docs/payments/payments/test-upi-details/
- **Payment Link params:** `reference_id` "Must be a unique number for each Payment Link". Max 40 characters. A duplicate returns 400 ("payment link creation with reference ID already attempted"). This gives creation-side [[G5 Paying Back#Double Posting and Idempotency|idempotency]] for free: use `caseId-attemptNo` as the reference. `expire_by` defaults to 6 months, can't exceed 6 months, and must be at least 15 min in the future. `notify.sms/email` true means Razorpay sends the link, false means you do. `reminder_enable`. `callback_url`, with `callback_method=get`. Verify `razorpay_signature` on callback. https://razorpay.com/docs/api/payments/payment-links/create-standard/
- **Webhook events:** `payment_link.paid`, `payment_link.partially_paid` (Standard only), `payment_link.cancelled`, `payment_link.expired`. https://razorpay.com/docs/webhooks/payment-links/
- **Webhook security and dedupe:** `X-Razorpay-Signature` is HMAC-SHA256 of the **raw body** with the webhook secret. "Your endpoint might receive the same webhook event multiple times". Dedupe on the `x-razorpay-event-id` header, which is "unique per event". https://razorpay.com/docs/webhooks/validate-test/
- **Gotcha:** "You cannot use localhost directly". `ngrok.io`, `webhook.site` and `localhost` are blacklisted, and Razorpay suggests **zrok**. The test-mode webhook setup OTP is 754081. (same URL)
- **No double posting:** a unique constraint on `gateway_event_id` and on `(gateway_payment_id)` in the payments table. The [[G5 Paying Back#Ledger|ledger]] posting runs in the same transaction as the event insert. Treat the webhook as source of truth and the callback as UX only.

### Cashfree test VPAs
`testsuccess@gocash` (success), `testfailure@gocash` (failed), `testinvalid@gocash` (invalid VPA). From search snippets of https://www.cashfree.com/docs/api-reference/payments/data-to-test-integration. Payment-link test behaviour is not stated.

**Recommendation:** **Razorpay Test Mode** (Payment Links plus webhooks plus zrok tunnel). **Fallback:** Cashfree Sandbox. Last resort: a self-built mock gateway in Spring Boot that emits signed webhooks with the same HMAC scheme.

---

## 2. WhatsApp

| Option | What it gives | Free? / limits | Blocker | Setup est. | Docs |
|---|---|---|---|---|---|
| **Meta WhatsApp Cloud API (test number)** | Official API, templates, webhooks | Test number: "send free messages to up to 5 recipient phone numbers". Each recipient verifies with a code. | Meta developer account and app. Temporary token "expires quickly", so use a system-user token. **Policy blocker: see below** | 0.5–1 day | https://developers.facebook.com/docs/whatsapp/cloud-api/get-started/ |
| Baileys (WhiskeySockets) | Unofficial WhatsApp Web socket client (MIT) | Free | "not affiliated… authorized, endorsed by" WhatsApp. Maintainers don't condone ToS violations or bulk messaging. | 0.5 day | https://github.com/WhiskeySockets/Baileys |
| whatsapp-web.js | Unofficial Puppeteer client (Apache-2.0) | Free | README: "it is not guaranteed you will not be blocked… WhatsApp does not allow bots or unofficial clients" | 0.5 day | https://github.com/pedroslopez/whatsapp-web.js |

### Pricing (official, https://developers.facebook.com/docs/whatsapp/pricing/)
- **Per-message pricing since 1 July 2025.** Charged per delivered template message, by category (Marketing, Utility, Authentication) and recipient country code.
- **Service** (free-form inside the 24 h window): free from 1 Nov 2024 to 30 Sep 2026. **From 1 Oct 2026, 1,000 free service messages per month per business number**, after which they are charged.
- **Utility inside the customer-service window:** free from 1 Jul 2025, **charged again from 1 Oct 2026**.
- India marketing rate rose from 1 Jan 2026. The **actual India INR/USD rates are in a linked rate card, not fetched: not stated here.**

### Template categories (https://developers.facebook.com/docs/whatsapp/updates-to-pricing/new-template-guidelines)
- Utility must be "non-promotional" **and** "specific to or requested by the user" or "essential or critical". A payment reminder is shown as a utility example.
- Adding offers or discounts makes a template Marketing. An overdue notice with amount and pay link should be Utility, but **overdue notices are not explicitly covered**.

### POLICY BLOCKER (official, https://whatsappbusiness.com/policy/)
- Section 4 restricted goods and services: **"Payday loans, paycheck advances, peer-to-peer lending, debt collection, and bail bonds"**. "These prohibitions apply irrespective of the global or local licenses" held.
- Section 3: don't ask people to share full card or financial account numbers.
- [[G7 Rules That Protect Borrowers#Consent and Opt-In|Opt-in]] is required before contacting anyone.
- **Implication:** a production debt-collection use of [[G7 Rules That Protect Borrowers#WhatsApp Business Policy|WhatsApp]] Business Platform is **prohibited by policy**. For the demo, frame WhatsApp as a **"payment reminder / account alert from the lender to its own opted-in customer"** using a Utility template, and say clearly to judges that production would need Meta/BSP policy review. The unofficial libraries violate ToS and risk a ban, so use them only on a throwaway number if at all. Twilio's India SMS page also lists "money/loan" content as prohibited (see §3).

**Recommendation:** Cloud API test number, with 5 team phones as recipients and a `payment_reminder` Utility template, plus **policy disclosure in the pitch**. **Fallback:** a mocked WhatsApp channel (a simulated inbox UI) plus `wa.me/<number>?text=` click-to-chat deep links sent by the agent manually.

---

## 3. SMS (India)

| Option | What it gives | Free? / limits | Blocker | Setup est. | Docs |
|---|---|---|---|---|---|
| **capcom6 android-sms-gateway** ("SMS Gateway for Android") | Turns an Android phone into an SMS API. Local server mode (port 8080, basic auth), cloud mode, private server. Webhooks `sms:sent/delivered/failed`. Rate limiting per window. | Free, Apache-2.0. Android 5.0+. Normal SIM tariff applies | Uses a personal SIM. Not [[G7 Rules That Protect Borrowers#DLT (Distributed Ledger Technology)\|DLT]]-registered, so it sits outside the [[G7 Rules That Protect Borrowers#TRAI and TCCCPR\|TRAI]] commercial-SMS framework. Fine for a 5-phone demo, not for production. | 2–4 h | https://github.com/capcom6/android-sms-gateway |
| Twilio trial | 100 SMS (trial free units), "only send to verified phone numbers (up to 5 per account)", "SMS and voice are limited to your sign-up country" | Free trial | India domestic needs DLT-registered sender IDs (10 business days). Long codes aren't supported for India. **"money/loan" content prohibited**. Shortened URLs not allowed. | 1 day+ | https://www.twilio.com/docs/usage/tutorials/how-to-use-your-free-trial-account · https://www.twilio.com/en-us/guidelines/in/sms |
| Fast2SMS | Bulk SMS API | ₹50 signup credit (~200 SMS), per vendor pages, ⚠ vendor claim. Pay-as-you-go ₹0.25→₹0.11/SMS. | DLT entity registration is needed for DLT SMS. The vendor quotes ₹5,900 operator fee, **⚠ unverified**. Non-DLT "quick SMS" route status: not stated. | 1 day | https://www.fast2sms.com/bulk-sms-pricing |
| MSG91 | SMS/OTP API | **not checked**: ⚠ unverified | DLT required | n/a | https://msg91.com |

### TRAI DLT (official TRAI documents)
- TCCCPR 2018, in force 28 Feb 2019: "Any commercial communication from Sender is subjected to scrubbing against the content template registered… if it fails, then it is not allowed to go forward." https://www.trai.gov.in/sites/default/files/2024-09/RegulationUcc19072018.pdf
- Feb 2025 amendment: header suffixes -P/-S/-T/-G. One template can't be linked to multiple headers. https://www.trai.gov.in/sites/default/files/2025-02/Regulation_12022025.pdf
- 18 Nov 2025 direction: variable fields tagged and **URLs/APK/callback numbers pre-whitelisted**. More than 3 variables only in special cases. https://trai.gov.in/sites/default/files/2025-11/Directions_18112025_0.PDF
- **Impact:** a real collection SMS with a payment link needs a registered entity (business), header, template, **and whitelisted URL domain**. Students can't do this before 30 Dec. Demo via the Android gateway, and present DLT as a production-readiness item (template IDs stored per message, -S/-T header, whitelisted pay-link domain).

**Recommendation:** **capcom6 SMS Gateway** on a spare team phone, with Spring Boot calling its REST API and receiving delivery webhooks. **Fallback:** the Twilio trial to 5 verified numbers (content must avoid loan wording, and India routing may still fail, ⚠ unverified), or a logged mock.

---

## 4. Email

| Option | Free limits (official) | Blocker | Setup est. | Docs |
|---|---|---|---|---|
| **Brevo Free** | 300 emails/day, no expiry, no card. API, SMTP relay and webhooks included. Overflow queue up to 1,000 transactional. (help-center snippet; the direct page fetch returned 403, so ⚠ partially verified) | Sender/domain verification | 1–2 h | https://help.brevo.com/hc/en-us/articles/208580669-FAQs-What-are-the-limits-of-the-Free-plan |
| **Resend Free** | 3,000/month, **100/day**, 3 custom domains. API rate limit "same on every plan" (value not stated) | Needs a domain you own (the GitHub Pack gives a free .tech / .me / Name.com domain) | 1–2 h | https://resend.com/pricing |
| Mailtrap | Sending: 4,000/month, 150/day. Sandbox (testing): 50 test emails/month, 1 email per 10 s | Domain verification for sending | 1–2 h | https://mailtrap.io/pricing/ |
| Gmail SMTP (personal) | 500 recipients / 500 emails per day (Help Center) | App password needed (2FA). Not for production | 15 min | https://support.google.com/mail/answer/22839 |
| SendGrid | **Free plan retired 2025.** New accounts get a 60-day trial at 100 emails/day, once only | Trial expires before the event if started now | n/a | https://support.sendgrid.com/hc/en-us/articles/35270136965403 · https://www.twilio.com/en-us/changelog/sendgrid-free-plan |

**Recommendation:** **Brevo** (highest daily cap, no domain strictly required for testing). **Fallback:** Resend with a GitHub-Pack domain, or Gmail SMTP for local dev. Use the Mailtrap sandbox to test templates without real sends.

---

## 5. Speech-to-text (Indian languages)

| Option | Languages | Free? / limits | Hardware fit | Blocker | Docs |
|---|---|---|---|---|---|
| **AI4Bharat IndicConformer 600M multilingual** | All 22 scheduled languages incl. hi, mr, ta, te, bn, gu, kn, **or** | MIT, free | 600M params. Should fit a 4 GB GPU in fp16 (team estimate, ⚠ unverified; hardware not stated). Community ONNX int8 exports exist. | HF model gated (accept terms). Monolingual models need the AI4Bharat NeMo fork (`nemo-v2`). The HF multilingual one loads with `trust_remote_code`. | https://huggingface.co/ai4bharat/indic-conformer-600m-multilingual · https://github.com/AI4Bharat/IndicConformerASR |
| AI4Bharat IndicWhisper (Vistaar) | 12: bn, gu, hi, kn, ml, mr, **or**, pa, sa, ta, te, ur | MIT. Authors report the lowest WER on 39/59 benchmarks and Hindi avg WER 13.6% (self-reported) | Whisper-medium base (Hindi path suggests this), so ~5 GB per OpenAI's table. Tight on 4 GB. Use faster-whisper int8. | Per-language checkpoints | https://github.com/AI4Bharat/vistaar |
| OpenAI Whisper | hi, mr, ta, te, bn, gu, kn, ml, pa, as, ur. **No Odia** (`or` absent from `tokenizer.py`) | MIT | tiny/base ~1 GB, small ~2 GB, medium ~5 GB, turbo ~6 GB, large ~10 GB VRAM | none | https://github.com/openai/whisper |
| faster-whisper | Same as Whisper | MIT | large-v2 **int8 = 2,926 MB VRAM**, fp16 = 4,525 MB (on RTX 3070 Ti). So large-v2/v3 int8 fits a 4 GB 3050. Turbo supported. | none | https://github.com/SYSTRAN/faster-whisper |
| Vosk (offline, on-device Android) | Hindi (small 42 MB / 1.5 GB), Gujarati, Telugu, Indian English. **No** ta, mr, bn, kn, or | Apache-2.0 | Runs on Android | Coverage gaps | https://alphacephei.com/vosk/models |
| Sarvam AI API | Indian languages (Saaras/Saarika) | **₹100 free credits** per verified user, credits never expire. STT ₹0.49/min (about 200 min free). 60 req/min REST | Cloud | "verified user": verification not described | https://docs.sarvam.ai/api-reference-docs/getting-started/pricing |
| Bhashini / ULCA | Many Indian languages | Docs: "usage… shall be for the purposes of PoC only". Production or charging users means contacting them for paid plans. Up to 5 keys. | Cloud | Organisation registration with team review/approval (portal). Docs are old. ⚠ approval time unverified | https://bhashini.gitbook.io/bhashini-apis/pre-requisites-and-onboarding · https://bhashini.gov.in/ |
| Groq Whisper (large-v3 / turbo) | Whisper languages | Free plan exists. The rate-limit page shows Developer-plan base limits (20 RPM, 2K RPD, 7.2K audio-s/hour) and says free values are in account settings. Free tier file cap 25 MB (search snippet) | Cloud | none | https://console.groq.com/docs/rate-limits |
| Google Cloud STT | broad | Free-tier minutes: **⚠ unverified** (the pricing page wouldn't render; commonly cited as 60 min/month) | Cloud | Billing account with card | https://cloud.google.com/speech-to-text/pricing |

**Recommendation:** run **IndicConformer 600M** on the RTX 3050 as a Python FastAPI microservice (covers all 8 target languages incl. Odia). Also run **faster-whisper large-v3 int8** for Hindi/English code-mix plus language ID. On device: Vosk Hindi-small for offline draft transcripts, re-transcribed on the server after sync. **Fallback:** Sarvam ₹100 credits, or the Groq Whisper free plan (no Odia).

---

## 6. Sentiment (Indian languages / Hinglish)

| Option | What | Free? / limits | Hardware | Docs |
|---|---|---|---|---|
| **MuRIL base (Google)** | BERT-base. 17 languages incl. transliterated (Hinglish-friendly) | Apache-2.0 | Fine-tune on a 4 GB GPU (BERT-base) | https://huggingface.co/google/muril-base-cased |
| **IndicBERT v2 (AI4Bharat)** | 278M params, 23 Indic languages plus English | MIT | 4 GB OK for inference. Fine-tune with small batch | https://huggingface.co/ai4bharat/IndicBERTv2-MLM-only |
| Ollama Qwen3 | 0.6b (523 MB), 1.7b (1.4 GB), **4b (2.5 GB)**, 8b (5.2 GB) | Open weights | 4b fits 4–6 GB. 8b is borderline | https://ollama.com/library/qwen3 |
| Ollama Gemma3 | 1b (806 MB), **4b (3.4 GB)**, 12b (8.2 GB). "support for over 140 languages" | Open weights (Gemma terms) | 4b fits | https://ollama.com/library/gemma3 |
| Gemini API free tier | Many Flash / Flash-Lite models "Free of charge" | Per-model RPM/RPD **not stated on docs**: see aistudio.google.com/rate-limit. **Free-tier data "Used to improve our products": Yes** | Cloud | https://aistudio.google.com/docs/pricing · https://aistudio.google.com/docs/rate-limits |
| Groq free plan | gpt-oss-20b/120b, qwen etc. | Free values only in account settings (see §5) | Cloud | https://console.groq.com/docs/rate-limits |

Note: labelled Indic/Hinglish sentiment datasets were not verified here. Plan: zero-shot label ~1–2k transcripts with Qwen3-4B or Gemma3-4B, then fine-tune MuRIL for fast batch inference.
**Data-protection note:** don't send real PII to the Gemini free tier (data used for improvement). Mask before any cloud call.

**Recommendation:** **MuRIL fine-tuned** (labels bootstrapped by a local Ollama Gemma3-4B/Qwen3-4B), aggregated in SQL by person/city/state. **Fallback:** the local LLM classifies directly (slower), or the Gemini free tier on [[G7 Rules That Protect Borrowers#Data Masking|masked]] text.

---

## 7. Offline-first sync

| Option | Status / licence | Backend pairing | Notes | Docs |
|---|---|---|---|---|
| **Room + WorkManager (custom)** | Official Android guidance | **Any REST, so Spring Boot plus MySQL directly** | Google recommends a local DB as the source of truth, a queued "lazy writes" pattern drained by WorkManager with exponential backoff, and conflict resolution with "last write wins" as the common approach | https://developer.android.com/topic/architecture/data-layer/offline-first |
| WatermelonDB (React Native) | Open source | Any backend implementing pull/push | Pull: return all changes since `lastPulledAt`. Push "MUST be fully transactional". Abort on server-side modification after `lastPulledAt`. Add `last_modified` and soft-delete | https://watermelondb.dev/docs/Sync/Backend |
| PowerSync | Cloud free: 2 GB synced/month, 500 MB hosted, 50 peak concurrent clients, deactivated after 1 (or 2) weeks inactive. **Self-hosted Open Edition free** | **Postgres, MySQL, MongoDB**, SQL Server (alpha) | Writes go through your own API (Spring Boot) | https://www.powersync.com/pricing |
| ElectricSQL | Open source, self-hostable | **Postgres only, read-path only.** Writes via your own API | No MySQL | https://electric.ax/docs/intro |
| RxDB | HTTP replication against any custom server | Any | Premium vs free storage split not stated on the page fetched | https://rxdb.info/replication-http.html |
| Realm / Atlas Device Sync | **Device Sync and Device SDKs reached EOL 30 Sep 2025.** The local DB remains open source but without cloud sync | n/a, **avoid** | https://www.mongodb.com/docs/device-sync-deprecation/ · https://www.mongodb.com/docs/device-sdks-deprecation/ |
| Couchbase Lite | not checked: ⚠ unverified | Sync Gateway (Couchbase), not MySQL | n/a | n/a |

**Recommendation:** **native Kotlin: Room + WorkManager outbox**, with client-generated UUIDs plus an `Idempotency-Key` per mutation. Spring Boot `/sync/pull?since=` and `/sync/push` follow the WatermelonDB protocol semantics (transactional push, `last_modified`, tombstones, reject-if-stale). Visit check-ins are append-only events, so they never conflict. **Fallback:** if the app is React Native, use WatermelonDB with the same Spring endpoints. PowerSync Open Edition (MySQL-supported) if the team wants managed client sync.

---

## 8. Maps / geo

| Option | What | Limits / policy | Docs |
|---|---|---|---|
| All India Pincode Directory (data.gov.in) | Post-office directory. **Lat/long columns present per community and OKF sources** (fields: pincode, officename, district, statename, latitude, longitude; ~157k rows, 2021 snapshot) | GODL-India licence. **data.gov.in returned 403 to our fetch, so ⚠ lat/long unverified on the official page.** Accuracy reportedly poor in places | https://www.data.gov.in/catalog/all-india-pincode-directory (mirror: https://github.com/dropdevrahul/pincodes-india ⚠ not inspected) |
| OSM tiles (tile.openstreetmap.org) | Raster tiles | Visible attribution required. **"Offline use is not permitted"**. No bulk/prefetch. Distinct User-Agent required. May block heavy use | https://operations.osmfoundation.org/policies/tiles/ |
| Nominatim public | Geocoding | **Max 1 req/s per application**. Bulk discouraged. Scheduled scripts 4 req/min. Cache results. Valid UA/Referer | https://operations.osmfoundation.org/policies/nominatim/ |
| OSRM demo server | Routing / distance | "reasonable, non-commercial" use, ≤1 req/s, no guarantees | https://github.com/Project-OSRM/osrm-backend/wiki/Demo-server |
| Self-hosted OSRM (Docker) on a Geofabrik extract | Distance matrix | India 1.6 GB pbf. **Western Zone (Maharashtra) 211 MB**, which is laptop-friendly | https://download.geofabrik.de/asia/india.html |

**Recommendation:** load the pincode CSV into MySQL (pincode→centroid). [[G4 Collecting the Money#Allocation|Allocation]] uses Haversine plus a [[G3 When Payments Stop#DPD (Days Past Due)|DPD]] weight in SQL/Java. Run **self-hosted OSRM on the Western Zone extract** for the road distance/time `table` API. Leaflet with OSM tiles only for live viewing, with attribution. Android offline maps: don't cache OSM tiles. Show a list plus "navigate" intent instead. **Fallback:** Haversine-only distance (no OSRM), and the OSRM demo at ≤1 req/s.

---

## 9. Datasets and synthetic data

| Source | Use | Licence / access | URL |
|---|---|---|---|
| **L&T Vehicle [[G3 When Payments Stop#Default and Default Classification\|Loan Default]] (India)** | Predict default on first [[G1 Money and Loans#EMI (Equated Monthly Instalment)\|EMI]]. [[G2 Who Lends and Who Sets the Rules#Credit Bureau and Credit Score\|Bureau]]-like features, [[G1 Money and Loans#LTV (Loan-to-Value)\|LTV]], demographics. Indian context | Kaggle login. Licence not checked: ⚠ | https://www.kaggle.com/datasets/mamtadhaker/lt-vehicle-loan-default-prediction |
| Home Credit Default Risk | Large multi-table default dataset incl. [[G1 Money and Loans#Instalment\|installment]] payment history (good for DPD features) | Kaggle competition rules (accept). The page didn't render: ⚠ details unverified | https://www.kaggle.com/competitions/home-credit-default-risk/data |
| LendingClub | US loan-level data | not checked: ⚠ | n/a |
| [[G2 Who Lends and Who Sets the Rules#RBI (Reserve Bank of India)\|RBI]] Handbook of Statistics on Indian States (2024-25) | State-wise macro / banking tables to seed state-level priors | RBI, free download. DBIE portal at data.rbi.org.in | https://www.rbi.org.in/scripts/AnnualPublications.aspx?head=Handbook+of+Statistics+on+Indian+States |
| **Faker `en_IN`** | Names, `pincode_in_state()`, `+91` phone, `aadhaar_id()`, `pan()`, `gstin()`, bank | MIT | https://faker.readthedocs.io/en/master/locales/en_IN.html |
| SDV (DataCebo) | Tabular synthesizers | **Business Source License 1.1**: free use except a commercial "Synthetic Data Service". OK for a hackathon | https://github.com/sdv-dev/SDV/blob/main/LICENSE |

**Recommendation:** train the risk model (LightGBM plus SHAP reasons) on **L&T** (Indian) or Home Credit. Generate overdue-account intake CSVs with **Faker en_IN** joined to real pincodes plus RBI state priors. **Never** generate realistic Aadhaar/PAN in the UI: mask them (show last 4).

---

## 10. Free hosting / DB for the demo

| Option | Free limits (official) | Caveats | URL |
|---|---|---|---|
| **Oracle Cloud Always Free** | **Ampere A1: 2 OCPU + 12 GB RAM**, 2 AMD micro VMs (1 GB), 200 GB block, 2 Autonomous DBs (20 GB), **MySQL HeatWave single node, 50 GB** | Idle reclaim if p95 CPU, network and (A1) memory are all <20% for 7 days. "Out of host capacity" errors. Card needed for signup: not stated on the page, ⚠ unverified | https://docs.oracle.com/en-us/iaas/Content/FreeTier/freetier_topic-Always_Free_Resources.htm |
| Render Free | 750 instance-hours/month. **Spins down after 15 min idle, ~1 min spin-up**. Free Postgres **expires after 30 days** | Spring Boot cold start | https://render.com/docs/free |
| Railway | $5 one-time trial (≤30 days), then **$1/month free credit**. 1 GB RAM | Too small for always-on Spring Boot | https://docs.railway.com/reference/pricing/free-trial |
| Fly.io | **No free tier for new orgs**. $1 / 7-day trial | Card needed after trial | https://docs.fly.io/about/pricing |
| Supabase Free | 500 MB DB, 2 active projects, **paused after 1 week inactivity**, 5 GB egress, 1 GB storage | Postgres, not MySQL | https://supabase.com/pricing |
| Neon Free | 1 GB/project, 100 projects, 100 CU-hours/project/month, scale-to-zero after 5 min | Postgres. Cold-start latency | https://neon.com/pricing |
| Firebase Spark | Firestore 1 GiB, 50K reads / 20K writes / 20K deletes per day. **Cloud Storage and Functions not on Spark**. FCM free. Hosting 10 GB / 360 MB/day | Use only FCM (push-to-sync) and Hosting | https://firebase.google.com/pricing |
| Azure for Students | **$100 credit, 12 months, no [[G1 Money and Loans#Credit Card and Revolving Credit\|credit card]]**, full-time students with school email | Renewable yearly | https://azure.microsoft.com/en-us/free/students |
| GitHub Student Pack | Azure $100, **Heroku $13/month for 24 months**, MongoDB Atlas $50, free .tech / .me / Name.com domain, Datadog Pro 2 yrs | — | https://education.github.com/pack |
| DigitalOcean (Student Pack) | Official landing page still says $200 / 1 year (card or PayPal required). **Community posts say redemption closed 31 Jul 2026, ⚠ unverified**. DO is not listed on the current Pack page | Likely unavailable | https://www.digitalocean.com/landing/github-students |

**Recommendation:** **Oracle Always Free A1 (12 GB)** running Docker Compose: Spring Boot, MySQL 8, React static build (Nginx), OSRM Western Zone, plus Caddy for HTTPS (webhooks need a public HTTPS URL). ML/STT stays on the RTX 3050 laptop, exposed via a zrok tunnel. **Fallback:** Azure for Students ($100, no card), or Heroku via the Pack (dynos) with Render as a cold-start-tolerant backup. Keep a full `docker compose up` local demo as the ultimate fallback.

---

## Top blockers and risks
1. **WhatsApp policy prohibits "debt collection"** (Business Messaging Policy §4, regardless of licence). Demo only on the test number (5 recipients), frame it as an opted-in Utility payment reminder, and disclose it.
2. **TRAI DLT** blocks real commercial SMS without a registered entity, headers, templates and (since Nov 2025) whitelisted URLs. Twilio India also prohibits money/loan content. Use the Android SMS gateway for the demo.
3. **Gateway KYC:** Stripe India is invite-only and business-only. PhonePe and Paytm sandbox access likely needs merchant onboarding. Razorpay and Cashfree test modes work pre-KYC. Live payments are impossible without a business.
4. **Webhook reachability:** Razorpay blacklists ngrok.io, webhook.site and localhost. Use zrok or a public HTTPS host (Oracle plus Caddy).
5. **Cloud free-tier volatility and data use:** SendGrid free was killed in 2025, DO student credit reportedly ended July 2026, WhatsApp utility-in-window became charged Oct 2026, and Gemini free-tier data is used for training. Pin the demo to self-hosted components and mask PII before any cloud call.

Also: Realm/Atlas Device Sync EOL (Sep 2025), so don't use it. Whisper lacks Odia, so use IndicConformer. OSM tiles forbid offline caching.
