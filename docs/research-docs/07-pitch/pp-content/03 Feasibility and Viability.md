---
type: pitch-slide
slide: 3
status: draft
owner:
updated: 2026-12-04
tags: [pitch, deck, slide]
---

# 03 Feasibility and Viability

Template asks: (a) technical, economic and operational feasibility, (b) challenges, risks and limitations, (c) resources needed and how challenges are handled.

## Slide headline

**Built on a ₹0 budget, every live dependency has a fallback, and we say plainly what is simulated.**

## On the slide

### Three feasibility columns

| Technical | Economic | Operational |
|---|---|---|
| All 23 required features mapped to a concrete build; nothing cut ([[Research Report#7a. Requirements coverage (Prescribed mode)\|RR §7a]]) | ₹0 build: open-source stack and free tiers only ([[Decision Log]]) | Starts from a CSV export; no core-banking integration needed on day 1 (R1) |
| Proven pieces: Razorpay test mode needs no KYC [[Research Report#^src-44\|44]]; IndicConformer covers 22 Indian languages [[Research Report#^src-56\|56]]; Azure for Students gives credits with no card needed, enough for one small VM | AI runs on our own open models, so there is no per-call AI bill ([[Research Report#9. Business and impact case\|RR §9]]) | One branch can go live with one Docker Compose stack ([[Research Report#9. Business and impact case\|RR §9]] phase 0) |
| One Python codebase (FastAPI) for API and AI: the stack the team knows best ([[Decision Log]] 2026-12-04) | Production running cost per small lender: one small server plus messaging at cost ([[Research Report#9. Business and impact case\|RR §9]]) | Agent UI in Hindi and Marathi; tested with 3–5 outside users ([[Research Report#7e. Build order (owner plan, everything working before Round 1)\|RR §7e]] week 6) |

### Risks and how we handle them

| Risk | Mitigation |
|---|---|
| Android apps can't record phone calls, but RBI requires recordings [[Research Report#^src-80\|80]] | Calls go through an in-app telephony bridge; agent never sees the number. Mock in the demo, lender's 1600-series provider in production (K1) |
| Agent works offline, out of reach of server checks | Rules run on the phone too; GPS time stamps; server re-checks on sync (K2) |
| WhatsApp policy prohibits debt collection [[Research Report#^src-7\|7]] | Opt-in utility reminder on a test number, per-channel switch, disclosed openly ([[Decision Log]]) |
| Real SMS needs TRAI DLT registration [[Research Report#^src-12\|12]] | Demo SMS from a team SIM to allow-listed phones; DLT listed as a production step |
| Payment webhook fails or repeats | Event ID stored once; status poller reconciles; Razorpay disables webhooks after 24 h of failures [[Research Report#^src-83\|83]] (K13) |
| AI runs on laptop CPUs, no GPU | Light models only: speech-to-text runs per note in the background, sentiment as a nightly batch; rules scorecard if the model is down (K11) |
| No real borrower data | Synthetic, labelled data; model backtested on real Home Credit instalment history [[Research Report#^src-70\|70]]; we claim mechanisms, not results (K5) |

### Limitations (one line)

No live lender pilot yet; scores, sentiment and learning-loop outcomes run on synthetic data and are labelled as such.

### Resources

4-person team: Nilanchal Jena, Jamil Khan, Mahipal Singh, Neha Bagal · dev laptops (CPU) · budget Android phones · Azure for Students VM · free tiers of Razorpay, Brevo, Meta Cloud API. ([[Decision Log]] 2026-12-04, [[Research Report#5. Data and APIs|RR §5]])

## Visual

- The three-column table as three cards with icons (gear, rupee, people).
- Risk table, 4–5 rows only if space is short. Keep the call-recording and WhatsApp rows: judges are most likely to ask about these ([[Research Report#8. Stress test|RR §8]]).

## Speaker notes

- Say the weakest point first: synthetic data and no customer yet. Raising it ourselves reads as rigour ([[Research Report#10. Judge prep|RR §10]]).
- Mention that a separate red-team review found 21 weaknesses in our own plan, and each one has a fix ([[04 Stress Test]]).

## Sources

- Stress test findings K1–K21: [[Research Report#8. Stress test|RR §8]], [[04 Stress Test]]
- Demo fallbacks: [[Research Report#7f. Demo safety|RR §7f]]
- Free tiers and their catches: [[Research Report#5. Data and APIs|RR §5]]

## Before final

- [ ] Owner decisions S2 (telephony bridge) and S4 (claim policy) shape the wording of the risk table.
- [ ] Replace "tested with 3–5 outside users" with what actually happened, or remove it.
- [ ] Check the Home Credit dataset licence before naming it ([[Research Report#8. Stress test|RR §8]] K21).
