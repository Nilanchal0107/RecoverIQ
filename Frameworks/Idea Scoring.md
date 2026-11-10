---
type: framework
created: 2026-11-09
status: draft
tags: [framework, ideation, scoring]
derived-from: ["[[The Prototype Playbook]] Phase 2", "[[Playbook - Universal Edition]] 5 pillars", "[[Problem Statement Analysis Toolkit]] SWOT + Go/No-Go"]
---

# Idea Scoring

**Why:** the first idea that sounds impressive anchors the team, and the simplest high-impact idea gets missed. Generating wide, then cutting hard against *this event's* rubric, fixes both. But ideation must only happen in the space the event left open ([[CLAUDE]] rule 7).

## 1. What gets ideated depends on scope mode (from `Brief.md`)

| Mode | Generate | Never touch |
|---|---|---|
| **Open** | ~15 problem + solution ideas across the theme | — |
| **Guided** | ~15 solution approaches to the given problem | The problem itself |
| **Prescribed** | (a) 2–3 implementation options per locked requirement, (b) 5–10 differentiators to add on top | Locked requirements: never cut, merge or replace |
| **Owner already chose an idea** | Only refinements and differentiators | The owner's idea (rule 0). Disagree with reasons if needed, but ask before changing |

Range from simple to ambitious. Include at least one "boring but solid" option and one that uses the main sponsor's product as its core.

## 2. First cut: impact × effort

Rate each idea High/Med/Low on impact and effort. Cut every Low-impact idea, however easy. Challenge every High-effort rating: is it really high once the assumptions are removed?

## 3. Score the top 4–6

Score each criterion 1–5. Weights come from the event's rubric in `Brief.md`. Criteria the rubric doesn't cover use the default weight.

| Criterion | Question | Default weight |
|---|---|---|
| Rubric fit | How well does it hit each published judging criterion? | from rubric |
| Problem fit | Does it hit the root cause found in [[PS Decoding]], not a symptom? | 3 |
| Novelty | Different from existing products *and* from what other teams will build? | 3 |
| Impact | Real users, measurable change, evidence that the pain exists? | 3 |
| Feasibility | Buildable in the time with *this* team (from Brief A5)? | 3 |
| Data availability | Real data/API available, or a credible synthetic fallback? | 2 |
| Sponsor fit | Core / meaningful use of a target sponsor ([[Sponsor Mapping]])? | 2 (raise it if the owner targets a sponsor prize) |
| Demo-ability | Can the value be *seen* in 30 seconds of demo? | 2 |
| Defensibility | Can the team explain and defend every part under Q&A? | 2 |

**Weighted score** = Σ(score × weight) ÷ Σ(weights), giving a number out of 5.

## 4. The "obvious idea" check

For the top 3, ask: *what will most teams build for this problem statement?*
- Use past hackathon projects ([[Research Sources]]) and common patterns: chatbot wrapper, dashboard, "Uber for X", generic LLM summariser.
- If our pick is the obvious idea, it needs a sharp differentiator, or it drops a rank.

## 5. Tie-breakers (in order)
1. The owner's stated goal (Brief B5)
2. Higher feasibility
3. Stronger demo moment
4. Stronger sponsor fit

## 6. Go/No-Go gate for the top pick

All six must be true, or the gap is named in the report:
1. **Clarity:** explainable in one sentence, and every team member would say it the same way.
2. **AI split:** we know what AI builds fast and what needs our judgement.
3. **Positioning:** 2–3 named alternatives, and a one-sentence edge over each.
4. **Resources:** data and APIs are reachable, with a backup if not.
5. **Judge readiness:** the 3 hardest questions and the weakest point are known ([[Stress Tests]]).
6. **Locked requirements:** all must-haves are covered (Prescribed / mixed modes).

Verdict: 🟢 Go · 🟡 Go with named risks · 🔴 Rethink, plus the single biggest reason.

## Output shape
A table with all ideas and their impact/effort; a scoring table for the top 4–6 with weights shown; the obvious-idea check; the recommended pick and runner-up, with reasons. The final choice belongs to the owner.

## Changes from source
- Added scope-mode gating, the owner-choice row, sponsor fit, data availability, demo-ability and the obvious-idea check.
- Weights come from the event's rubric instead of fixed pillars.
- The SWOT is replaced by the scoring table plus Go/No-Go. They cover the same ground, and the table is more comparable across ideas.
