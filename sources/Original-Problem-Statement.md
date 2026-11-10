## DOMAIN **FINTECH** 

AI-Powered Debt Collections Platform for Banks and NBFCs 

###### **PS DEFINITION:** 

Recover-IQ offers a single, mobile-first platform that converts overdue-account data and field activity into actionable priorities (Risk Scoring) and coordinated recovery actions (Field and Digital Channels), offering true visibility at scale

###### **SHORT DESCRIPTION:** 

- Lenders still chase overdue accounts using spreadsheet-based allocation, delayed updates, limited visibility into field activity, inefficient field efforts, and poorly maintained data. These gaps result in slow recovery, high cost-to-collect, and compliance that is difficult to prove, while every delinquent account is treated alike. 

- The RecoverIQ platform addresses these challenges through a unified, real-time approach that supports field agents, managers, and executives. By maintaining one shared case record per delinquent account, RecoverIQ ensures that an agent, a call centre, or a digital nudge can act on a case from any channel, and the case belongs to the portfolio, not to a device or an agent. 

###### **RecoverIQ integrates three core functional pillars:** 

- Risk-Based Prioritisation & Channel Decision: Scores each overdue account, ranks the work queue by priority, and sends high-risk cases to skilled field agents and lower-risk cases to automated digital self-cure. 

- Field Enablement & Digital Self-Cure: Equips agents with a mobile-first worklist and case history, while SMS, WhatsApp, and email nudges with secure payment links resolve lower-risk cases without a visit. 

- Manager & Executive Visibility: Gives managers and executives one live view of recovery, with promise-to-pay tracking, escalation, and a complete audit trail. 

By unifying case data, field activity, digital engagement, and payment confirmation, RecoverIQ converts fragmented collections inputs into actionable intelligence, enabling evidence-based decisions and scalable, auditable recovery. 

###### **BUSINESS REQUIREMENT:** 



The business requirements for RecoverIQ must emphasize the combined value of integrating risk-based prioritisation, field and digital recovery, and manager-level visibility into one auditable system. The solution must be mobile-first, auditable, compliance-aware, and scalable from a branch pilot to a multi-region, multi-portfolio rollout. An AI-driven approach is encouraged, but rule-based logic is equally acceptable. 

###### **CORE FEATURES:** 

- Case Intake: The platform must load overdue accounts, including how long each has been overdue, into the system and create exactly one case per account without duplicates. 

- Risk Scoring: The system must calculate a dynamic score for every case, with reasons, using rulebased logic or AI, and rank the work queue by priority. 

- Channel Decision: The system must route high-risk cases to a field agent and low-risk cases to the digital self-cure track. 

- Allocation: The system must assign cases to agents based on agent proximity, performance, and risk, with support for reassignment and workload balancing. 

###### **Field & Digital Engagement** 

- Agent Mobile App: The application must give agents a prioritised worklist, full case history, and call and visit logs, with safe offline synchronisation for weak connectivity. 

- Digital Nudges: The platform must send SMS, WhatsApp, and email nudges with secure payment links while enforcing frequency caps and quiet hours. 

- Payments: The system must support on-the-spot payment capture or payment links and mark a case as paid only after confirmation from the payment gateway, preventing duplicate posting. Promise-to-Pay + Escalation: The system must track every promise to pay, automatically flag broken promises with the next action or manager escalation, and route disputes to the appropriate owner. 

###### **Visibility, Motivation & Learning** 

- Dashboards: The system must provide role-restricted dashboards showing collection rate, ageing, cost per recovery, agent performance, and live field activity. 

- Agent Motivation: The platform must offer a leaderboard and progress view for agents, with no fabricated rankings. 

- Learning Loop: The system must feed outcomes back into risk scores and next-best actions while remaining explainable and subject to manager review. 

###### **Compliance, Security & Audit** 

- Compliance + Audit: The platform must log every action and enforce contact-time and fairpractice rules. 

- Security + Privacy: The platform must apply least-privilege role-based access, encryption, masked customer data, and a data-retention policy. 

###### **Streamlined Recovery Execution** 

The application must maintain a single shared case record that both agents and managers can retrieve from separate sessions, with consistent status across agent, manager, and executive views. A case must never be shown as paid or closed until the payment system confirms the transaction. 

###### **EXPECTED OUTCOME:** 



A working, demonstrable prototype of a mobile-first recovery application that gives lenders, managers and field agents one trustworthy, auditable view of every overdue account, and shows how overdue cases can be prioritised, acted on and tracked from start to resolution. Teams should show a credible path from a small pilot to large-scale rollout, and how the solution builds trust, accountability and compliance into every step of the recovery process. One case. One trail. Full visibility. 

###### **PS :- FINTECH ESSENTIAL REQUIREMENTS** 



|**Essential**<br>**Requirements**|**Description**|
|---|---|
|**Case Intake**|Overdue accounts loaded into the system; exactly one case per<br>account, no duplicates.|
|**Risk Scoring**|Every case gets a score with reasons, using rule-based logic or AI,<br>and the queue is ranked by priority.|
|**Channel Decision**|High-risk cases go to field agents; low-risk cases go to the digital<br>self-care track.|
|**Case Allocation**|Cases allocated to agents by pin code and DPD (days past due) bucket, with reassignment and workload balance.|
|**Agent Mobile App**|Mobile-first app with a prioritised worklist, full case history, and a<br>call and visit log.|
|**Visit & Location Tracking**|Each visit is stamped with time and GPS location at check-in, so managers can verify field activity.|
|**Digital Nudges**|SMS, WhatsApp and email reminders with secure payment links,<br>plus frequency caps and quiet hours.|
|**Payment Collection**|On-spot capture or secure payment link, with an instant digital receipt to the borrower.|
|**Payment Confirmation**<br>|A case is marked paid only after the gateway confirms, with no double posting.|
|**Promise-to-Pay & Escalation**|Every promise tracked; a broken promise auto-flags the next action or the manager, and overdue promises are routed.|
|**Manager &**<br>**Executive Dashboards**|Live view of collection rate, ageing, cost per recovery, agent performance and field activity|
|**Offline Capability**|Works with weak connectivity; data is cached and syncs safely<br>when the signal returns.|
|**Simple**<br>**Permissions**|Role-based views (Agent vs Level-2 Manager vs Level-1 Manager vs<br>Executive) with masked customer data to prevent unauthorised<br>access.|
|**Audit &**<br>**Compliance**|Every action logged, with contact-time and fair-practice rulesenforced.|
|**Default**<br>**Classification**|A borrower with more amount of missed EMIs is flagged as a<br>default, and the rule is configurable.|
|**City & State Sentiment View**|Sentiment is aggregated by city and by state as well the<br>individual person, showing whether the full state’s repayment mood is positive or negative.|
|**Borrower Note**<br>**Capture**|The agent records the borrower’s actual statement (reason for non-payment, promised date, circumstances) in the borrower’s<br>own words, by typing or by voice. Speech-to-text works in<br>multiple local languages, and the note is saved to the case<br>with a time stamp.|

