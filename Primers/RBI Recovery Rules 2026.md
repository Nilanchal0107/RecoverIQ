---
type: concept
tags: [fintech, regulation, india, collections]
created: 2026-11-09
updated: 2026-11-09
source: https://www.rbi.org.in/scripts/NotificationUser.aspx?Id=13672
status: seed
---

# RBI Recovery Rules 2026

> On 6 Aug 2026 the RBI issued one set of conduct rules for loan recovery and recovery agents, covering banks, NBFCs and other lenders. **They take effect on 1 Jan 2027.**

## The problem
Coercive recovery led to deaths, harassment and public backlash. Examples: Hazaribagh, 2022, after which Mahindra Finance was barred from using third-party agents; the microfinance stress of 2024–25. Each type of lender had its own patchy rules.

## The root cause
Agents are paid on recovery, and the lender can't see what an agent actually does in the field. With nobody watching, aggressive behaviour pays off.

## The idea
Make conduct rules uniform and **provable**. Quotes are from the NBFC version (RBI/2026-27/230). The bank version (RBI/2026-27/223) mirrors it with paragraphs numbered 454x.

| Para | Rule | What software must do |
|---|---|---|
| 100Y(4) | "contact / visit the borrower / guarantor only between 08:00 hours and 19:00 hours" (unless the borrower asks otherwise) | Block contact outside the window; record borrower-requested exceptions |
| 100P | Recovery calls recorded; borrower told; "preserved for a period of six months" (longer if the case is in court); time and number of calls documented | Recording + consent prompt + retention timer + call counter |
| 100L | Agency details sent "at least one day prior to the first visit" | Auto-send the notice; block the visit until 24 h have passed |
| 100I | Only IIBF-certified agents (existing agents get 1 year) | Allocation refuses uncertified agents |
| 100Y(9) | "promptly give proper acknowledgement / receipt" | Instant receipt on every payment |
| 100Y(1), 100Z | Contact only the borrower or guarantor; no harsh methods (including out-of-hours calls or messages) | Contact rules engine, frequency caps |
| 100AA | Grievance mechanism; grievance officer's details on recovery communications | Footer on every nudge |

**Not in the final text** (checked 2026-11-09): any GPS or geo-tagging requirement, and any pause on recovery while a grievance is pending. Geo-tagged visits are still a good idea, because they prove where the agent was.

Related rules:
- **Digital Lending Directions 2025:** payments go "directly in the RE's bank account" (RE = regulated entity, the lender), never through a pool account; borrower data stays on servers in India.
- **Fair Practices Code:** communicate in the borrower's language.
- **Microfinance:** contact hours are 9 am–6 pm under the 2025 RBC Directions (⚠ whether the 2026 rules change this is unconfirmed).

Analogy: a referee's whistle built into the ball. A foul simply can't happen, instead of being punished afterwards.

## Where it shows up
- [[Loan Collections in India]] · Quasar RecoverIQ requirements R8, R15, R16

## Related
[[Promise to Pay]] · [[Idempotency and Webhooks]]

## Where I learned this
- RBI notification RBI/2026-27/230: https://www.rbi.org.in/scripts/NotificationUser.aspx?Id=13672
- RBI press release: https://www.rbi.org.in/scripts/BS_PressReleaseDisplay.aspx?prid=63305
- [[01 Domain and Regulation|Domain and regulation research notes]]
