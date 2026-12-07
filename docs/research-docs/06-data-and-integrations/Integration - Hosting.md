---
type: integration
status: reviewed
owner: AI
updated: 2026-12-07
tags: [integration]
---

# Integration - Hosting

> **Status: reviewed. Reopened 2026-12-07 for the web-hosting change ([[Decision Log]] 2026-12-07); relock after review.** Before that: **locked (2026-12-06, wave 5 grilling sitting, [[Decision Log]]).** Owner decisions are recorded below; questions only a teammate or an outsider can answer were moved out under the lock rule in [[Conventions]] §4. Change it only through that section's change process.

## 1. Snapshot

- **Need:** Hosting ([[Research Report#7a. Requirements coverage (Prescribed mode)|R22]])
- **Free primary option:** Azure for Students VM, India region (Docker Compose); no card needed ([[Decision Log]] 2026-12-04)
- **Web app:** Vercel, from `web/` on `main`, at `https://recover-iq-nine.vercel.app/` (the link in the deck; [[Decision Log]] 2026-12-07)
- **Fallback:** Local `docker compose up`
- **Catch:** $100 student credit runs out; India region must be allowed on the student subscription ⚠; Indian region needed [[Research Report#^src-8|8]]
- **Evidence:** [[Sources#^src-180|180]]–[[Sources#^src-184|184]]
- **Used by:** [[R22 Mobile-First Auditable Scalable|R22]]

## 2. What we need from it

- One public HTTPS host for the FastAPI API and PostgreSQL + PostGIS ([[Decision Log]] 2026-12-04, stack row). The React/Vite web build is served by Vercel instead, because the deck already links to it ([[Decision Log]] 2026-12-07).
- A public URL for payment and SMS-gateway webhooks: Razorpay rejects localhost and tunnel domains such as `ngrok.io` [[Sources#^src-179|179]] ([[Integration - Payments]]).
- Data held in India ([[Compliance Rules Register#CR-09 Data stored in India|CR-09]]).
- Up from the 21 Dec prototype through the finals on 23–24 Jan 2027 [[Sources#^src-178|178]] on the $100 credit, without stopping, because judges open the hosted site at times we do not know ([[Decision Log]] 2026-12-07).
- The AI worker runs on dev-laptop CPUs, not on the host ([[Decision Log]] 2026-12-04).

## 3. Chosen provider and why

**Azure for Students** ([[Decision Log]] 2026-12-04).

- $100 credit for 12 months [[Sources#^src-181|181]]; no credit card needed; renewable each year while a student [[Sources#^src-180|180]].
- Free for 12 months on top of the credit: 750 h each of B1s, B2pts v2 and B2ats v2 burstable VMs, and 750 h of **Azure Database for PostgreSQL Flexible Server, Burstable B1MS** with 32 GB storage [[Sources#^src-180|180]].
- The managed PostgreSQL service supports **PostGIS** (3.6.4 on PostgreSQL 14–18) [[Sources#^src-184|184]], which [[Integration - Maps and Distance]] needs.

**Vercel, for the web app only** ([[Decision Log]] 2026-12-07). Facts from the owner, 2026-12-07:

- The project is already live at `https://recover-iq-nine.vercel.app/`, and the deck links to it.
- It builds from the `main` branch of the team repository; any change in `web/` redeploys it.
- It serves static files only. No borrower data is stored there; all data stays on the India-region VM ([[Compliance Rules Register#CR-09 Data stored in India|CR-09]]).
- Plan terms, build limits and the project's settings (root directory, single-page-app rewrites) have not been read; Build Plan `T-15`.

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
2. Check the subscription's **Allowed locations** policy and the B-family vCPU quota for Central India before creating anything ([[Build Plan]] T-01).
3. Run PostgreSQL with PostGIS in Docker on the VM, in the same `docker compose` file, with a nightly `pg_dump` (decided 2026-12-06; the free managed B1MS is not used).
4. Create one B2ls_v2 Linux VM in Central India, install Docker, and run the API, PostgreSQL and **Caddy** with `docker compose`. Caddy gets a Let's Encrypt certificate for the team's student domain [[Sources#^src-217|217]] (fallback: a DuckDNS name; the Azure `cloudapp` name is not relied on [[Sources#^src-218|218]][[Sources#^src-219|219]]). Decided 2026-12-06.
5. Keep secrets in environment files on the VM only.
6. Set a budget alert on the subscription. Before 21 Dec, stop the VM when not in use; from 21 Dec until the results, keep it running and check weekly that the hosted site loads data (Build Plan `T-16`, [[Decision Log]] 2026-12-07).
7. Allow the Vercel origin (and `localhost` for development) in the API's CORS setting. The web app sends bearer tokens, not cookies ([[API Contracts#1. Conventions]]), so no cross-site cookie is needed.

## 6. Requests and responses we rely on

Not applicable: we use the Azure portal, not an Azure API.

## 7. Failure modes and fallback

| Failure | Handling |
|---|---|
| India regions not allowed on the student subscription | Unknown yet; would conflict with [[Compliance Rules Register#CR-09 Data stored in India\|CR-09]]. Ask before choosing another region |
| Credit runs out | Subscription cancelled [[Sources#^src-181\|181]]; a teammate's account takes over (redeploy from Compose) |
| VM down on demo day | Fallback: local `docker compose up` on a laptop; webhooks are replayed from saved payloads, since no tunnel is used ([[Integration - Payments]]) |
| VM down while judges open the hosted site (21 Dec to the results) | The Vercel page loads but shows no data. The weekly check (Build Plan `T-16`) catches it; restart the VM, or redeploy on a teammate's subscription and point the domain there |
| 4 GiB too small (API + OSRM) | Run OSRM elsewhere or use PostGIS straight-line distance ([[Integration - Maps and Distance]]) |

## 8. Licence and permission

_The event's terms require permission for third-party APIs and datasets ([[Rules]], T&C 06)._

- Azure for Students is an offer for students; it is for the team's own learning and project use. Terms of use not yet read in full.
- No organiser permission needed for hosting as far as known; not yet asked.

## 9. Open questions

- [x] India region allowed on our subscription, and the B-family quota: readable only inside the subscription. **Team task** in [[Build Plan]] §3 (create the subscription, read Allowed locations and quota). If India is not allowed, stop and ask before choosing a region ([[Compliance Rules Register#CR-09 Data stored in India|CR-09]]).
- [x] VM size: **B2ls_v2** (4 GiB); upgrade only if measured memory is short (decided 2026-12-06).
- [x] Database: PostgreSQL + PostGIS **in Docker on the VM**, nightly `pg_dump` (decided 2026-12-06).
- [x] Disk, public IP and egress prices: **team task**, read from the Azure pricing calculator for this setup when the VM is created, and checked against the credit.
- [x] Reverse proxy and TLS: **Caddy** with automatic Let's Encrypt on the team's student domain; DuckDNS as fallback (decided 2026-12-06).
- [x] Where the web app is served: **Vercel**, from `web/` on `main`, because the deck links to `https://recover-iq-nine.vercel.app/`; the VM keeps the API and data (decided 2026-12-07). Vercel's plan terms and project settings: **team task** `T-15`.

## Sources

- [[Research Report#5. Data and APIs|Research Report §5]]
- [[03 Data and APIs]]
- [[Sources#^src-180|180]]–[[Sources#^src-184|184]]
