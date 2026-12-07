---
type: technical-doc
doc: 15
status: locked
owner: AI
updated: 2026-12-07
tags: [technical]
---

# Test Plan

> **Status: locked (written by AI on 2026-12-07 from locked notes and the build-plan grilling of 2026-12-07). Locked by the owner on 2026-12-07 ([[Decision Log]]).** Rules: [[Conventions]]. The criteria's text lives in each requirement note and is not copied here; this note says how each one is run. Items marked **proposed** are tool choices no locked note makes.

**What it settles:** How each requirement's acceptance criteria are checked.

**Written from:** requirement notes §10 (§4 for R21–R24) · [[Traceability Matrix]] · [[Compliance Rules Register]] · [[Offline Sync Spec#6. Test scenarios]] · [[Seed Data Spec#4. Scripted cases]] · [[Non-Functional Requirements#6. How each is verified]] · [[Decision Log]] 2026-12-07 (build and test workflow)

## 1. Approach

### Kinds of check

Every acceptance criterion is a test, and its ID is the test ID ([[Conventions]] §5). The criterion's type ([[PRD#5. Acceptance criteria]]) says how it is proved; the **Run as** column in §2 says where.

| Run as | What it is | Tool | Who runs it, when |
|---|---|---|---|
| **API** | Automated test against the API and a real database | pytest with FastAPI's `TestClient`, on PostgreSQL + PostGIS in Docker (never SQLite: PostGIS and advisory locks behave differently) | GitHub Actions on every PR; a red run blocks the merge. The builder also runs it locally |
| **Web** | Manual check of a web screen (`W`) in Chrome | The hosted site `https://recover-iq-nine.vercel.app/` with the VM's API; local only while a ticket is being built | Builder before merging; someone who did not build it at each milestone |
| **Phone** | Manual check of the agent app (`M`) on an Android phone | The APK from the latest GitHub Release; the team's lowest-spec phone for R22-AC4 (`T-14`) | As for Web |
| **Ops** | Scripted check on the VM or the repository | `curl`, `openssl`, `psql`, a secret scanner, a load tool | Builder of the ticket that needs it; again before 21 Dec |
| **Evidence** | Not run: an artefact shown on a slide or in the demo | Screenshot, export or slide | The deck owner, before 21 Dec |

A criterion can need more than one: "API + Web" means the rule is automated **and** the screen is checked by hand. Automated tests cover business rules, money, compliance gates, state machines, duplicate webhooks and the server side of offline sync; screens and the phone are checked by hand ([[Decision Log]] 2026-12-07).

### Naming and layout

- **Automated tests:** one or more pytest functions per criterion, named `test_r01_ac2_<what>`, so a failure names its criterion. The file layout follows the repository layout (`T-13`).
- **Fixtures:** each automated test builds its own data in a fresh database; it never reads the demo database.
- **Simulated time:** time-based criteria move the lender's simulated offset ([[Data Model and Data Dictionary]] `E1.simulated_offset`), never the system clock.
- **Webhooks:** saved, correctly signed provider payloads replayed into the real handlers ([[Integration Specs]]).

### Test data

- **Manual checks** start from the seed after a reset ([[Seed Data Spec#5. Generation and reset]]) and use the scripted records `SC-01`–`SC-21` ([[Seed Data Spec#4. Scripted cases]]). All of it is synthetic and labelled.
- **Offline scenarios** `Sync T1`–`Sync T14` are the steps in [[Offline Sync Spec#6. Test scenarios]]. They are not repeated here.

### Recording results

- **Per ticket:** the builder runs every test ID the ticket lists and posts one comment on the issue, one line per ID: `R01-AC1 · PASS · <name> · 2026-12-10 · hosted` (or `local`). The PR is merged only when CI is green and every line passes.
- **Per milestone:** someone who did not build the tickets re-runs every Web, Phone and Ops check of that milestone on the hosted site, and adds one results table to §5.
- **Failures:** each one becomes a new issue labelled `bug`, citing the failed test ID. The milestone is not reached until every `bug` issue is closed.

## 2. Test cases

Columns: **Kind** is the criterion's own type (Live, Test or Slide). **Setup** names the scripted record, fixture or scenario. **Steps** say what to do and what to look at; the expected result is the criterion itself, one click away in the **Req** link.

| Test ID | Req | Kind | Run as | Setup | Steps |
|---|---|---|---|---|---|
| R01-AC1 | [[R01 Case Intake#10. Acceptance criteria\|R1]] | Live | API + Web | SC-01 | Import SC-01 twice on W15. The second batch shows 0 new cases and 0 new borrowers, every row "unchanged", and one audit event with its counts on W14 |
| R01-AC2 | [[R01 Case Intake#10. Acceptance criteria\|R1]] | Test | API | DPD fixture with the 30/31, 60/61 and 90/91-day edges | Compare every case's DPD and bucket with the expected table |
| R01-AC3 | [[R01 Case Intake#10. Acceptance criteria\|R1]] | Test | API | Fixture; SC-13 | Two loans with one phone give 2 cases and 1 borrower; the same phone under the second lender gives a separate borrower |
| R01-AC4 | [[R01 Case Intake#10. Acceptance criteria\|R1]] | Test | API | SC-02 | Missing header: whole file `400`. Bad rows: good rows imported, each rejected row listed with its number and reason |
| R01-AC5 | [[R01 Case Intake#10. Acceptance criteria\|R1]] | Test | API | Fixture | A row with nothing overdue closes the case as `CURED_PER_LENDER_FILE`, never `PAID`; with provisional cash or an open dispute it stays open |
| R01-AC6 | [[R01 Case Intake#10. Acceptance criteria\|R1]] | Live | API + Web | Seed | Every imported row has `is_synthetic = true`; open each screen and export that shows imported data and look for the "Synthetic data" badge |
| R02-AC1 | [[R02 Risk Scoring and Ranked Queue#10. Acceptance criteria\|R2]] | Live | API + Web | Seed | On W03, every open case has a 0–100 score, a band and 1–3 numbered reasons; no reason names a place |
| R02-AC2 | [[R02 Risk Scoring and Ranked Queue#10. Acceptance criteria\|R2]] | Test | API | Fixture | Rescore with pin code, city, state, name, gender and language changed one at a time: the score does not move |
| R02-AC3 | [[R02 Risk Scoring and Ranked Queue#10. Acceptance criteria\|R2]] | Live | API + Web | Seed | W03 is ordered by score, then DPD, then overdue amount; no `PAID` or `CLOSED` case appears |
| R02-AC4 | [[R02 Risk Scoring and Ranked Queue#10. Acceptance criteria\|R2]] | Test | API | Fixture | Fire each R02-BR6 trigger: a new score row with `model_version_id`; older rows kept; the case points to the newest |
| R02-AC5 | [[R02 Risk Scoring and Ranked Queue#10. Acceptance criteria\|R2]] | Test | API | AI worker stopped | Cases score with the v1 scorecard and say "scored by rules"; a v2 model not `APPROVED` never scores |
| R02-AC6 | [[R02 Risk Scoring and Ranked Queue#10. Acceptance criteria\|R2]] | Test | API | Fixture | Render every reason template in `en`, `hi` and `mr` |
| R03-AC1 | [[R03 Channel Decision#10. Acceptance criteria\|R3]] | Live | API + Web | One fixture per condition | High band → `FIELD`; default flag (incl. NPA) → `FIELD`; otherwise `DIGITAL`. Check the track on W03 |
| R03-AC2 | [[R03 Channel Decision#10. Acceptance criteria\|R3]] | Test | API | Simulated time | 14 days with no payment and no promise, a second broken promise, and opt-out of every channel each move the case to `FIELD` |
| R03-AC3 | [[R03 Channel Decision#10. Acceptance criteria\|R3]] | Live | API + Web | SC-04 | Override on W04 with a reason code: "pinned by … until …" for 30 days, automatic moves stop, audit event written. A stale `version` returns `409` |
| R03-AC4 | [[R03 Channel Decision#10. Acceptance criteria\|R3]] | Test | API | — | L2 changing the threshold gets `403`; L1 creates a new rule version and an audit event |
| R03-AC5 | [[R03 Channel Decision#10. Acceptance criteria\|R3]] | Test | API | Fixture | `PAID` and `CLOSED` cases leave both tracks; a `DISPUTED` case keeps its track |
| R04-AC1 | [[R04 Allocation#10. Acceptance criteria\|R4]] | Live | API + Web | Seed branch | "Run allocation" on W05 proposes only agents that pass every hard filter; nothing is active before L2 confirms |
| R04-AC2 | [[R04 Allocation#10. Acceptance criteria\|R4]] | Test | API | Fixed allocation fixture | Expected agent per case, cases taken in queue order, no agent above capacity |
| R04-AC3 | [[R04 Allocation#10. Acceptance criteria\|R4]] | Test | API | Agent with an expired certificate past grace | Never proposed; a manual reassign returns `422` naming the filter; the no-eligible-agent case behaves as the criterion says |
| R04-AC4 | [[R04 Allocation#10. Acceptance criteria\|R4]] | Test | API + Web | SC-14 | The case is in W06's "Unmapped pin code" list |
| R04-AC5 | [[R04 Allocation#10. Acceptance criteria\|R4]] | Live | API + Web + Phone | A newly confirmed allocation | Confirm on W05: the borrower notice is sent (or `SIMULATED` in W18); the agent sees "visitable from" = notice + 24 h; an earlier check-in is refused |
| R04-AC6 | [[R04 Allocation#10. Acceptance criteria\|R4]] | Live | API + Web + Phone | SC-05; Sync T6 | Run Sync T6 |
| R04-AC7 | [[R04 Allocation#10. Acceptance criteria\|R4]] | Test | API | Simulated time | Deactivating an agent or ending a certificate returns cases to unassigned; 7 days with no field activity puts the case on "Needs attention" without moving it |
| R04-AC8 | [[R04 Allocation#10. Acceptance criteria\|R4]] | Test | API | — | Two reassigns of one case at the same `version`: the second gets `409` |
| R05-AC1 | [[R05 Agent Mobile App#10. Acceptance criteria\|R5]] | Live | Web + Phone | Seed agent AG-01 | M02 holds exactly AG-01's cases in W03's order; promises due today and broken since last sync on top; not-yet-visitable at the bottom |
| R05-AC2 | [[R05 Agent Mobile App#10. Acceptance criteria\|R5]] | Test | API | — | Worklist rows carry the R05-BR2 fields; scan every agent-role response for a raw phone number |
| R05-AC3 | [[R05 Agent Mobile App#10. Acceptance criteria\|R5]] | Live | Phone | SC-09 | M03 shows principal, interest and penal charges, the score with three reasons, the timeline newest first, and M14 one tap away |
| R05-AC4 | [[R05 Agent Mobile App#10. Acceptance criteria\|R5]] | Test | API + Phone | — | No R05-BR6 action appears in the app; calling each one's endpoint as an agent is refused |
| R05-AC5 | [[R05 Agent Mobile App#10. Acceptance criteria\|R5]] | Test | API | — | Only R05-BR7 codes accepted; a result only when reached; `PROMISED`, `PAID_NOW`, `CLAIMS_PAID` and `DISPUTE` open their flows |
| R05-AC6 | [[R05 Agent Mobile App#10. Acceptance criteria\|R5]] | Live | Phone | — | Switch M15 to Hindi, then Marathi; walk every M screen; no English app text remains |
| R06-AC1 | [[R06 Visit and Location Tracking#10. Acceptance criteria\|R6]] | Live | API + Phone | SC-05 | Check in; read the stored visit row for every listed field; Android settings show foreground location only, never background |
| R06-AC2 | [[R06 Visit and Location Tracking#10. Acceptance criteria\|R6]] | Test | API + Phone | Indoors or GPS blocked | No fix in 20 s uses a last-known fix ≤ 10 min old (`LAST_KNOWN`); with none, `fix_source = NONE` and flagged; the check-in is never blocked |
| R06-AC3 | [[R06 Visit and Location Tracking#10. Acceptance criteria\|R6]] | Test | API | SC-17; fixtures | Far, mocked and clock-mismatched visits get `FAR`, `MOCK_LOCATION` and `CLOCK_MISMATCH` |
| R06-AC4 | [[R06 Visit and Location Tracking#10. Acceptance criteria\|R6]] | Live | Web | SC-17 | W09 shows each flagged visit with pin, centroid, distance, accuracy band and both times; mark one `ACCEPTED` and one `QUERIED` with a note |
| R06-AC5 | [[R06 Visit and Location Tracking#10. Acceptance criteria\|R6]] | Test | API + Phone | — | A double tap makes one visit; a second check-in on the same case within 15 min is refused |
| R06-AC6 | [[R06 Visit and Location Tracking#10. Acceptance criteria\|R6]] | Test | API + Phone | Case before "visitable from"; Sync T7 | The first visit is refused; the window is checked on `gps_time` on the phone and again on sync |
| R07-AC1 | [[R07 Offline Capability#10. Acceptance criteria\|R7]] | Live | Phone | Sync T1 | Run Sync T1 |
| R07-AC2 | [[R07 Offline Capability#10. Acceptance criteria\|R7]] | Live | API + Phone | Sync T2, T3, T5 | Run Sync T2, T3 and T5 |
| R07-AC3 | [[R07 Offline Capability#10. Acceptance criteria\|R7]] | Test | API + Phone | Sync T4 | Run Sync T4; a server-rejected row stays under "Failed" with its reason |
| R07-AC4 | [[R07 Offline Capability#10. Acceptance criteria\|R7]] | Test | API + Phone | Sync T12 | A pull overwrites server-owned fields; a phone event never overwrites a case field; run Sync T12 |
| R07-AC5 | [[R07 Offline Capability#10. Acceptance criteria\|R7]] | Test | Phone | Sync T11, T13 | Run Sync T11 and T13 |
| R07-AC6 | [[R07 Offline Capability#10. Acceptance criteria\|R7]] | Test | API + Phone | Sync T9, T10 | Run Sync T9 and T10 |
| R07-AC7 | [[R07 Offline Capability#10. Acceptance criteria\|R7]] | Live | Phone | Sync T1 | M12 shows pending, sent and failed counts; M02 shows "Last synced hh:mm"; cases with unsent rows carry a badge |
| R07-AC8 | [[R07 Offline Capability#10. Acceptance criteria\|R7]] | Test | Phone | 20 queued changes, 4G | Queue 20 changes in airplane mode, reconnect on 4G, time until all are applied: under 5 s (NFR-P16) |
| R08-AC1 | [[R08 Digital Nudges#10. Acceptance criteria\|R8]] | Live | API + Phone | SC-03 | The nudge reaches the team phone with a payment link and the grievance footer, in the borrower's language |
| R08-AC2 | [[R08 Digital Nudges#10. Acceptance criteria\|R8]] | Live | API + Web | SC-03 | On W10 set the window end before now: a manual send is blocked with the rule ID; the scheduled step becomes `DEFERRED` |
| R08-AC3 | [[R08 Digital Nudges#10. Acceptance criteria\|R8]] | Test | API | SC-13 | The message over the daily or weekly cap, across loans and channels, is blocked; blocked attempts do not count |
| R08-AC4 | [[R08 Digital Nudges#10. Acceptance criteria\|R8]] | Test | API | — | Switch a channel off, then make one fail: the step goes to the next allowed channel, never two |
| R08-AC5 | [[R08 Digital Nudges#10. Acceptance criteria\|R8]] | Test | API | — | For each R08-BR6 stop condition, set it after scheduling: the step does not send |
| R08-AC6 | [[R08 Digital Nudges#10. Acceptance criteria\|R8]] | Test | API | Simulated time | Day 0, 3, 7, 14 and `PTP_DUE` fire on time; day 14 with no payment or promise moves the case to `FIELD` |
| R08-AC7 | [[R08 Digital Nudges#10. Acceptance criteria\|R8]] | Live | API + Web | Seed borrower off the allow-list | The message is `SIMULATED`, shown in W18, and not sent |
| R09-AC1 | [[R09 Payment Collection and Receipt#10. Acceptance criteria\|R9]] | Live | API + Phone | SC-06 | M08 shows the QR; creating a new link cancels the old one; one active link per case |
| R09-AC2 | [[R09 Payment Collection and Receipt#10. Acceptance criteria\|R9]] | Test | API | — | Amounts below ₹1 or above overdue refused; `accept_partial = false`; `reference_id` unique and ≤ 40 characters |
| R09-AC3 | [[R09 Payment Collection and Receipt#10. Acceptance criteria\|R9]] | Test | API + Phone | — | Cash ≥ ₹2,00,000 per payment and per borrower-day refused on the phone and the server; one arriving by sync is kept, flagged and escalated |
| R09-AC4 | [[R09 Payment Collection and Receipt#10. Acceptance criteria\|R9]] | Live | Web + Phone | SC-05 | Collect cash on M08: PROVISIONAL receipt on screen at once; status unchanged on W04; nudges paused |
| R09-AC5 | [[R09 Payment Collection and Receipt#10. Acceptance criteria\|R9]] | Live | API + Web | SC-06 | After the test payment, the FINAL receipt (B03) arrives within seconds with every R09-BR4 field |
| R09-AC6 | [[R09 Payment Collection and Receipt#10. Acceptance criteria\|R9]] | Test | API | — | A confirmed payment below overdue lowers it; status unchanged |
| R10-AC1 | [[R10 Payment Confirmation#10. Acceptance criteria\|R10]] | Live | API + Web | SC-06 | Pay the link in Razorpay test mode: one transaction gives `CONFIRMED`, `PAID`, FINAL receipt queued, nudges stopped, audit event; `PAID` on W04 within 5 s |
| R10-AC2 | [[R10 Payment Confirmation#10. Acceptance criteria\|R10]] | Test | API | Saved webhook payload | A bad signature returns `400` and changes nothing |
| R10-AC3 | [[R10 Payment Confirmation#10. Acceptance criteria\|R10]] | Test | API | Saved webhook payloads | Send one event twice, then the same payment by webhook and poller: posted once |
| R10-AC4 | [[R10 Payment Confirmation#10. Acceptance criteria\|R10]] | Test | API | `MockGateway` | With the webhook off, the poller posts the payment within one cycle with source `POLL` |
| R10-AC5 | [[R10 Payment Confirmation#10. Acceptance criteria\|R10]] | Test | API | — | Try every endpoint in [[API Contracts]] that writes a case or payment: none but the three R10-BR1 paths sets `PAID` |
| R10-AC6 | [[R10 Payment Confirmation#10. Acceptance criteria\|R10]] | Live | API + Web | SC-16 | On W08 confirm a deposit with a bank reference (FINAL receipt sent), confirm again (`409`), reject another (`REJECTED`, nudges resume, escalation) |
| R10-AC7 | [[R10 Payment Confirmation#10. Acceptance criteria\|R10]] | Test | API | — | A `paid` link ignores a later `expired` or `cancelled`; each role gets its R10-BR6 pending view |
| R11-AC1 | [[R11 Promise-to-Pay and Escalation#10. Acceptance criteria\|R11]] | Test | API | — | Promises outside ₹1–overdue or today–30 days refused; a new promise cancels the open one as "replaced" |
| R11-AC2 | [[R11 Promise-to-Pay and Escalation#10. Acceptance criteria\|R11]] | Live | API + Web + Phone | SC-07 | On W15 move simulated time past due + grace: promise `BROKEN`, case `IN_PROGRESS`, call task due in 1 day on M02 |
| R11-AC3 | [[R11 Promise-to-Pay and Escalation#10. Acceptance criteria\|R11]] | Test | API | — | ≥ 99 % confirmed makes `KEPT` at once; less makes `PARTIALLY_KEPT` at the deadline; pending cash holds judgement |
| R11-AC4 | [[R11 Promise-to-Pay and Escalation#10. Acceptance criteria\|R11]] | Test | API | SC-08 | A second broken promise within 60 days escalates to L2; unactioned for 3 days it moves to L1 |
| R11-AC5 | [[R11 Promise-to-Pay and Escalation#10. Acceptance criteria\|R11]] | Live | API + Web + Phone | SC-15; a new dispute on M10 | Routed by type, case `DISPUTED`, nudges stop; `AGENT_CONDUCT` blocks the agent's contact; resolving restores the earlier status |
| R11-AC6 | [[R11 Promise-to-Pay and Escalation#10. Acceptance criteria\|R11]] | Test | API | Simulated time | A dispute open over 7 days escalates one level |
| R12-AC1 | [[R12 Dashboards#10. Acceptance criteria\|R12]] | Test | API | Metrics fixture | Each metric equals the hand-worked value from [[Collections Metrics]], confirmed payments only; cost per recovery uses the demo unit costs (`OQ-09` part) |
| R12-AC2 | [[R12 Dashboards#10. Acceptance criteria\|R12]] | Live | API + Web | Demo accounts L2, L1, EXEC | Sign in as each: branch, region by branch, lender by region and portfolio with counts not pins; an out-of-scope filter returns `403` |
| R12-AC3 | [[R12 Dashboards#10. Acceptance criteria\|R12]] | Live | Web + Phone | SC-05 | Sync a check-in: its pin appears on W02 within 5 s; metrics show "as of hh:mm" and refresh on "refresh" |
| R12-AC4 | [[R12 Dashboards#10. Acceptance criteria\|R12]] | Live | Web | Seed | Click every number on W02: it opens its cases or events; the "Synthetic data" banner is on every dashboard |
| R13-AC1 | [[R13 Agent Leaderboard#10. Acceptance criteria\|R13]] | Test | API | Fixture | Each fair score equals the R13-BR1 formula worked by hand |
| R13-AC2 | [[R13 Agent Leaderboard#10. Acceptance criteria\|R13]] | Test | API | Fixture | Only confirmed payments count, credited to the allocation holder when the payment started; self-cure credited to nobody |
| R13-AC3 | [[R13 Agent Leaderboard#10. Acceptance criteria\|R13]] | Live | Web | Seed | Each W13 row opens its payments and penalties with audit hashes; the weights version is shown |
| R13-AC4 | [[R13 Agent Leaderboard#10. Acceptance criteria\|R13]] | Test | API | — | No endpoint writes a rank or score; the same data and weights give the same board twice |
| R13-AC5 | [[R13 Agent Leaderboard#10. Acceptance criteria\|R13]] | Live | Web + Phone | Seed | M13 shows own score, "4 of 9", trend and spread with no other names; W13 shows names to managers |
| R13-AC6 | [[R13 Agent Leaderboard#10. Acceptance criteria\|R13]] | Test | API | Fixture | An agent with fewer than 5 cases is "not ranked" |
| R14-AC1 | [[R14 Learning Loop#10. Acceptance criteria\|R14]] | Test | API | Simulated time | Labels written 30 days after each score row; cases disputed in the window left out |
| R14-AC2 | [[R14 Learning Loop#10. Acceptance criteria\|R14]] | Test | API | — | The learning job only creates proposals; nothing changes live before L1 approval |
| R14-AC3 | [[R14 Learning Loop#10. Acceptance criteria\|R14]] | Live | Web | SC-20 | On W11 "Run learning job now": the proposal shows every listed part; L1 approves; the queue reorders |
| R14-AC4 | [[R14 Learning Loop#10. Acceptance criteria\|R14]] | Test | API | — | Approval below L1 returns `403`; hand drafts need a different approver; undecided expires in 14 days; each step audited |
| R14-AC5 | [[R14 Learning Loop#10. Acceptance criteria\|R14]] | Test | API | Seed | Hold-out cases (`hash(case_id) mod 100 < 5`) get no `REMINDER` but every other key; seed counts match |
| R14-AC6 | [[R14 Learning Loop#10. Acceptance criteria\|R14]] | Slide | Evidence | SC-20 | Screenshot of the hold-out counts; the slide claims no lift |
| R15-AC1 | [[R15 Audit and Compliance#10. Acceptance criteria\|R15]] | Live | API + Web + Phone | SC-03, SC-12 | Try each R15-BR5 hard block online: refused with its rule ID; on W10 edit the window end and the next nudge is blocked |
| R15-AC2 | [[R15 Audit and Compliance#10. Acceptance criteria\|R15]] | Live | API + Web + Phone | Sync T7 | Do a blocked action offline; on sync it is `FLAGGED_VIOLATION` and escalated on W07 |
| R15-AC3 | [[R15 Audit and Compliance#10. Acceptance criteria\|R15]] | Test | API | — | Each R15-BR1 action writes exactly one event with the R15-BR2 fields; no payload holds raw personal data |
| R15-AC4 | [[R15 Audit and Compliance#10. Acceptance criteria\|R15]] | Live | Ops + Web | SC-09 | Edit one audit row in `psql`: "Verify chain" on W14 fails at that `seq`. Reset, run a purge under simulated time: the chain stays valid |
| R15-AC5 | [[R15 Audit and Compliance#10. Acceptance criteria\|R15]] | Test | API | — | As the application's database user, `UPDATE` and `DELETE` on audit rows are refused |
| R15-AC6 | [[R15 Audit and Compliance#10. Acceptance criteria\|R15]] | Live | API + Web | SC-09 | Export the evidence pack (PDF and JSON) on W04: every R15-BR8 item, chain check passes; an agent gets `403`; the export is audited |
| R15-AC7 | [[R15 Audit and Compliance#10. Acceptance criteria\|R15]] | Test | API + Phone | SC-10, SC-11, SC-12 | Home visit refused for SC-12, allowed for SC-11; each R15-BR7 warning shown and logged without blocking |
| R15-AC8 | [[R15 Audit and Compliance#10. Acceptance criteria\|R15]] | Test | API + Phone | Mock bridge | A call from M05 goes through the bridge with the recording notice and `retain_until`; the agent never sees the number |
| R16-AC1 | [[R16 Security and Privacy#10. Acceptance criteria\|R16]] | Test | API | — | For each role, every response masks exactly the R16-BR1 fields; no agent response has a raw phone number |
| R16-AC2 | [[R16 Security and Privacy#10. Acceptance criteria\|R16]] | Live | API + Web | — | L2 unmask needs a reason and is audited; Executive unmask returns `403` |
| R16-AC3 | [[R16 Security and Privacy#10. Acceptance criteria\|R16]] | Test | API | — | Personal columns in PostgreSQL are ciphertext with a key ID; lookup by phone works through the blind index |
| R16-AC4 | [[R16 Security and Privacy#10. Acceptance criteria\|R16]] | Test | Ops | Hosted API | `curl` over HTTP redirects to HTTPS; `openssl s_client -tls1_1` is refused |
| R16-AC5 | [[R16 Security and Privacy#10. Acceptance criteria\|R16]] | Test | API | Simulated time | The purge deletes recordings and voice notes past 6 months and erases borrower fields 1 year after `PAID` or `CLOSED`, with tombstones; `legal_hold` stops it |
| R16-AC6 | [[R16 Security and Privacy#10. Acceptance criteria\|R16]] | Test | Ops | — | Secret scan of the repository, a database dump and the vault finds no key (**proposed** tool: `gitleaks`) |
| R16-AC7 | [[R16 Security and Privacy#10. Acceptance criteria\|R16]] | Slide | Evidence | — | The due-diligence pack draft exported from W19 has the R16-BR6 contents; the RBI checklist part waits on `OQ-10` |
| R17-AC1 | [[R17 Role Permissions#10. Acceptance criteria\|R17]] | Test | API | [[Permissions Matrix]] | One generated test per role × operation: allowed or `403` exactly as the matrix says |
| R17-AC2 | [[R17 Role Permissions#10. Acceptance criteria\|R17]] | Test | API | — | Each role sees only its scope; nobody sees another lender |
| R17-AC3 | [[R17 Role Permissions#10. Acceptance criteria\|R17]] | Test | API | — | Swap the L1 and L2 rank numbers in configuration: their powers swap with no code change |
| R17-AC4 | [[R17 Role Permissions#10. Acceptance criteria\|R17]] | Test | API | — | Nobody grants a role at or above their own; the setup account is disabled after the first Executive; each user change audited |
| R17-AC5 | [[R17 Role Permissions#10. Acceptance criteria\|R17]] | Live | API + Phone | Judges' agent; Sync T12 | OTP once, then PIN; a second phone revokes the first; the refresh token lasts 30 days |
| R17-AC6 | [[R17 Role Permissions#10. Acceptance criteria\|R17]] | Test | API | — | The Executive's only writes are creating or deactivating L1 users and approving another person's hand-drafted weights |
| R18-AC1 | [[R18 Default Classification#10. Acceptance criteria\|R18]] | Test | API | RBI's own example as a fixture | SMA-1, SMA-2 and NPA dates match day for day |
| R18-AC2 | [[R18 Default Classification#10. Acceptance criteria\|R18]] | Test | API | — | A partial payment on an NPA account keeps the tag; paying all arrears lifts it |
| R18-AC3 | [[R18 Default Classification#10. Acceptance criteria\|R18]] | Live | Web | Seed | On W11 edit the default rule, see the preview, confirm: one job reports how many cases changed; each stores the rule version |
| R18-AC4 | [[R18 Default Classification#10. Acceptance criteria\|R18]] | Test | API | — | Values out of bounds return `422`; anyone but L1 gets `403` |
| R18-AC5 | [[R18 Default Classification#10. Acceptance criteria\|R18]] | Test | API + Web | Fixture | A set flag shows the "Default" badge and puts the case on `FIELD` without changing its score, and clears itself (logged) when no condition holds |
| R19-AC1 | [[R19 Sentiment View#10. Acceptance criteria\|R19]] | Test | API | Fixture | Each signal type scored per the R19-BR1 table; confidence below 0.6 counts as 0; reason and model version stored |
| R19-AC2 | [[R19 Sentiment View#10. Acceptance criteria\|R19]] | Test | API | Fixture | The 90-day, half-life-30 mean and the ±0.33 bands match a hand calculation |
| R19-AC3 | [[R19 Sentiment View#10. Acceptance criteria\|R19]] | Live | Web | SC-19 | W12 shows shares with `n`; `n` < 10 grey; top 3 reasons on drill-down; "demo data" badge and OSM attribution |
| R19-AC4 | [[R19 Sentiment View#10. Acceptance criteria\|R19]] | Test | API | — | Changing a borrower's sentiment changes neither the score nor the contact frequency |
| R19-AC5 | [[R19 Sentiment View#10. Acceptance criteria\|R19]] | Test | API | — | Each role sees its R19-BR5 level; the Executive gets aggregates only |
| R19-AC6 | [[R19 Sentiment View#10. Acceptance criteria\|R19]] | Test | API | Model unavailable | Keyword rules score the text, labelled "rules"; the batch never runs while speech-to-text runs |
| R20-AC1 | [[R20 Borrower Note Capture#10. Acceptance criteria\|R20]] | Live | API + Web + Phone | SC-05 | Record a Hindi voice note offline, reconnect: the note shows on W04 with transcript, language and times (pre-made transcript allowed) |
| R20-AC2 | [[R20 Borrower Note Capture#10. Acceptance criteria\|R20]] | Test | API + Phone | — | Without "Borrower agreed", recording is disabled and only typing works; the consent flag is stored |
| R20-AC3 | [[R20 Borrower Note Capture#10. Acceptance criteria\|R20]] | Test | Phone | — | Recording stops at 2 minutes; the file is under 2 MB |
| R20-AC4 | [[R20 Borrower Note Capture#10. Acceptance criteria\|R20]] | Test | API | Worker made to fail | After 3 failures the note keeps its audio and shows "transcript failed" |
| R20-AC5 | [[R20 Borrower Note Capture#10. Acceptance criteria\|R20]] | Test | API + Web | — | The capturing agent corrects within 7 days: new version, machine transcript stays version 1, L2+ see the history |
| R20-AC6 | [[R20 Borrower Note Capture#10. Acceptance criteria\|R20]] | Test | API + Phone | Sync T10 | Audio deleted on the phone once the server confirms its SHA-256; no outbound call carries audio |
| R20-AC7 | [[R20 Borrower Note Capture#10. Acceptance criteria\|R20]] | Slide | Evidence | `T-04` | Word error rate on about 50 consented clips, reported with `n`, once `OQ-02` is done |
| R21-AC1 | [[R21 Shared Case Record#4. How we prove it to judges\|R21]] | Live | API + Web | SC-06 | W04 open in a second browser; pay: status changes within 2 s of commit without reload; webhook to `PAID` under 5 s |
| R21-AC2 | [[R21 Shared Case Record#4. How we prove it to judges\|R21]] | Live | Phone | Sync T2 | The status matches after each pull trigger: open, reconnect, after a push, every 60 s, pull-to-refresh |
| R21-AC3 | [[R21 Shared Case Record#4. How we prove it to judges\|R21]] | Test | API | [[State Machines]] | Every R21-BR2 transition only by its cause and actor; no endpoint sets status directly |
| R21-AC4 | [[R21 Shared Case Record#4. How we prove it to judges\|R21]] | Test | API | — | No user action leaves `PAID` or `CLOSED` |
| R21-AC5 | [[R21 Shared Case Record#4. How we prove it to judges\|R21]] | Test | API | SC-18 | Re-importing reopens the same case as `OPEN` with its history; no second case |
| R21-AC6 | [[R21 Shared Case Record#4. How we prove it to judges\|R21]] | Test | API | — | A stale manager `version` returns `409`; a system transition bumps the version, so the pending edit gets `409` |
| R21-AC7 | [[R21 Shared Case Record#4. How we prove it to judges\|R21]] | Test | API + Phone | Sync T8 | Run Sync T8 |
| R22-AC1 | [[R22 Mobile-First Auditable Scalable#4. How we prove it to judges\|R22]] | Test | Ops | Load-test lender, 50,000 cases | Queue p95 under 2 s on the VM; record date and VM size (**proposed** tool: Locust) |
| R22-AC2 | [[R22 Mobile-First Auditable Scalable#4. How we prove it to judges\|R22]] | Live | Web | W10, W15 | Add portfolio `TW` by configuration and import a few rows: its own contact window applies, no deploy |
| R22-AC3 | [[R22 Mobile-First Auditable Scalable#4. How we prove it to judges\|R22]] | Test | API | SC-21 | Signed in to the empty lender, every read endpoint returns none of the first lender's data |
| R22-AC4 | [[R22 Mobile-First Auditable Scalable#4. How we prove it to judges\|R22]] | Live | Phone | Sync T14; `T-14` | Run the demo path's agent steps on the team's lowest-spec Android phone |
| R22-AC5 | [[R22 Mobile-First Auditable Scalable#4. How we prove it to judges\|R22]] | Slide | Evidence | — | The scale-plan slide shows the R22-BR3 slide-only items as a plan, not as built |
| R23-AC1 | [[R23 Prototype and Pilot-to-Scale#4. How we prove it to judges\|R23]] | Live | Web + Phone | Fresh reset | Rehearse the R23-BR1 demo path on the hosted site: steps 1–5 and 9 live; 6–8 live or recorded |
| R23-AC2 | [[R23 Prototype and Pilot-to-Scale#4. How we prove it to judges\|R23]] | Live | Evidence | — | The 90-second cut of the same path exists |
| R23-AC3 | [[R23 Prototype and Pilot-to-Scale#4. How we prove it to judges\|R23]] | Live | API + Web | Demo mode | Every demo screen labelled synthetic; simulated time shows a banner and is logged beside real time; L2 setting it gets `403` |
| R23-AC4 | [[R23 Prototype and Pilot-to-Scale#4. How we prove it to judges\|R23]] | Test | API | — | The generator writes through the import path and returns `409` when real data is present |
| R23-AC5 | [[R23 Prototype and Pilot-to-Scale#4. How we prove it to judges\|R23]] | Slide | Evidence | — | The pilot slide shows the R23-BR2 Phase 0 measures with `n` and no lift claim |
| R24-AC1 | [[R24 AI-Driven Approach#4. How we prove it to judges\|R24]] | Live | Web + Phone | Seed | Every AI output carries an "AI" chip with model name and version; rule-based outputs say "rules" |
| R24-AC2 | [[R24 AI-Driven Approach#4. How we prove it to judges\|R24]] | Test | API | AI worker stopped | Each fallback in the R24-BR1 table keeps its step working |
| R24-AC3 | [[R24 AI-Driven Approach#4. How we prove it to judges\|R24]] | Test | API | AI worker stopped | Track choice, allocation and the default rule give the same results with no model available |
| R24-AC4 | [[R24 AI-Driven Approach#4. How we prove it to judges\|R24]] | Slide | Evidence | — | Every AI claim on a slide is in the R24-BR3 table with its evidence |

## 3. Compliance tests

One line per rule in the [[Compliance Rules Register]]. Most rules are proved by the criteria that enforce them; a rule no criterion covers gets its own check, with the rule ID as the test ID.

| Rule | Checked by | Extra check |
|---|---|---|
| [[Compliance Rules Register#CR-01 Contact window\|CR-01]] | R06-AC6, R08-AC2, R15-AC1, R15-AC2 | — |
| [[Compliance Rules Register#CR-02 Call recording and retention\|CR-02]] | R15-AC8, R16-AC5 | — |
| [[Compliance Rules Register#CR-03 Pre-visit notice\|CR-03]] | R04-AC5, R06-AC6 | — |
| [[Compliance Rules Register#CR-04 Certified agents only\|CR-04]] | R04-AC1, R04-AC3, R15-AC1, R15-AC7 | — |
| [[Compliance Rules Register#CR-05 Prompt receipt\|CR-05]] | R09-AC4, R09-AC5, R10-AC1, R10-AC6 | — |
| [[Compliance Rules Register#CR-06 No harsh methods\|CR-06]] | R08-AC3, R13-AC1, R19-AC4 | — |
| [[Compliance Rules Register#CR-07 Grievance mechanism\|CR-07]] | R08-AC1, R11-AC5, R11-AC6 | **CR-07** (API): every template in every language renders the GRO footer |
| [[Compliance Rules Register#CR-08 Repayment direct to the lender\|CR-08]] | R09-AC2, R10-AC5 | — |
| [[Compliance Rules Register#CR-09 Data stored in India\|CR-09]] | R20-AC6 | **CR-09** (Ops): the VM, its disk and the backup storage are in Central India in the Azure portal (`T-01`); the Vercel project holds only the static build and `VITE_API_BASE_URL` |
| [[Compliance Rules Register#CR-10 Masking, logs and breach reporting\|CR-10]] | R15-AC3, R16-AC1, R16-AC2, R16-AC3, R16-AC5 | **CR-10** (Evidence): the breach runbook exists (`T-10`) |
| [[Compliance Rules Register#CR-11 SMS template registration\|CR-11]] | R08-AC7 | **CR-11** (API): every SMS template row has its DLT fields filled |
| [[Compliance Rules Register#CR-12 WhatsApp debt-collection ban\|CR-12]] | R08-AC4, R08-AC7 | **CR-12** (API): a new lender starts with WhatsApp switched off; only `UTILITY` templates to opted-in borrowers are sent |
| [[Compliance Rules Register#CR-13 Published recovery agency list\|CR-13]] | — | **CR-13** (API + Web): W17 lists the agencies; the CSV export matches the table; a change 7 days old raises the reminder |
| [[Compliance Rules Register#CR-14 Microfinance designated-place collection\|CR-14]] | R15-AC7 | — |
| [[Compliance Rules Register#CR-15 Vernacular borrower communication\|CR-15]] | R05-AC6, R08-AC1, R20-AC1 | Native-speaker check is `OQ-12` (`T-09`), not a system test |
| [[Compliance Rules Register#CR-16 Penal charge transparency and no capitalisation\|CR-16]] | R08-AC1, R14-AC5 | **CR-16** (API): `OVERDUE_NOTICE` shows principal, interest and penal charge as separate amounts |
| [[Compliance Rules Register#CR-17 Agent ID, authorisation and customer confidentiality\|CR-17]] | R05-AC3, R05-AC4, R16-AC1 | — |
| [[Compliance Rules Register#CR-18 State coercive-recovery overlays\|CR-18]] | R15-AC7 | **CR-18** (API + Phone): SC-10 shows the state banner; its nudges are not blocked by state |
| [[Compliance Rules Register#CR-19 Statutory cash-receipt limit\|CR-19]] | R09-AC3 | — |
| [[Compliance Rules Register#CR-20 Digital-lending pre-contact agent disclosure and data minimisation\|CR-20]] | R04-AC5, R06-AC1, R15-AC1 | **CR-20** (Phone): the app asks only for camera, microphone and foreground location |
| [[Compliance Rules Register#CR-21 DPDP purpose notice, erasure and 90-day rights SLA\|CR-21]] | R15-AC4, R16-AC5 | — |
| [[Compliance Rules Register#CR-22 TRAI 1600-series BFSI calling and UCC enforcement\|CR-22]] | R15-AC8 | The `1600`-series provider is production only; the demo checks the mock bridge and the CR-01 window |
| [[Compliance Rules Register#CR-23 Hackathon originality, IP and third-party attribution\|CR-23]] | R01-AC6, R23-AC3 | Not enforced by the system; the licences slide and `OQ-01` are checked with the deck ([[Demo Script]]) |
| [[Compliance Rules Register#CR-24 RBI outsourcing due-diligence and exit portability\|CR-24]] | R15-AC6, R16-AC7, R22-AC3 | — |

## 4. Offline and payment tests

### Offline sync and conflicts

The fourteen scenarios in [[Offline Sync Spec#6. Test scenarios]] are run as written, on a real phone against the hosted API, at each milestone that touches the agent app. Each maps to the criteria in its last column; the server side of each is also an automated API test.

| Scenario | Covers |
|---|---|
| Sync T1 airplane mode · T2 reconnect · T3 replay · T5 app killed | R07-AC1, R07-AC2, R07-AC7, R21-AC2 |
| Sync T4 server error | R07-AC3 |
| Sync T6 reassigned while offline | R04-AC6 |
| Sync T7 clock turned back | R06-AC6, R15-AC2 |
| Sync T8 payment while a promise is queued | R21-AC7 |
| Sync T9 old cursor · T10 voice note order | R07-AC6, R20-AC6 |
| Sync T11 lost phone · T12 second phone · T13 encryption | R07-AC4, R07-AC5, R17-AC5 |
| Sync T14 low-spec phone | R22-AC4 |

### Payments

| Scenario | Test ID | Run as |
|---|---|---|
| Same webhook event delivered twice | R10-AC3 | API |
| Same payment seen by webhook and poller | R10-AC3 | API |
| Bad signature | R10-AC2 | API |
| Webhook disabled; poller catches up | R10-AC4 | API |
| A paid link later reported `expired` or `cancelled` | R10-AC7 | API |
| A second link created while one is active | R09-AC1 | API + Phone |
| **Double payment:** link and cash together exceed the overdue amount. Full amount posted, `overdue_amount` floors at 0, the excess is shown on the case and flagged to L2 for a refund | [[R21 Shared Case Record\|R21-BR5]] ([[State Machines]] §6 Q3) | API + Web |
| Cash at or over the ₹2,00,000 limit | R09-AC3 | API + Phone |
| Cash deposit confirmed twice, or rejected | R10-AC6 | API + Web |
| A promise pushed after the case became `PAID` | R21-AC7 | API + Phone |
| A manager edit while a payment lands | R21-AC6 | API |

### Operations checks

Checks [[Non-Functional Requirements#6. How each is verified]] sends here, beyond the criteria above.

| Test ID | Check | Run as |
|---|---|---|
| NFR-A1 | Restore last night's dump into a fresh container; run the chain check | Ops |
| NFR-A2 | Rehearse the laptop failover once before 21 Dec | Ops |
| NFR-A10 | Open `https://recover-iq-nine.vercel.app/`, sign in with a demo account, the queue loads; next morning the nightly reset has run (`T-16`, weekly to the results) | Web |

## 5. Entry and exit criteria

**A ticket's tests start** when its code runs locally and its API tests are written. **A ticket is done** when CI is green, the builder has posted a PASS line for each of its test IDs, and the PR is merged.

**A milestone pass starts** when every ticket of the milestone ([[Build Plan]] §2) is merged, the hosted site and the VM run that code, and the demo data is freshly reset. **It ends** when every Web, Phone and Ops check of the milestone passes for someone who did not build it, and no `bug` issue is open.

**Ready to show on 21 Dec** ([[Decision Log]] 2026-12-07) when all of these hold:

1. Every Live and Test criterion of R01–R23 passes on the hosted site with the deployed API, not on a laptop.
2. Every compliance check in §3 passes.
3. NFR-A1, NFR-A2 and NFR-A10 pass.
4. The agent APK is published on a GitHub Release and linked from W01.
5. No `bug` issue is open.

Slide criteria (Evidence) are ready when their artefact exists. R24 is checked only after the five conditions hold.

### Milestone results

_One table per milestone pass, added when it runs: test ID, result, tester, date._

## 6. Open questions

- [x] **Tools no locked note names:** the secret scanner (`gitleaks`) for R16-AC6 and the load tool (Locust) for R22-AC1 are **proposed**; accepted at lock unless the owner names others.
- [x] **Test file layout:** waits on the repository layout, a team task (`T-13` in [[Build Plan]] §3).

Vault-wide questions go in [[Open Questions]].
