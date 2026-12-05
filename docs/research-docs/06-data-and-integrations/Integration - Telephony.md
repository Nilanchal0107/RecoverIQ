---
type: integration
status: locked
owner: AI
updated: 2026-12-06
tags: [integration]
---

# Integration - Telephony

> **Status: locked (2026-12-06, wave 5 grilling sitting, [[Decision Log]]).** Owner decisions are recorded below; questions only a teammate or an outsider can answer were moved out under the lock rule in [[Conventions]] §4. Change it only through that section's change process.

## 1. Snapshot

- **Need:** calls from the agent app without showing the borrower's number, recorded with notice ([[Compliance Rules Register#CR-02 Call recording and retention|CR-02]], [[R16 Security and Privacy|R16]]-BR1)
- **Free primary option:** a mock `TelephonyProvider` adapter in our API (decided 2026-12-06, `S2`)
- **Fallback:** none needed; the mock has no outside dependency
- **Catch:** no real call is placed in the demo; production needs the lender's `1600`-series provider ([[Compliance Rules Register#CR-22 TRAI 1600-series BFSI calling and UCC enforcement|CR-22]])
- **Evidence:** [[Sources#^src-227|227]]
- **Used by:** [[R05 Agent Mobile App|R5]]-BR5 · [[R15 Audit and Compliance|R15]]-BR5 · [[R16 Security and Privacy|R16]] · [[R12 Dashboards|R12]]-BR1 (call minutes) · feature `F21` in [[Feature Catalogue]]

## 2. What we need from it

- Start a call from a case so the agent never sees or dials the borrower's number ([[R16 Security and Privacy|R16]]-BR1).
- Tell the borrower the call is recorded, keep the recording 6 months, and stop deletion under `legal_hold` ([[Compliance Rules Register#CR-02 Call recording and retention|CR-02]], [[R16 Security and Privacy|R16]]-BR2).
- Count calls per case and borrower for the caps, and refuse calls outside the window ([[R15 Audit and Compliance|R15]]-BR5).

## 3. Chosen provider and why

**Mock `TelephonyProvider`** behind one interface, decided 2026-12-06 ([[Decision Log]], Q4 and Q15 of the wave 5 sitting).

- A real trial exists: Exotel's Click-to-Call calls the agent, then bridges to the borrower with a virtual number as caller ID, masking both [[Sources#^src-227|227]]. But the trial lasts 7 or 15 days (Exotel's pages disagree), so it would lapse before the 21 Dec demo or the January finals, and its caller ID is the trial number [[Sources#^src-227|227]].
- The budget is ₹0, and the compliance behaviour (notice, retention, caps, masking) is ours either way; the provider only places the call.
- Production: the same interface on the lender's `1600`-series click-to-call provider; Exotel's bridge is the named example [[Sources#^src-227|227]].

## 4. Limits, quotas and cost

| Item | Value | Source |
|---|---|---|
| Cost in the demo | ₹0 (mock) | — |
| Cost per minute for the cost-per-recovery metric | ₹1, labelled "demo value, unsourced" ([[R12 Dashboards\|R12]]-BR1) | decided 2026-12-06 |
| Recording retention | 6 months from the call, unless `legal_hold` | [[Compliance Rules Register#CR-02 Call recording and retention\|CR-02]] |

## 5. Account, keys and setup steps

_Steps only. Never put a key or password in the vault._

1. No account in the demo. The mock ships with one sample recording file, labelled synthetic.
2. Production (not built): the lender supplies its provider's API credentials and `1600`-series numbers; they go in the server's environment only.

## 6. Requests and responses we rely on

- **`start_call(case_id, agent_id)` → session.** Before anything else the Compliance Guard checks the contact window and the caps ([[R15 Audit and Compliance|R15]]-BR5); a refused call returns the rule ID and writes no session.
- **Mock behaviour:** returns a session ID; the app shows a call screen with the masked number (`98XXXXXX21`); the recording notice plays; on hang-up the mock stores the sample recording against the session with `retain_until` = call time + 6 months, adds one to the case's call counter, and writes an audit event ([[R15 Audit and Compliance|R15]]-BR1). The agent then logs the outcome ([[R05 Agent Mobile App|R5]]-BR7).
- **Production:** the same call starts a provider bridge (agent first, then borrower); the provider's call-status callback fills duration and the recording URL, which we copy into our storage and stamp with `retain_until`.

## 7. Failure modes and fallback

| Failure | Handling |
|---|---|
| Outside the window or over the cap | Refused with the rule ID; nothing dialled ([[R15 Audit and Compliance\|R15]]-BR5) |
| Agent offline | No call: calls need the server; the app says so and offers to log a visit instead |
| Judges ask whether a real call is placed | Say plainly: mock in the demo; production uses the lender's `1600`-series provider ([[Compliance Rules Register#CR-22 TRAI 1600-series BFSI calling and UCC enforcement\|CR-22]]) |

## 8. Licence and permission

- The mock is our own code. The sample recording is team-made and labelled synthetic ([[Assumptions#AS6 Data|AS6]]).
- No outside service is called in the demo, so no organiser permission is needed.

## 9. Open questions

- [x] Real provider or mock in the demo: mock (decided 2026-12-06, `S2`).
- [x] Does a free provider trial fit the dates: no; Exotel's trial lapses within 15 days [[Sources#^src-227|227]].

## Sources

- [[Sources#^src-227|227]]
- [[Compliance Rules Register#CR-02 Call recording and retention|CR-02]] · [[Compliance Rules Register#CR-22 TRAI 1600-series BFSI calling and UCC enforcement|CR-22]]
