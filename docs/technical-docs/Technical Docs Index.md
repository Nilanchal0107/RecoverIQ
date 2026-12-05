---
type: index
status: stub
updated: 2026-12-02
tags: [index, technical]
---

# Technical Docs Index

All of these documents are stubs: headings and guidance only, nothing written yet. This note is the plan for the folder: what each document is, why it is needed to build without guessing, and which research it is written from. A document is started only when the research feeding it is `locked` (see [[Conventions]]).

The four briefs in `build-pack` are drafts from the first research pass. They are starting material, not specifications.

**How we get the inputs locked:** [[Technical Research Plan]].

## Planned documents

| # | Document | What it settles | Written from | Draft to start from |
|---|---|---|---|---|
| 1 | [[PRD\|PRD]] | Features, priorities and acceptance criteria for each requirement | [[Requirements Index]] · [[Customers Index]] · [[Feature Catalogue]] | [[01 Product Brief]] |
| 2 | [[User Flows and Screen Inventory\|User flows and screen inventory]] | Which screens exist, who sees each, how users move between them | [[Customers Index]] · requirement notes, sections 2 and 5 | [[02 UX Brief]] |
| 3 | [[Wireframes\|Wireframes]] | What is on each screen | Document 2 | [[02 UX Brief]] |
| 4 | [[Design System\|Design system]] | Colours, type and components, so all screens match | Document 3 | |
| 5 | [[Architecture\|Architecture (TRD) and decision records]] | Services, stack, deployment, and the reason for each choice | [[Decision Log]] · [[Integrations Index]] | [[03 Technical Brief]] |
| 6 | [[Data Model and Data Dictionary\|Data model and data dictionary]] | Every entity and field, with type, meaning and who may see it | Requirement notes, sections 2 and 3 | [[04 API & Data Brief]] |
| 7 | [[State Machines\|State machines]] | The lifecycle of a case, a payment and a promise to pay | Requirement notes, section 4 | |
| 8 | [[Business Rules Catalogue\|Business rules catalogue]] | Scoring formula, allocation steps, caps, thresholds, with exact values | Requirement notes, section 3 · [[Compliance Rules Register]] | |
| 9 | [[Permissions Matrix\|Permissions matrix]] | Each role against each action, and which fields are masked | [[R17 Role Permissions]] · [[R16 Security and Privacy]] | |
| 10 | [[API Contracts\|API contracts (OpenAPI)]] | Exact requests, responses and errors | Documents 6, 7 and 9 | [[04 API & Data Brief]] |
| 11 | [[Event Catalogue\|Event catalogue]] | Events the system emits and what reacts to each | Document 7 | |
| 12 | [[Offline Sync Spec\|Offline sync spec]] | What is cached, how the queue behaves, how conflicts resolve | [[R07 Offline Capability]] · [[Integration - Offline Sync]] | |
| 13 | [[Integration Specs\|Integration specs]] | Setup, calls and fallbacks for each outside service | [[Integrations Index]] | [[04 API & Data Brief]] |
| 14 | [[Non-Functional Requirements\|Non-functional requirements]] | Performance, security, retention and scale targets | [[R16 Security and Privacy]] · [[R22 Mobile-First Auditable Scalable]] | [[03 Technical Brief]] |
| 15 | [[Test Plan\|Test plan]] | How each requirement's acceptance criteria are checked | Requirement notes, section 10 | |
| 16 | [[Seed Data Spec\|Seed data spec]] | The synthetic dataset the demo needs | [[Integration - Seed Data]] | [[04 API & Data Brief]] |
| 17 | [[Demo Script\|Demo script]] | The steps shown to judges and what must be live | [[Pitch Index]] · [[R23 Prototype and Pilot-to-Scale]] | [[02 UX Brief]] |
| 18 | [[Traceability Matrix\|Traceability matrix]] | Requirement → feature → screen → API → entity → test | All of the above | |
| 19 | [[Build Plan\|Build plan]] | Task order, owners and dates | Document 1 · [[Open Questions]] (S3) | [[03 Technical Brief]] |

Documents 7, 8 and 9 are the ones most often skipped, and the ones whose absence causes the most guessing during coding.

## Folders

- `01-product`: documents 1 and 18
- `02-ux`: documents 2 to 4
- `03-architecture`: documents 5, 11, 12 and 14
- `04-data-and-rules`: documents 6 to 9 and 16
- `05-api-and-integrations`: documents 10 and 13
- `06-quality-and-delivery`: documents 15, 17 and 19
