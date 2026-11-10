---
type: framework
created: 2026-11-09
status: draft
tags: [framework, red-team, stress-test]
derived-from: ["[[The A.I. Stress Test]]"]
---

# Stress Tests

**Why:** the first real challenge an idea faces shouldn't be a judge, live, with no time to fix it. The AI deliberately attacks the plan first. This works best when the attacker is **not the same pass that built the plan** (`/stress-test` runs as a separate sub-agent), so it doesn't grade its own homework.

**Rule 0 applies:** the stress test may find that the owner's chosen idea or a locked requirement is weak. It reports this with evidence and suggested fixes. It never swaps the idea or drops a requirement itself.

## The 6 tests

Each test produces: **weakness → severity (High/Med/Low) → evidence → fix**. Be specific about *how* something fails, not "it might break".

| # | Test | Attack questions |
|---|---|---|
| 1 | **Problem fit** | How painful is this, from 1 to 10, for the named user, with a concrete scenario? Is the current workaround already good enough? Is this a real pain or a problem invented to justify the tech? Is it really 3 problems bundled together? What are the top 3 "this doesn't need solving" objections? |
| 2 | **Technical feasibility** | Which components are risky, depend on third parties, or are new to this team? What is the failure mode of each (timeout, rate limit, auth, environment mismatch)? What can't be *finished and tested* (not just built) in the time? Which single live moment is riskiest, and what is its fallback? |
| 3 | **Scale and cost** | At 10, 10k and 100k users, what breaks first, and at roughly what count? What is the cost per 1,000 users (AI API calls, storage, hosting), with reasoning? Does revenue or funding per user cover it? What cheaper architecture exists? |
| 4 | **User adoption** | As the exact persona: what confuses them in the first 5 minutes? What do they switch from, and is this *better* or just *different*? Where do they drop off after day 1? Why would they come back on day 2? |
| 5 | **Edge cases and data** | Empty, malformed, huge, non-English or special-character input? Double-submit, refresh mid-process, offline, two tabs? Which clean-data assumption breaks first? Which edge case is a curious judge most likely to try live? |
| 6 | **Judge Q&A** | Run the [[Judge Lens]] archetypes against the pitch. Flag vague answers, contradictions and the answer most likely to lose points. |

## Quick checks (always run)
- **Ethics and privacy:** personal data, consent, bias, harm if wrong. For regulated domains (health, finance, children), name the governing rule.
- **Moat:** what stops a big player copying this in a week?
- **Monetisation / sustainability:** who pays, how much, and why instead of a free alternative? Or who funds it, if it's social or government.
- **Instant rejection:** if a judge dismissed it in 10 seconds, why?
- **Explain simply:** one sentence to a non-technical person. Too hard to say means the idea is too complicated.
- **Devil's advocate:** the strongest case for *not* building this.
- **Rules compliance:** does anything violate the event's rules (pre-built code, banned APIs, data restrictions)?

## Output shape

```markdown
## Stress test
| # | Weakness | Severity | Evidence | Fix | Fix cost |
|---|---|---|---|---|---|
Survives? 🟢 / 🟡 (fixable, listed) / 🔴 (structural; owner decision needed)
Top 3 judge questions this exposed → carried into Judge Lens prep.
```

## Changes from source
- The 6 tests are kept as question sets for the AI to run itself, not prompts to paste into ChatGPT.
- Added: the separate-agent rule, the rule-0 guardrail, the rules-compliance check, and severity + fix-cost per finding.
- Dropped the "which tool for which test" table, since the brain runs all tests itself with search.
