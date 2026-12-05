---
type: rulebook
status: researching
owner: AI
updated: 2026-12-01
tags: [compliance, rulebook]
---

# Rulebook - Hackathon Rules

> **Status: researching (drafted by AI on 2026-12-01, pending teammate review).** Event T&C, eligibility, IP/third-party licensing duties, submission mechanics, and problem-statement constraints for Quasar 5.0 (2027). Frozen event snapshot: [[Rules]] (`2026-11-09`) and [[Original-Problem-Statement]].

## 1. What it is

- **Issuer / Organiser:** Vasantdada Patil Pratishthan's College of Engineering and Visual Arts (`VPPCOE & VA`), Sion (East), Mumbai, India [[Rules#Event|Rules › Event]].
- **Event & Track:** *QUASAR 5.0 – 36-Hour International Hackathon*, Fintech Track `t-1` (*"AI-Powered Debt Collections Platform for Banks and NBFCs"* — RecoverIQ) [[Rules#Event|Rules › Event]][[Original-Problem-Statement]].
- **Official terms & portals:**
  - Official site (`quasar-vppcoe.vercel.app`, T&C last updated **20 Oct 2026**) + combined problem-statements PDF (`Quasar-5.0-all-problem-statements.pdf`) [[Rules]].
  - Registration & Round 0/1 submission platforms: **Unstop** (`unstop.com/o/wOtkqys`, initial fetch failed on 9 Nov 2026) and **Vybe Driven** (`vybedriven.in`, verified 2026-12-01) [[Rules]][[Sources#^src-178|178]].
- **Dates & format (combining [[Rules#Timeline|Rules]] + Vybe Driven / Unstop [[Sources#^src-178|178]]):**
  - **23 Oct – 25 Dec 2026:** Free registrations (`Rules` timeline says 25 Dec close; hero section says 31 Dec — treat **25 Dec** as hard deadline) [[Rules#Timeline|Rules › Timeline]].
  - **1 – 30 Dec 2026:** **Round 0 / Idea PPT submission** on the official template (Vybe Driven unlocks the submission portal and official template/problem statements once a 2+ member squad registers) [[Rules#Timeline|Rules › Timeline]][[Sources#^src-178|178]].
  - **1 – 10 Jan 2027:** **Round 1 online PPT presentations** by shortlisted teams (results **11 Jan 2027**) [[Rules#Timeline|Rules › Timeline]][[Sources#^src-178|178]].
  - **23 – 24 Jan 2027:** **36-hour offline finale** at VPPCOE & VA campus, Sion, Mumbai; prize pool **₹1,50,000** (`₹30,000` cash via cheque for 1st place per each of 5 tracks; `Q1` closed in [[Open Questions]]) [[Rules#Event|Rules › Event]][[Sources#^src-178|178]][[Open Questions]].
- **Who it binds:** All participating team members (`2–4` members; eligible students and working professionals per registration guidelines) [[Rules#Terms & Conditions (last updated 20 Oct 2026)|Rules › T&C 01]].

## 2. Clauses that affect us

Authoritative build constraints extracted from the event T&C and [[Original-Problem-Statement]] live in [[Compliance Rules Register#CR-23 Hackathon originality, IP and third-party attribution|CR-23]]:

- **T&C 01 (Eligibility & Teams):** Teams must consist of **2–4 members** providing accurate registration data [[Rules#Terms & Conditions (last updated 20 Oct 2026)|Rules › T&C 01]] *(RecoverIQ team of 3 — Nilanchal, Jamil, Mahipal — satisfies this [[Brief#Team (this event)|Brief]])*.
- **T&C 02 (Registration & Submission):** Teams must submit the Round 1 (Round 0 on Vybe Driven) PowerPoint presentation **using the official template** before the 30 Dec 2026 deadline; late or incomplete submissions may not be considered [[Rules#Terms & Conditions (last updated 20 Oct 2026)|Rules › T&C 02]][[Sources#^src-178|178]].
- **T&C 03 & 06 (Originality, Plagiarism, IP & Third-Party Licences):** All submissions must be original, must **acknowledge third-party resources used**, and teams must **obtain permission to use third-party code, datasets, APIs, and other resources** (compliance with open-source/dataset licences — Kaggle L&T/Home Credit `OQ-01`, XLM-RoBERTa sentiment model licence, IndicConformer gated HF terms, OSM attribution, Razorpay/Meta sandbox terms — plus a mandatory *"Third-party resources & licences"* slide per [[04 Stress Test]] #21) [[Rules#Terms & Conditions (last updated 20 Oct 2026)|Rules › T&C 03, 06]].
- **T&C 04 (Evaluation & Results):** Judged on innovation, problem understanding, technical feasibility, implementation, potential impact, and presentation quality; judging panel decisions are final; no weights published (`Q2` in [[Open Questions]]) [[Rules#Terms & Conditions (last updated 20 Oct 2026)|Rules › T&C 04]].
- **T&C 05 (Code of Conduct) & Pre-Existing Code Ambiguity (`Q6`):** Bars harassment, cheating, or unfair practices [[Rules#Terms & Conditions (last updated 20 Oct 2026)|Rules › T&C 05]]. Published T&C say **nothing** about pre-existing code or tech-stack restrictions, yet the site describes 23 Jan as *"The build begins… the clock starts"* — creating `Q6` / `S1` (the highest-severity project risk in [[04 Stress Test]] #4).
- **T&C 07–08 (Communication & Organiser Rights):** Updates arrive via Unstop/Vybe Driven/email; committee may adjust schedule, format, or arrangements [[Rules#Terms & Conditions (last updated 20 Oct 2026)|Rules › T&C 07–08]].
- **Problem Statement integrity rules ([[Original-Problem-Statement]]):**
  - *No fabricated rankings (`R13`):* Agent leaderboard and progress views must be calculated strictly from confirmed system events, never hardcoded or padded.
  - *Gateway-only payment truth (`R10`):* Cases may never be marked `PAID` or closed until confirmed by the payment gateway (webhook/reconciliation), preventing double posting.
  - *No real customer PII / synthetic labelling (`AS6`, `CLAUDE.md`):* Demo data is synthetic and explicitly labelled `"synthetic"` on screen; mechanisms (learning loop, hold-out, sentiment) are demonstrated honestly without claiming real-world lift from synthetic numbers (`S4` in [[Open Questions]]).
- *(Owner constraint distinct from event rules: ₹0 budget using open-source and free tiers only, per [[Decision Log]] and `CLAUDE.md`.)*

## 3. Clauses not yet read

- **Official PPT template (`Q3` closed in [[Open Questions]]) & Vybe Driven submission guidelines:** Official template URL captured (`https://quasar-vppcoe.vercel.app/api/assets/quasar/templates/quasar-5-0-idea-submission-template-ab39fd11.pptx` [[Open Questions]]), while downloading/inspecting the `.pptx` slide requirements and any logged-in Vybe Driven submission rules (video links, slide caps) remains open.
- **Unstop fine-print eligibility/round rules:** Search summaries confirmed online Round 1 presentation and 36 h offline finale, while the client-rendered Unstop page's full legal text was not scraped directly [[Rules]].
- **Exact third-party dataset/model licences (`OQ-01`):** Kaggle `Home Credit Default Risk` competition rules and `L&T Vehicle Loan Default` licence remain unchecked against T&C 06 permission requirements [[03 Data and APIs#9. Datasets and synthetic data|03 Data and APIs §9]].

## 4. Open questions

- [ ] **Urgent — Resolve `Q6` & `S1` in [[Open Questions]]:** Email `quasar@pvppcoe.ac.in` to obtain written organiser confirmation on whether a pre-built prototype from Round 0/1 may be brought to and extended during the 36-hour finale (or whether finals require fresh 36 h implementation under plan `(b)`).
- [ ] **Resolve `Q2` in [[Open Questions]] & inspect `Q3` template:** Download and inspect the official `.pptx` template (`Q3`), and check on Vybe Driven/Unstop whether judging weights or finals deliverable specs (repo vs video vs live demo) are published inside the portal.
- [ ] **Resolve `Q4`, `Q5`, `Q7`, `Q8` in [[Open Questions]]:** Confirm sandbox/test-mode acceptability (`Q4`), L1 vs L2 seniority (`Q5`), full confirmation of online Round 0/1 vs offline Finals (`Q7`), and allocation/sentiment ambiguities (`Q8`).
- [ ] **Resolve `OQ-01` in [[Open Questions]]:** Verify Kaggle dataset licences (`Home Credit` and `L&T`) to satisfy T&C 06 permission and attribution duties.

## Sources

- [[Rules]] · [[Original-Problem-Statement]] · [[Open Questions]] (`Q1–Q8`, `S1`, `S4`, `OQ-01`)
- [[Research Report#^src-73|73]]
- [[Sources#^src-178|178]]
- [[04 Stress Test]] (#4, #21)
