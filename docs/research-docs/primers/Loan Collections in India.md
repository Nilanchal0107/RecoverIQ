---
type: topic
tags: [fintech, lending, collections, regulation, india]
created: 2026-11-09
updated: 2026-11-09
source: https://www.rbi.org.in/scripts/NotificationUser.aspx?Id=13672
status: seed
---

# Loan Collections in India

> When a borrower stops paying, a lender has to get the money back fast, cheaply and legally. This page maps how that works in India and links to the concepts underneath it.

## The problem
Lending money is easy. Getting it back is hard when a borrower's salary is late, their shop has a bad month, or they simply stop answering the phone. Every rupee that isn't recovered comes out of the lender's profit, and the RBI makes lenders set money aside against bad loans.

## The root cause
Three things pull against each other:
- **Speed:** the longer a loan stays unpaid, the less likely it is ever to be paid. See [[Days Past Due and Delinquency Buckets]].
- **Cost:** a field visit costs far more than an SMS, and there are millions of small overdue loans.
- **Conduct:** pushy recovery hurts people. The RBI, and states like Karnataka (Act 15 of 2025) and Tamil Nadu, have cracked down hard on coercive recovery.

## The idea: the collections pipeline
Think of a hospital emergency room. Every overdue account is a patient: triage first, then the right treatment, then a check on whether it worked.

```
loan goes overdue (EMI bounces)
   │
   ▼
case created ─▶ risk score ─▶ channel decision
                               ├─ low risk  → digital self-cure (SMS / WhatsApp / email + payment link)
                               └─ high risk → tele-calling → field agent visit
   │
   ▼
promise to pay (PTP) ─▶ kept → paid (only after the gateway confirms)
                      └▶ broken → escalate to a manager
   │
   ▼
outcomes feed back into the score (learning loop)
```

| Stage | Concept page |
|---|---|
| How overdue a loan is, and when it becomes "bad" | [[Days Past Due and Delinquency Buckets]] |
| The borrower's commitment, and what happens when it breaks | [[Promise to Pay]] |
| How a collections team measures itself | [[Collections Metrics]] |
| Contacting the people a contact actually helps | [[Uplift Modelling]] |
| The rules any collections software must obey | [[RBI Recovery Rules 2026]] |
| Field apps that keep working without signal | [[Offline-First Sync]] |
| Never marking a loan paid twice | [[Idempotency and Webhooks]] |

## Who's who
- **Lender:** a bank or an NBFC (Non-Banking Financial Company, a lender that isn't a bank). India has about 9,000 NBFCs (2025, approximate).
- **Recovery agency:** a third-party firm that hires the field agents. Its agents need an IIBF (Indian Institute of Banking and Finance) certificate.
- **Borrower / guarantor:** the only people an agent may contact.
- **Regulators:** the RBI (lending conduct), TRAI (SMS and calls; every commercial SMS template is registered on its DLT system), and MeitY (the DPDP Act on personal data).

## Other rules beyond the RBI
- **DPDP Act 2023 and DPDP Rules 2025:** personal data must be protected. That means masking, access logs kept for 1 year, and reporting breaches within 72 hours. Most of these duties apply from around May 2027. Recovering a defaulted loan relaxes some of the consent duties. ⚠ That last point is our reading, not legal advice.
- **WhatsApp Business policy:** lists **debt collection** as a prohibited business. A lender may still send neutral payment reminders from its own account to customers who opted in, but whether those count as "debt collection" is Meta's call.
- **TRAI DLT:** a commercial SMS that doesn't match a registered template is blocked.

## Where it shows up
- Quasar 5.0 hackathon, RecoverIQ fintech track (Jan 2027)

## Related
[[Event-Driven Architecture]] · [[Calling AI APIs over REST]]

## Where I learned this
- [[01 Domain and Regulation|Domain and regulation research notes]]
- [[02 Landscape and Prior Art|Landscape notes]]
