---
type: integration
status: locked
owner: AI
updated: 2026-12-07
tags: [integration]
---

# Integration - Speech-to-Text

> **Status: locked (2026-12-06, wave 5 grilling sitting, [[Decision Log]]).** Owner decisions are recorded below; questions only a teammate or an outsider can answer were moved out under the lock rule in [[Conventions]] §4. Change it only through that section's change process.

## 1. Snapshot

- **Need:** Speech-to-text, Indian languages ([[Research Report#7a. Requirements coverage (Prescribed mode)|R20]])
- **Free primary option:** IndicConformer on CPU in the FastAPI AI worker ([[Decision Log]] 2026-12-04)
- **Fallback:** faster-whisper on CPU. Sarvam is **not used in v1**: [[R20 Borrower Note Capture|R20]]-BR5 sends no audio outside (decided 2026-12-07)
- **Catch:** Gated Hugging Face model; CPU speed not measured (`OQ-02`)
- **Evidence:** [[Research Report#^src-56|56]]–[[Research Report#^src-58|58]] · [[Sources#^src-199|199]] · [[Sources#^src-202|202]]
- **Used by:** [[R20 Borrower Note Capture|R20]] · [[R19 Sentiment View|R19]] (transcripts feed sentiment)

## 2. What we need from it

- Turn an agent's recorded borrower note (Hindi, Marathi, English) into text with a language tag, in the background after upload ([[R20 Borrower Note Capture|R20]]).
- Run on a dev-laptop CPU, no GPU ([[Decision Log]] 2026-12-04).
- A measured word error rate on our own consented clips, to report honestly.

## 3. Chosen provider and why

**AI4Bharat IndicConformer 600M multilingual** ([[Decision Log]] 2026-12-04).

- MIT licence; 22 Indian languages including Hindi (`hi`) and Marathi (`mr`); 600M parameters; hybrid CTC + RNNT decoder [[Research Report#^src-56|56]].
- One listed result: Hindi WER 13.2 on the Vaani benchmark [[Research Report#^src-56|56]].
- The model card now says AI4Bharat recommends **Indic-Transcribe** (25 languages, better quality) at `bodhan-ai/indic-transcribe-core` [[Research Report#^src-56|56]]. Not evaluated in v1 (decided 2026-12-06).
- IndicConformer does not list English; English notes use faster-whisper `small` int8 ([[R20 Borrower Note Capture|R20]]-BR1).

## 4. Limits, quotas and cost

| Item | Value | Source |
|---|---|---|
| IndicConformer cost | ₹0; runs on our CPU | [[Research Report#^src-56\|56]] |
| IndicConformer CPU speed and RAM | **Not published**; to measure (`OQ-02`) | — |
| faster-whisper `small`, int8, CPU | 13 min of audio in 1 min 42 s, 1,477 MB RAM (i7-12700K, 8 threads, beam 5) | [[Research Report#^src-57\|57]] |
| faster-whisper large models on CPU | No published CPU figure | [[Research Report#^src-57\|57]] |
| Sarvam speech-to-text | ₹0.49/min pay as you go; ₹100 free credit on sign-up (≈ 204 min, our arithmetic); credits do not expire | [[Sources#^src-202\|202]] |
| Vosk (on-phone, offline) | Hindi, Gujarati, Telugu, Indian English only (no Marathi) | [[Research Report#^src-58\|58]] |

## 5. Account, keys and setup steps

_Steps only. Never put a key or password in the vault._

1. Log in to Hugging Face and accept the model's access conditions (the repo is gated) [[Research Report#^src-56|56]]. Use a read token on the AI worker only.
2. Install per the model card: `transformers`, `torchaudio`, `onnxruntime`, `onnx` (the card's line also installs `onnxruntime-gpu`, which a CPU-only laptop should skip; to verify) [[Research Report#^src-56|56]].
3. Load with `AutoModel.from_pretrained("ai4bharat/indic-conformer-600m-multilingual", trust_remote_code=True)` [[Research Report#^src-56|56]].
4. Alternative route: the GitHub repo distributes `.nemo` weights and needs AI4Bharat's NeMo fork [[Sources#^src-199|199]]. Heavier; not proposed.

## 6. Requests and responses we rely on

- Input: mono audio resampled to **16,000 Hz**; call `model(wav, "<lang>", "ctc")` or `model(wav, "<lang>", "rnnt")` [[Research Report#^src-56|56]].
- The language code must be passed in, so the agent picks the note's language before recording ([[R20 Borrower Note Capture|R20]]-BR2).
- Output: transcript text. Our own record stores text, language, decoder, model version and timestamp ([[R20 Borrower Note Capture|R20]]).

## 7. Failure modes and fallback

| Failure | Handling |
|---|---|
| Too slow on a laptop CPU | Switch decoder to CTC; or faster-whisper `small` int8 [[Research Report#^src-57\|57]] |
| Gated access refused or revoked | faster-whisper (MIT, not gated) [[Research Report#^src-57\|57]] |
| English note | faster-whisper `small` int8 ([[R20 Borrower Note Capture\|R20]]-BR1) |
| Poor accuracy on noisy field audio | Report measured WER; agent can edit the transcript |
| Sarvam used (not in v1, R20-BR5) | Audio leaves our systems: disclose, and only for consented team recordings ([[R16 Security and Privacy\|R16]]) |

## 8. Licence and permission

_The event's terms require permission for third-party APIs and datasets ([[Rules]], T&C 06)._

- IndicConformer: MIT, but gated: we must accept AI4Bharat's access conditions [[Research Report#^src-56|56]][[Sources#^src-199|199]]. Read the conditions before accepting.
- faster-whisper: MIT [[Research Report#^src-57|57]].
- Test recordings: team, friends and family only, with consent ([[Research Report#7a. Requirements coverage (Prescribed mode)|Research Report R20 row]]).

## 9. Open questions

- [x] `OQ-02` CPU benchmark: **team task** in [[Build Plan]] §3 (ten 30–60 s clips per language on each laptop; IndicConformer CTC and RNNT, faster-whisper `small` int8; seconds per audio-minute, peak RAM, WER). `OQ-02` stays open until it runs.
- [x] `OQ-02` trustworthy int8/ONNX build: part of the same benchmark task.
- [x] Indic-Transcribe: not evaluated in v1 (decided 2026-12-06).
- [x] English: faster-whisper `small` int8 ([[R20 Borrower Note Capture|R20]]-BR1).
- [x] Choosing the language: the agent picks it ([[R20 Borrower Note Capture|R20]]-BR2).

## Sources

- [[Research Report#5. Data and APIs|Research Report §5]]
- [[03 Data and APIs]]
- [[Research Report#^src-56|56]]–[[Research Report#^src-58|58]] · [[Sources#^src-199|199]] · [[Sources#^src-202|202]]
