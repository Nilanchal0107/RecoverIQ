---
type: integration
status: researching
owner: AI
updated: 2026-12-05
tags: [integration]
---

# Integration - Hosting

> **Status: researching.** Wave 1 research of 2026-12-05 ([[Technical Research Plan]]). Facts below are sourced; anything marked **Proposal** waits for the owner. Not a specification until `locked`.

## 1. Snapshot

- **Need:** Hosting ([[Research Report#7a. Requirements coverage (Prescribed mode)|R22]])
- **Free primary option:** Azure for Students VM, India region (Docker Compose); no card needed ([[Decision Log]] 2026-12-04)
- **Fallback:** Local `docker compose up`
- **Catch:** $100 student credit runs out; India region must be allowed on the student subscription ⚠; Indian region needed [[Research Report#^src-8|8]]
- **Evidence:** [[Sources#^src-180|180]]–[[Sources#^src-184|184]]
- **Used by:** [[R22 Mobile-First Auditable Scalable|R22]]

## 2. What we need from it

- One public HTTPS host for the FastAPI API, PostgreSQL + PostGIS, and the React/Vite web build ([[Decision Log]] 2026-12-04, stack row).
- A public URL for payment and SMS-gateway webhooks: Razorpay rejects localhost and tunnel domains such as `ngrok.io` [[Sources#^src-179|179]] ([[Integration - Payments]]).
- Data held in India ([[Compliance Rules Register#CR-09 Data stored in India|CR-09]]).
- Up from the 21 Dec prototype through the finals on 23–24 Jan 2027 [[Sources#^src-178|178]] on the $100 credit.
- The AI worker runs on dev-laptop CPUs, not on the host ([[Decision Log]] 2026-12-04).

## 3. Chosen provider and why

**Azure for Students** ([[Decision Log]] 2026-12-04).

- $100 credit for 12 months [[Sources#^src-181|181]]; no credit card needed; renewable each year while a student [[Sources#^src-180|180]].
- Free for 12 months on top of the credit: 750 h each of B1s, B2pts v2 and B2ats v2 burstable VMs, and 750 h of **Azure Database for PostgreSQL Flexible Server, Burstable B1MS** with 32 GB storage [[Sources#^src-180|180]].
- The managed PostgreSQL service supports **PostGIS** (3.6.4 on PostgreSQL 14–18) [[Sources#^src-184|184]], which [[Integration - Maps and Distance]] needs.

## 4. Limits, quotas and cost

Linux pay-as-you-go prices, Central India, USD per hour [[Sources#^src-183|183]]; sizes [[Sources#^src-182|182]]:

| VM | vCPU / RAM | $ / hour | $ / month at 730 h (our arithmetic) | Months on $100 |
|---|---|---|---|---|
| Standard_B2ls_v2 | 2 / 4 GiB | 0.0448 | 32.70 | ~3.0 |
| Standard_B2s_v2 | 2 / 8 GiB | 0.0896 | 65.41 | ~1.5 |
| Standard_B2s | 2 / RAM not verified | 0.0448 | 32.70 | ~3.0 |
| Standard_B2ms | 2 / RAM not verified | 0.0896 | 65.41 | ~1.5 |

- Disk, public IP and bandwidth costs come on top; not researched yet.
- When the credit is used up or 12 months pass, the subscription is cancelled [[Sources#^src-181|181]]; the offer page says products are disabled unless you move to pay-as-you-go [[Sources#^src-180|180]]. Either way the demo goes down.
- One Azure for Students account per person [[Sources#^src-180|180]], so four team members means up to four separate credits.
- vCPU quota is set per subscription, per region and per VM family [[Sources#^src-204|204]]. No student-specific figure was found.

## 5. Account, keys and setup steps

_Steps only. Never put a key or password in the vault._

1. Activate Azure for Students with the college email (no card) [[Sources#^src-180|180]].
2. Check the subscription's **Allowed locations** policy and the B-family vCPU quota for Central India before creating anything (open question).
3. **Proposal:** create the PostgreSQL Flexible Server B1MS (free tier) in Central India and enable `postgis` [[Sources#^src-180|180]][[Sources#^src-184|184]].
4. **Proposal:** create one B2ls_v2 Linux VM in Central India, install Docker, run the API and web build with `docker compose`; point a DNS name at it and terminate TLS with a free certificate (reverse proxy not yet chosen).
5. Keep secrets in environment files on the VM only.
6. Set a budget alert on the subscription; stop the VM when not demoing.

## 6. Requests and responses we rely on

Not applicable: we use the Azure portal, not an Azure API.

## 7. Failure modes and fallback

| Failure | Handling |
|---|---|
| India regions not allowed on the student subscription | Unknown yet; would conflict with [[Compliance Rules Register#CR-09 Data stored in India\|CR-09]]. Ask before choosing another region |
| Credit runs out | Subscription cancelled [[Sources#^src-181\|181]]; a teammate's account takes over (redeploy from Compose) |
| VM down on demo day | Fallback: local `docker compose up` on a laptop; webhooks then need a permitted tunnel ([[Integration - Payments]]) |
| 4 GiB too small (API + OSRM) | Run OSRM elsewhere or use PostGIS straight-line distance ([[Integration - Maps and Distance]]) |

## 8. Licence and permission

_The event's terms require permission for third-party APIs and datasets ([[Rules]], T&C 06)._

- Azure for Students is an offer for students; it is for the team's own learning and project use. Terms of use not yet read in full.
- No organiser permission needed for hosting as far as known; not yet asked.

## 9. Open questions

- [ ] Is **Central India** (or South/West India) allowed on our Azure for Students subscription? No official answer found on 2026-12-05; check the subscription's Allowed locations policy once it exists.
- [ ] B-family vCPU quota in Central India for the student subscription.
- [ ] Owner: VM size. **Proposal:** B2ls_v2 (4 GiB, ~3 months on $100) plus the free PostgreSQL B1MS, which covers 21 Dec to the January finals; upgrade only if measured memory is short.
- [ ] Owner: managed PostgreSQL (free B1MS) vs PostgreSQL in Docker on the VM.
- [ ] Disk, public IP and egress prices for the chosen setup.
- [ ] Reverse proxy and TLS certificate for the public HTTPS URL.

## Sources

- [[Research Report#5. Data and APIs|Research Report §5]]
- [[03 Data and APIs]]
- [[Sources#^src-180|180]]–[[Sources#^src-184|184]]
