---
type: concept
tags: [api, rest, google-cloud, ai]
created: 2026-11-09
updated: 2026-11-09
status: growing
---

# Calling AI APIs over REST

> Every Google AI service follows one recipe: write a JSON request, `POST` it to an endpoint with `curl`, and read the JSON response. The body says *how* and *what*, and the URL says *which* service or model.

## The problem
Speech, translation, vision and Gemini are four different AI models. Do I need four different ways to use them?

## The root cause
No. They are all **REST endpoints**: an HTTPS URL that takes JSON and returns JSON. Once that pattern is clear, every lab looks the same.

## The idea
**One recipe:**
1. Write `request.json`.
2. `curl -X POST -H "Content-Type: application/json" -d @request.json "<endpoint>?key=$API_KEY"` (or with a Bearer token)
3. Save `response.json`, then inspect the field you need.

**The body usually has two halves:**
- `config`: *how* to work (encoding, `languageCode` like `en-US` in BCP-47 format, channel count)
- the input: *what* to work on (text, `audio.uri`, `image.source`, or a `gs://` pointer, so you don't upload the bytes yourself)

**One endpoint, many features.** Vision always uses `images:annotate`. Changing `features[].type` from `TEXT_DETECTION` to `LANDMARK_DETECTION` is the only difference, the same file with one word changed.

**Binary inside JSON → Base64.** JSON is text, and raw audio bytes would break it. Base64 turns every 3 bytes into 4 safe characters. Text-to-Speech returns audio this way, and you decode it back to `.mp3`.

**Synchronous vs streaming.** `speech:recognize` and `generate_content` wait and return one answer (good for short audio, about 1 minute or less). `generate_content_stream` returns chunks you loop over.

**Gemini is the same pattern.** The URL names project → location → model → `:generateContent`, and the body is a list of `contents` with a `role` and `parts`. The Python SDK builds exactly this JSON.

**The trap:** the file header must agree with `config`. A stereo WAV without `"audioChannelCount": 2` fails.

## Where it shows up
- Lab 03: Text-to-Speech, Speech-to-Text, Translation
- Lab 05: Vision OCR and landmarks
- Lab 09: Speech in English and Spanish
- Lab 10: Gemini generateContent
- Scrimba: URLs and REST, the same idea from the JavaScript side

## Related
[[API Keys vs IAM Identities]] · [[Function Calling]] · [[Cloud Storage Buckets]]

## Where I learned this
[[Google Cloud Labs]] · [[Scrimba Full Stack]], APIs and Async JS
