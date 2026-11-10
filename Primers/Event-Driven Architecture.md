---
type: concept
tags: [architecture, google-cloud, serverless]
created: 2026-11-09
updated: 2026-11-09
status: seed
---

# Event-Driven Architecture

> Nobody calls the code by hand. Something *happens* (a file is uploaded), an event is sent, and a function wakes up to react.

## The problem
Every uploaded photo needs a thumbnail. Polling the bucket every second wastes work, and doing it by hand doesn't scale.

## The root cause
The work should start **when** something happens, but the code has no way to know when that is unless something tells it.

## The idea
```
upload photo ──"object finalized" event──▶ Eventarc ──CloudEvent──▶ Cloud Run function
                                                         ├─ save name_64x64_thumbnail.jpg to the bucket
                                                         └─ publish the file name to a Pub/Sub topic
```
- **Eventarc** delivers events to the function. **Pub/Sub** is a topic other services can listen to.
- **The loop guard:** saving the thumbnail is *also* an upload, so it fires the function again. The code checks "already a thumbnail?" and stops. Without it you get thumbnails of thumbnails forever. That's the same job as a base case in [[Recursion]].
- **The entry point** is the name the platform looks up when an event arrives. Leave it blank and the deploy fails with "function not found".
- Google's robot service accounts pass the event along and need roles. See [[IAM and Service Accounts]].

## Where it shows up
- Lab 08: Store, Process and Manage Data
- Lab 07: Gemini Enterprise: "streaming" sync for data that changes all the time

## Related
[[Cloud Storage Buckets]] · [[Recursion]] · [[Monolith vs Microservices]] · [[Idempotency and Webhooks]] (payment webhooks are events too, and the same "don't do it twice" guard applies)

## Where I learned this
[[Google Cloud Labs]], Lab 08
