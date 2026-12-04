# RecoverIQ web (frontend prototype)

Manager and executive web dashboard for RecoverIQ. Frontend only: no backend yet, and all data is synthetic (`src/data/mock.ts`).

## Run

```
cd web
npm install
npm run dev
```

Open http://localhost:5173.

## Screens

| Route | Screen | Requirements shown |
|---|---|---|
| `/` | Portfolio overview: KPIs, collected vs billed, ageing, broken PTPs, sentiment by state | R12, R19 |
| `/queue` | Ranked case queue with score reasons and field/digital routing | R1, R2, R3, R4 |
| `/cases/:id` | Case detail: score reasons, activity trail, payment, compliance checks. Click "Send reminder" twice to see the Compliance Guard block | R2, R9, R10, R11, R15, R21 |
| `/field` | Field activity map, agents' sync status, agent app (offline outbox) | R5, R6, R7, R20 |
| `/compliance` | RBI rules, blocked actions, hash-chained audit log | R15, R16, D1 |
| `/agents` | Difficulty-adjusted leaderboard from confirmed payments | R13 |

Stack: React 18, Vite, TypeScript, Recharts, lucide-react.
