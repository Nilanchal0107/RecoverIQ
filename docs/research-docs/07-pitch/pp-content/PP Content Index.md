---
type: index
status: draft
owner:
updated: 2026-12-04
tags: [index, pitch, deck]
---

# PP Content Index

Content for the Round 1 idea deck, one note per slide of the official **Quasar 5.0 Idea Submission Template (PS 01–04)**. Local copy of the template: `templates/Quasar_5.0_Idea_Submission_Template_PS01_to_PS_04.pdf` (kept out of git).

This folder is the single source for the deck (owner decision, 2026-12-04, [[Decision Log]]). [[Deck Outline]] is superseded: use it only for its layout sketches and cite register. The template allows **exactly 5 content slides plus Slide 0**, no extras.

## Slides

| #   | Note                                      | Template asks for                                                                      | Judging criterion it carries ([[Judge Lens]], equal weights) |
| --- | ----------------------------------------- | -------------------------------------------------------------------------------------- | ------------------------------------------------------------ |
| 0 | Team Information | Team **Code Geass** · RecoverIQ: compliant, offline-first debt collections · PS 01 · FinTech · India · Nilanchal Jena (Leader), Jamil Khan, Mahipal Singh, Neha Bagal | n/a |
| 1   | [[01 Proposed Solution]]                  | Problem analysis, the idea and how it works, key features and unique aspects           | Problem understanding, Innovation                            |
| 2   | [[02 Technical Approach]]                 | Tech, tools, frameworks and hardware; architecture; methodology; diagrams              | Technical feasibility, Implementation                        |
| 3   | [[03 Feasibility and Viability]]          | Technical, economic and operational feasibility; risks; resources and mitigations      | Technical feasibility                                        |
| 4   | [[04 Impact and Benefits]]                | Impact on audience; social, economic and environmental benefits; scalability; outcomes | Potential impact                                             |
| 5   | [[05 Business Model and Market Analysis]] | Value proposition, customers, revenue, costs; competitors; USPs; 1–2 min video link    | Potential impact, Innovation                                 |

## How each note is laid out

1. **Slide headline:** one line, the claim the slide makes.
2. **On the slide:** the bullets, table or diagram that go on the slide. Short enough to fit.
3. **Visual:** what to draw or screenshot.
4. **Speaker notes:** what to say if presenting or recording the video.
5. **Sources:** every fact links to the vault note that owns it.
6. **Before final:** gaps that must be closed first.

## Template rules (from the official PDF)

- 5 slides plus Slide 0. Keep the template's basic layout.
- Readable fonts, short points, no long paragraphs.
- Include images, diagrams, flowcharts or prototype screenshots.
- Genuine information with references. Put a short reference line at the bottom of each slide.
- AI-generated or automatically generated PPT content is prohibited. The team writes the final slide wording from these notes.
- File name: `CodeGeass_PS01_RecoverIQ`.
- Pitch video (1–2 min), shareable link, on Slide 5.
- Final once submitted; no changes after.
- **Submit the deck today, 4 Dec 2026.** Only the first 100 submissions are accepted, so early submission matters more than the official close (owner, 2026-12-04; the rules changed at short notice, so [[Rules]] is out of date).
- **Presentations start 21 Dec.** The working prototype must be ready by then; work on it continues after the deck is submitted.
- Acknowledge third-party resources (site Terms, clauses 03 and 06): put a one-line credits footer on Slide 2.
- PS01 coordinator for queries: listed in the template PDF.

## Honesty lines that must appear somewhere in the deck

Decided in [[Decision Log]] and [[Research Report#8. Stress test|Research Report §8]]:

- Demo data is synthetic and labelled. We show mechanisms, not recovery results (S4 confirmed 2026-12-04).
- WhatsApp's policy prohibits debt collection; our WhatsApp nudge is an opt-in utility reminder on a test number, behind a switch.
- Demo SMS is sent from a team SIM and is not DLT-registered.
- Call recording runs through a mock telephony bridge in the demo; production uses the lender's 1600-series provider (S2 confirmed 2026-12-04).
- Payments run in Razorpay test mode.

## Verification log (2026-12-04)

Checked against primary or official sources, not only the vault:

| Claim used on the slides | Checked against | Result |
|---|---|---|
| RBI recovery directions dated 6 Aug 2026, effective **1 Jan 2027** | RBI notifications RBI/2026-27/223 (commercial banks), /226 (RRBs), /229 (AIFIs), para 3(2) | ✅ Confirmed |
| Contact only 08:00–19:00 | Para 454Y(4) (banks); 100Y(4) in the NBFC version [[Research Report#^src-1\|1]] | ✅ Confirmed |
| Calls recorded, kept 6 months | Para 454P | ✅ Confirmed |
| Agency details at least one day before the first visit | Para 454L | ✅ Confirmed |
| IIBF-certified agents only | Para 454I. ⚠ The one-year grace for existing agents appears in the RRB and AIFI versions; not seen in the commercial-bank version | ✅ with caveat |
| Prompt receipt on collection | Para 454Y(9) | ✅ Confirmed |
| 1,457 UCBs (Mar 2025), 458 in Maharashtra | RBI publication (UCB count) and a Lok Sabha answer of 19 Aug 2025 (state table) | ✅ Confirmed; cite RBI and Lok Sabha, not PIB |
| Judging criteria (six, no weights) | Site Terms, clause 04 | ✅ Confirmed |
| Submission deadline | Owner, 2026-12-04 | Submit 4 Dec (first 100 submissions only); presentations from 21 Dec |
| Ombudsman FY25: 13.34 lakh complaints, 29.25% about loans and advances | RBI Annual Report of Ombudsman Scheme 2024-25; Tribune and Business Standard coverage | ✅ Confirmed (category is "loans and advances", not "loans and cards") |
| Home Credit dataset licence | Kaggle competition rules page | ⚠ Not confirmed (rules page needs a login); check before naming the dataset |

Not re-checked on the web: competitor ratings (Play Store ratings change; re-check the week of submission), penalty amounts, Ombudsman complaint count.

## Open before the deck is final

- [ ] Sources behind slides 1–5 are mostly `researching`, `stub` or frozen. Lock them or accept them as deck-ready.
- [ ] Q6 / S1: is pre-built code allowed at the finals ([[Open Questions]]). S2, S3 and S4 are confirmed (2026-12-04).
- [ ] Record the 1–2 minute pitch video and get a shareable link.
- [ ] Re-check the official site for changed dates or rules before submitting.
