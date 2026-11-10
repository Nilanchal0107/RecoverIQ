---
type: framework
created: 2026-11-09
status: draft
tags: [framework, judging, qna]
derived-from: ["[[Inside The Judge's Head]]", "[[Decoding The Panel]]", "[[Champion Checklists]]"]
---

# Judge Lens

**Why:** judges score against a rubric under time pressure, after dozens of similar pitches. They default to sceptical, and since AI tools became common they dig past "does it work" to "do you understand what you built". Knowing what they score and how they question lets the research pre-answer it.

## 1. Which rubric? (precedence)

1. **The event's published criteria and weights** (from `Brief.md`). Always used if they exist.
2. Published criteria without weights → assume equal weights, and say so.
3. Nothing published → use the fallback below, and state in the report that it is a fallback.

The sources disagree with each other: one gives 6 criteria, another 5 criteria at 20% each, another adds 3 SIH factors. None is authoritative. The fallback below merges them.

## 2. Fallback rubric

| Criterion | Weak signal | Strong signal |
|---|---|---|
| **Problem understanding** | A generic, template problem line | A specific, lived detail only research could produce, with a source |
| **Solution alignment** | Solves a comfortable version of the problem | Directly hits the stated problem and its root cause; covers every must requirement |
| **Technical execution** | Works only on the happy path; the team can't explain the architecture | The team names what breaks and how it's handled; any member explains any part from memory |
| **Innovation** | "X but with AI" | Names the existing approach and the one real difference that matters |
| **Impact and feasibility** | Huge, vague numbers | A small, specific, sourced number; a credible deployment path |
| **Presentation and UX** | One speaker; a confusing UI defended with "we'll polish it later" | A clear golden-path demo; honest about who tested it and what confused them |

**Event-type extras:**
- **SIH / government:** prototype *completion* over polish (real vs mocked stated openly), life after the hackathon, roadmap clarity (the specific next step, not a 5-year vision).
- **Sponsor track:** depth of use of the sponsor's product ([[Sponsor Mapping]]).
- **Online / async:** the demo video and README are the pitch.

## 3. Panel archetypes and what they ask

| Archetype | Cares about | Typical questions |
|---|---|---|
| **Technical** | Internals, failure modes, ownership | "Walk me through what happens when the user hits submit." · "What breaks at 10× load?" · "Why this stack over the obvious alternative?" · "Remove your AI API key: what still works?" · "What did the AI get wrong that you fixed?" |
| **Business** | Customer, money, moat | "Who exactly is your first paying customer?" · "How does this make money, in one sentence?" · "What stops a bigger company copying this in a month?" · "Why now?" |
| **Design / user** | Real usability | "What confuses a first-time user?" · "Why use this over the manual way?" · "Who outside your team has used it?" · "Could someone with low digital literacy use it?" |
| **Domain expert** | Field realism | "Which regulation or standard governs this?" · "Which constraint do outsiders get wrong?" · "Why haven't people in this field solved it already?" |
| **Wildcard** | Motivation, honesty | "Why this problem?" · "What's your single point of failure?" · "If this failed, what would you build next?" |
| **Sponsor judge** | Their product, their customers | "Why our API and not a competitor's?" · "Would our customers actually use this?" |

## 4. Q&A prep output (part of the research report)

For the recommended idea, prepare:
- **2 questions per archetype** present on this event's panel (default: Technical, Business, Domain; add Sponsor if a track is targeted), each with a **specific** draft answer and the likely follow-up.
- **The weakest point**, and how to name it before a judge finds it.
- **"What we didn't build and why"** and **"the next 30 days"**: asked at almost every event.
- **Strongest number or fact to lead with.** The first concrete claim anchors the judge, and a strong opening colours everything after it (the halo effect).

Draft answers use only verified facts from the report, or are clearly marked as needing the team's input (for example "who on your team built X").

## Changes from source
- Added a rubric precedence rule, so playbook criteria are fallbacks only.
- Merged the conflicting 6-criteria and 5-criteria rubrics into one fallback table.
- Added the sponsor-judge archetype and event-type extras.
- Delivery coaching (posture, interruptions, voice) is left to a future pitch skill.
