---
type: integration
status: stub
owner: 
updated: 2026-11-13
tags: [integration]
---

# Integration - Speech-to-Text

> **Status: stub.** Snapshot copied on 2026-11-13 from [[Research Report#5. Data and APIs|Research Report §5]]. Providers named here are candidates until this note is `locked`. Detail is in [[03 Data and APIs]].

## 1. Snapshot

- **Need:** Speech-to-text, Indian languages ([[Research Report#7a. Requirements coverage (Prescribed mode)|R20]])
- **Free primary option:** IndicConformer on CPU in the FastAPI AI worker ([[Decision Log]] 2026-12-04)
- **Fallback:** faster-whisper on CPU; Sarvam credits (data leaves the device, disclose)
- **Catch:** Gated Hugging Face model; VRAM fit ⚠ estimate
- **Evidence:** [[Research Report#^src-56|56]]–[[Research Report#^src-59|59]]
- **Used by:** [[R20 Borrower Note Capture|R20]]

## 2. What we need from it

_To research._

## 3. Chosen provider and why

_To research._

## 4. Limits, quotas and cost

_To research._

## 5. Account, keys and setup steps

_Steps only. Never put a key or password in the vault._

_To research._

## 6. Requests and responses we rely on

_Exact fields, copied from the provider's documentation with a link._

_To research._

## 7. Failure modes and fallback

_To research._

## 8. Licence and permission

_The event's terms require permission for third-party APIs and datasets ([[Rules]], T&C 06)._

_To research._

## 9. Open questions

- [ ] _To research._

## Sources

- [[Research Report#5. Data and APIs|Research Report §5]]
- [[03 Data and APIs]]
