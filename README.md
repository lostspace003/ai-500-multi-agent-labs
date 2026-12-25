# AI-500 labs: design multi-agent AI solutions on Azure

The hands-on labs for the AI-500 video course. Watch a lesson, then build the same thing yourself in Python.

- **Videos:** [AI-500 playlist on YouTube](https://www.youtube.com/playlist?list=PLH4LI4vzbbrA)
- **Full course on Udemy:** [AI-500: designing and implementing multi-agent AI solutions](https://www.udemy.com/course/ai-500-designing-and-implementing-multi-agent-ai-solutions-r/)
- **Gennoor Learning Studio:** [gennoor.com/studio/ai-500](https://www.gennoor.com/studio/ai-500)

## Start here

1. Read [Before you start](Before%20you%20start.pdf): the accounts, tools and Azure resources the labs use.
2. Select **Code**, then **Download ZIP**, and unpack it. Where a guide says `labs/module-01`, it means the folder `module-1` here, and the same for the other modules.
3. Follow the lab guide in `module-1`, then go on in order. From lab 9 on, every part runs on your machine with sample files; the Azure steps are optional.

## The labs

Everything happens at Larkspur Mutual, an invented insurance company.

| Lab | You build | Lab guide | Demo guide |
|---|---|---|---|
| [1](module-1) | A durable claims agent: a bounded loop, function tools, plan and critique, checkpoints, forks, and a move from Agents v1 to v2 | [PDF](module-1/Module%201%20-%20Lab%20guide.pdf) | [PDF](module-1/Module%201%20-%20Demo%20guide.pdf) |
| [2](module-2) | A claims team: four specialists behind a coordinator, a compliance gate, parallel evidence with a quorum, retries and a circuit breaker | [PDF](module-2/Module%202%20-%20Lab%20guide.pdf) | [PDF](module-2/Module%202%20-%20Demo%20guide.pdf) |
| [3](module-3) | A team sized to the claim: a planner, a capability registry, handoff contracts, replanning and release metrics | [PDF](module-3/Module%203%20-%20Lab%20guide.pdf) | [PDF](module-3/Module%203%20-%20Demo%20guide.pdf) |
| [4](module-4) | A platform for partner agents: agent cards, a registry in Cosmos DB, shared claim state, broker isolation and conflict resolution | [PDF](module-4/Module%204%20-%20Lab%20guide.pdf) | [PDF](module-4/Module%204%20-%20Demo%20guide.pdf) |
| [5](module-5) | A policy-grade claims assessor: layered reasoning, prompt shields, guardrails, prompt versions and a regression gate | [PDF](module-5/Module%205%20-%20Lab%20guide.pdf) | [PDF](module-5/Module%205%20-%20Demo%20guide.pdf) |
| [6](module-6) | The claim tools as an estate: an MCP server on Container Apps with identity, resilience, health routing, validation and versions | [PDF](module-6/Module%206%20-%20Lab%20guide.pdf) | [PDF](module-6/Module%206%20-%20Demo%20guide.pdf) |
| [7](module-7) | Search that finds the right clause: indexing, a labelled question set, source routing, chunking and tuning | [PDF](module-7/Module%207%20-%20Lab%20guide.pdf) | [PDF](module-7/Module%207%20-%20Demo%20guide.pdf) |
| [8](module-8) | Safe memory for each policyholder: typed memories in Cosmos DB, ranking, a token budget, retention and isolation | [PDF](module-8/Module%208%20-%20Lab%20guide.pdf) | [PDF](module-8/Module%208%20-%20Demo%20guide.pdf) |
| [9](module-9) | One release system for eight agents: a dependency graph, contract checks, a pipeline, canary, environments and rollback | [PDF](module-9/Module%209%20-%20Lab%20guide.pdf) | [PDF](module-9/Module%209%20-%20Demo%20guide.pdf) |
| [10](module-10) | Least privilege for every agent: scoped identities, elevation, network paths, tenant checks, a key per broker and field filters | [PDF](module-10/Module%2010%20-%20Lab%20guide.pdf) | [PDF](module-10/Module%2010%20-%20Demo%20guide.pdf) |
| [11](module-11) | Fair, explainable and private decisions: bias checks, a fairness gate, explanations, redaction, EU processing and a review board | [PDF](module-11/Module%2011%20-%20Lab%20guide.pdf) | [PDF](module-11/Module%2011%20-%20Demo%20guide.pdf) |
| [12](module-12) | The agent lifecycle: an inventory, model retirements, quota tiers, chargeback, retirement and endpoint sunset | [PDF](module-12/Module%2012%20-%20Lab%20guide.pdf) | [PDF](module-12/Module%2012%20-%20Demo%20guide.pdf) |
| [13](module-13) | Observability: a trace waterfall, OpenTelemetry, structured logs, dashboards, alerts and behaviour drift | [PDF](module-13/Module%2013%20-%20Lab%20guide.pdf) | [PDF](module-13/Module%2013%20-%20Demo%20guide.pdf) |
| [14](module-14) | Evaluation of the whole claim: journeys, a calibrated judge, synthetic claims, a gold baseline and drift checks | [PDF](module-14/Module%2014%20-%20Lab%20guide.pdf) | [PDF](module-14/Module%2014%20-%20Demo%20guide.pdf) |
| [15](module-15) | The platform back within budget: model tiers, caches, digests, context budgets and service profiles | [PDF](module-15/Module%2015%20-%20Lab%20guide.pdf) | [PDF](module-15/Module%2015%20-%20Demo%20guide.pdf) |
| [16](module-16) | People in control: approval rules, Teams approvals, timeouts, reviewer checks and audit records | [PDF](module-16/Module%2016%20-%20Lab%20guide.pdf) | [PDF](module-16/Module%2016%20-%20Demo%20guide.pdf) |
| [17](module-17) | An incident turned into a fix: replay, root cause, faster detection, a runbook and a blameless postmortem | [PDF](module-17/Module%2017%20-%20Lab%20guide.pdf) | [PDF](module-17/Module%2017%20-%20Demo%20guide.pdf) |

## Which video goes with which lab

The module video shows every lesson of the lab in order. The topic videos are shorter and cover one subject each. [Full course, part 1](https://youtu.be/oOXjUxK20XQ), [part 2](https://youtu.be/CyWsXD0xjOc).

| Lab | Module video | Topic videos |
|---|---|---|
| 1 | [Module 1](https://youtu.be/e9hMdqRfqPE) | [The Production AI Agent Loop: Budgets and Stop Rules](https://youtu.be/eEK1fI_VYMQ)<br>[Foundry Agents v2 and the Responses API Explained](https://youtu.be/CIFT9BgzsSY)<br>[AI Agents That Check Their Own Work: Plan, Critique, Revise](https://youtu.be/eBBpfsfYPv0)<br>[AI Agent Memory and State: Checkpoint, Fork, Resume](https://youtu.be/3d1_NbNxdYg)<br>[Migrate Foundry Agents v1 to v2 Before Retirement](https://youtu.be/hHTf4Itp9eQ) |
| 2 | [Module 2](https://youtu.be/a71Dxd9xxcA) | [One AI Agent or a Team? Architectures Compared](https://youtu.be/YfKfHo7Pt8c)<br>[Hub-and-Spoke and Hierarchical AI Agent Teams](https://youtu.be/ZWlLDXWsgaw)<br>[Run AI Agents in Parallel, Even When One Is Slow](https://youtu.be/MphUme5yQMw)<br>[When AI Agents Fail: Retry, Circuit Breaker, Dead Letter](https://youtu.be/xd8bT-1Wlw8)<br>[LangGraph, LangChain and Hugging Face on Azure](https://youtu.be/L60wdYo4WIw) |
| 3 | [Module 3](https://youtu.be/NF0xIKMHgGw) | In the module video |
| 4 | [Module 4](https://youtu.be/JE30HuThFbQ) | In the module video |
| 5 | [Module 5](https://youtu.be/_boV6LsI_ko) | In the module video |
| 6 | [Module 6](https://youtu.be/1TYCfEh6hng) | In the module video |
| 7 | [Module 7](https://youtu.be/lhz5FJYQtE0) | In the module video |
| 8 | [Module 8](https://youtu.be/GXh75IVqrgM) | In the module video |
| 9 | [Module 9](https://youtu.be/4ErQDsXhNSM) | In the module video |
| 10 | [Module 10](https://youtu.be/VTyXNlD0CLs) | In the module video |
| 11 | [Module 11](https://youtu.be/-ixPq1dw0zI) | In the module video |
| 12 | [Module 12](https://youtu.be/C4Rte34Z2-Q) | In the module video |
| 13 | [Module 13](https://youtu.be/SsFBywO1zzE) | In the module video |
| 14 | [Module 14](https://youtu.be/E4xIe-127GA) | In the module video |
| 15 | [Module 15](https://youtu.be/Z4Dz3r9K8RA) | In the module video |
| 16 | [Module 16](https://youtu.be/VldLQaQrvN0) | In the module video |
| 17 | [Module 17](https://youtu.be/cLIf-xS-Dcw) | In the module video |

## Good to know

- Copy `.env.example` to `.env` and put your own values there. `.env` is never uploaded: `.gitignore` keeps it out.
- Use the model names in `.env.example`. They are the ones the labs were built with.
- The code signs in with `az login`, so it needs no keys. In lab 13 you can also send traces to Application Insights; that connection string goes in your `.env` only.
- Azure resources cost money while they exist. The guides end with the clean-up steps.
- All names, claims and policies are invented.

© Gennoor Tech. Use these files for your own learning. Please do not resell or republish them.
