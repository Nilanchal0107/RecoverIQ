---
type: integration
status: researching
owner: AI
updated: 2026-12-05
tags: [integration]
---

# Integration - Sentiment Model

> **Status: researching.** Wave 1 research of 2026-12-05 ([[Technical Research Plan]]). Facts below are sourced; anything marked **Proposal** waits for the owner. Not a specification until `locked`.

## 1. Snapshot

- **Need:** Sentiment ([[Research Report#7a. Requirements coverage (Prescribed mode)|R19]])
- **Free primary option:** Cardiff NLP XLM-RoBERTa sentiment on CPU, nightly batch → aggregated by person, city, state ([[Decision Log]] 2026-12-04)
- **Fallback:** Keyword rules; fine-tuned MuRIL later
- **Catch:** Model licence not stated on the card; Marathi not in its sentiment training; accuracy on code-mixed text must be shown honestly
- **Evidence:** [[Research Report#^src-60|60]] · [[Sources#^src-200|200]][[Sources#^src-201|201]]
- **Used by:** [[R19 Sentiment View|R19]]

## 2. What we need from it

- A negative / neutral / positive label with a score for each borrower signal: note transcripts and typed notes ([[Integration - Speech-to-Text]]), nudge replies ([[Assumptions#AS3 Sentiment source|AS3]]).
- Runs on a laptop CPU in a nightly batch ([[Decision Log]] 2026-12-04).
- Hindi, Marathi, English and Hinglish text.

## 3. Chosen provider and why

Two Cardiff NLP checkpoints exist; the [[Decision Log]] names the family, not the checkpoint.

| | `twitter-xlm-roberta-base-sentiment` | `twitter-xlm-roberta-base-sentiment-multilingual` |
|---|---|---|
| Sentiment training languages | Ar, En, Fr, De, **Hi**, It, Sp, Pt [[Sources#^src-200\|200]] | Not listed on the card [[Sources#^src-201\|201]] |
| Reported accuracy | None on the card [[Sources#^src-200\|200]] | Test F1 micro 0.6931, macro 0.6926 [[Sources#^src-201\|201]] |
| Labels | Positive, Neutral, Negative [[Sources#^src-200\|200]] | Not listed |
| Licence | **Not stated** on the card [[Sources#^src-200\|200]] | Not stated [[Sources#^src-201\|201]] |
| Usage | `transformers` `pipeline("sentiment-analysis", …)` [[Sources#^src-200\|200]] | `tweetnlp.Classifier(…)` [[Sources#^src-201\|201]] |

**Proposal (owner to confirm):** `twitter-xlm-roberta-base-sentiment`, because Hindi is in its training set and it loads with plain `transformers`. Marathi is zero-shot either way.

MuRIL (Apache-2.0; 17 Indian languages incl. Marathi, trained on transliterated text too) [[Research Report#^src-60|60]] is a base model with no sentiment head: it needs labelled data to fine-tune, so it stays a later option.

## 4. Limits, quotas and cost

| Item | Value | Source |
|---|---|---|
| Cost | ₹0; runs on our CPU | [[Sources#^src-200\|200]] |
| CPU speed | Not published; batch job, so measure with the STT benchmark (`OQ-02`) | — |
| Marathi | Not a training language of either checkpoint; zero-shot | [[Sources#^src-200\|200]] |
| MuRIL Marathi (for comparison) | XTREME zero-shot PANX F1 74.63 (named entities, not sentiment) | [[Research Report#^src-60\|60]] |

## 5. Account, keys and setup steps

_Steps only. Never put a key or password in the vault._

1. `pip install transformers` (and `torch` CPU build) on the AI worker.
2. Load `pipeline("sentiment-analysis", model="cardiffnlp/twitter-xlm-roberta-base-sentiment")` [[Sources#^src-200|200]]. The repo is public; no token needed.
3. Pin the model revision so results are reproducible.

## 6. Requests and responses we rely on

- Input: a text string.
- Output: `[{ "label": "Positive" | "Neutral" | "Negative", "score": float }]` [[Sources#^src-200|200]]. The full example applies softmax over logits to get all three scores.
- Our stored result: label, score, model name and revision, timestamp, source signal ID (data model in wave 2).

## 7. Failure modes and fallback

| Failure | Handling |
|---|---|
| Wrong on Marathi or code-mixed text | Measure on a small labelled set and show the number; agent/manager can see the driving text ([[R19 Sentiment View\|R19]]) |
| Licence turns out to forbid our use | Keyword rules fallback ([[Decision Log]] 2026-12-04) |
| Batch job too slow | Run only on new signals since the last run |

## 8. Licence and permission

_The event's terms require permission for third-party APIs and datasets ([[Rules]], T&C 06)._

- Cardiff checkpoints: licence **not stated** on either model card [[Sources#^src-200|200]][[Sources#^src-201|201]]. Must be resolved before use.
- MuRIL: Apache-2.0 [[Research Report#^src-60|60]].

## 9. Open questions

- [ ] Licence of `cardiffnlp/twitter-xlm-roberta-base-sentiment`: check the repo's files and the paper (arXiv 2104.12250); the base XLM-R licence is a separate question.
- [ ] Owner: which checkpoint (Proposal above).
- [ ] Build a small labelled test set (Hindi, Marathi, English, Hinglish; team-written, labelled synthetic) to report accuracy honestly.
- [ ] CPU time per 1,000 notes (with `OQ-02`).

## Sources

- [[Research Report#5. Data and APIs|Research Report §5]]
- [[03 Data and APIs]]
- [[Research Report#^src-60|60]] · [[Sources#^src-200|200]] · [[Sources#^src-201|201]]
