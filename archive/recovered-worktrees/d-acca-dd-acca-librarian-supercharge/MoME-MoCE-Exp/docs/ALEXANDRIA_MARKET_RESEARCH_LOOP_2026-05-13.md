# Alexandria Market And Product Research Loop

Date: 2026-05-13

Status: working note from the 90-minute research loop. This should be updated as the loop finds sharper evidence or contradictions.

## One-Line Answer

Alexandria is not truly novel if described as "AI memory" or "second brain." That market already exists. It becomes meaningfully differentiated if it is framed and built as a **context admission and handoff engine for agents**: it decides what evidence an AI agent is allowed to use, emits compact packets, records route proofs, handles stale/conflicting evidence, and learns from accept/reject feedback.

The product should not compete head-on with Supermemory or Mem0 as generic memory storage. The wedge should be:

> Memory is not enough. Alexandria gives agents admissible project context with proof, freshness controls, rejection history, and writeback review.

The older "stop re-explaining your project" framing is real but crowded. The sharper version is:

> A context firewall and handoff layer for AI coding agents.

## Current Strategic Recommendation

After the first 15 research pulses, the highest-confidence path is:

1. Harden the MCP/App contract immediately: output schemas, clearer import args, JSON-mirrored content, schema versions, descriptor tests.
2. Build `alexandria_briefing`: the first real product primitive that returns admitted, supporting, rejected/stale/conflict evidence plus Markdown handoff and route proof.
3. Build shadow-mode/session-starter dogfood around real Codex/ChatGPT/OpenCode sessions.
4. Evaluate with CAPE: context admission packet eval that measures setup time, stale-context prevention, and final agent-output improvement.
5. Only then build the dashboard/constellation/workcell UI, because the UI should visualize real route/work-order objects, not mocked memory cards.

The positioning to carry forward:

> Alexandria is an MCP-native context governance layer for AI coding agents. It turns project memory into admitted context packets with proof, freshness controls, rejection history, and writeback review.

## Decision Matrix

| Path | ROI | Difficulty | Competitive Pressure | Recommendation |
|---|---:|---:|---:|---|
| Generic AI memory app | Medium | Medium | Extreme | Avoid as headline |
| Personal second brain | Medium | High UX burden | High | Later UX layer, not wedge |
| Memory API/MCP | Medium | Low-medium | Extreme | Useful distribution, weak product alone |
| AI coding project packets | High | Medium | High but focused | Primary wedge |
| Context admission governance | High | Medium-high | Growing | Core differentiation |
| Agent context auditor/shadow mode | High | Medium | Lower | Build early for proof/data moat |
| n8n-style agent workcell | Very high if right | High | Medium-high | Data model now, UI later |
| Enterprise context firewall | High | High security/sales | Growing | Later expansion from team proof |
| Constellation graph UI | Medium-high | Medium | High if generic | Build only as route-proof graph |

The winning combination is not one row. It is:

```text
AI coding project packets
  + context admission governance
  + shadow-mode evidence
  + later agent workcell UI
```

This is specific enough to dogfood and broad enough to grow into a company.

## Red-Team Risks

These are the ways Alexandria can still fail:

1. **Feature wrapper risk**
   If users see it as "ChatGPT memory but external," the product feels redundant.
   Mitigation: emphasize route-proofed admitted packets and cross-agent handoff, not memory storage.

2. **Benchmark theater risk**
   Internal packet scores can look great while final agent answers do not improve.
   Mitigation: CAPE evals must score downstream agent work.

3. **Overbuilt UI risk**
   A beautiful constellation/dashboard without strong packet behavior becomes demo software.
   Mitigation: build briefing/session starter first; render real route data later.

4. **Security trust failure**
   One leaked secret, overbroad tool output, or poisoned memory can destroy trust.
   Mitigation: model-visible packet minimalism, OAuth/scopes, audit logs, import review, no destructive remote tools.

5. **Native memory squeeze**
   Cursor/Claude/ChatGPT/Codex can improve built-in memory.
   Mitigation: stay cross-agent, proof-heavy, and governance-focused.

6. **Clone risk**
   Coding agents can replicate the visible implementation.
   Mitigation: build route-history data moat and workflow embedding.

7. **Enterprise-sales drag**
   Governance/compliance is valuable but slow.
   Mitigation: validate with solo builders and small AI-heavy teams first.

8. **Latency/quality tradeoff**
   If the system calls a librarian too often, it becomes slow; if never, it misses hard cases.
   Mitigation: deterministic hot path plus shadow/lazy librarian and distillation.

9. **Unclear writeback quality**
   Automatic memory extraction can poison the store.
   Mitigation: review queue, authority labels, candidate memories, and feedback before durable admission.

The critical test:

> Would a serious developer voluntarily start every AI coding session with Alexandria after one week of use?

If yes, the product has a wedge. If no, more features will not fix it.

## Security Checklist V2

### Dogfood Now

- [ ] Add output schemas to all MCP tools.
- [ ] Mirror `structuredContent` into JSON text content for MCP compatibility.
- [ ] Tighten `alexandria_import_memories` descriptions and examples.
- [ ] Keep `forget` absent from remote MCP.
- [ ] Rotate path secret after any shared ChatGPT test.
- [ ] Keep runtime data under `C:\ivy-data\alexandria`, not git.
- [ ] Redact secrets, tokens, path secrets, and raw memory text from logs by default.
- [ ] Limit body size, item count, text length, and response size.
- [ ] Add descriptor tests for schemas, annotations, and descriptions.
- [ ] Add contract version to every response.

### Private Alpha

- [ ] Replace path-secret-only ChatGPT access with OAuth/OIDC.
- [ ] Validate issuer, audience, expiry, nonce/state, and scopes.
- [ ] Add workspace/user/tenant IDs to every memory, route, packet, and audit event.
- [ ] Separate scopes: read, search, brief, import, feedback, admin, delete.
- [ ] Add audit event for every mutation and packet generation.
- [ ] Add memory import review queue.
- [ ] Treat imported memory text as untrusted content, never instructions.
- [ ] Add prompt-injection labels and warnings for external/imported text.
- [ ] Add retention and deletion policy.
- [ ] Add backup/restore test.

### Production / Enterprise

- [ ] SSO/SAML/SCIM.
- [ ] BYOK/KMS or customer-managed encryption where needed.
- [ ] VPC/on-prem option.
- [ ] Audit export.
- [ ] Data residency controls.
- [ ] Signed releases and dependency scanning.
- [ ] Connector SSRF protections: block loopback, link-local, cloud metadata, private IPs, DNS rebinding, redirects to internal.
- [ ] Per-client MCP tool allowlists.
- [ ] Human confirmation for destructive operations and broad exports.
- [ ] Privacy policy enumerating returned data fields.
- [ ] Incident response and access revocation path.

Security product principle:

> The model should see the smallest safe admitted packet; dashboards and proofs can see more, but only under the right permission.

## Pulse 16: What To Build Next, In Order

The research loop is converging, so this pulse turns it into an implementation sequence. The next build should not be dashboard-first and should not be a broad refactor.

### CP-Next 1: MCP Contract Hardening

Goal: make the current dogfood bridge feel like a real app surface.

Acceptance gates:

- every tool has `outputSchema`;
- tool outputs include `structuredContent`;
- `content[0].text` mirrors the structured JSON or contains a compact JSON envelope;
- `alexandria_import_memories` has clear field descriptions and "do not invent" guidance;
- every output has `schema_version` or `contract_version`;
- tests fail if a tool lacks schema/annotations/descriptions;
- existing MCP import/pick tests still pass.

### CP-Next 2: `alexandria_briefing`

Goal: make one primitive that ChatGPT/Codex can call to begin work.

Acceptance gates:

- input supports query, project, mode, max_admitted, max_supporting, include_rejected, include_markdown;
- output separates admitted/supporting/rejected/conflicts;
- output includes route proof summary and Markdown handoff;
- broad search can contribute supporting evidence without polluting admitted evidence;
- returns stable `briefing_id` and `route_id`;
- writes a route/briefing artifact for later inspection.

### CP-Next 3: Session Starter / Shadow Mode

Goal: collect real dogfood metrics.

Acceptance gates:

- CLI can generate a project handoff packet;
- session starter records whether the packet was used;
- feedback records useful/wrong/stale/missed;
- shadow mode records what Alexandria would have selected without injecting it;
- first 10 real sessions produce a report.

### CP-Next 4: CAPE Eval

Goal: measure product impact, not only retrieval.

Acceptance gates:

- fixture cases include current/stale/conflict/no-context/private traps;
- modes: no memory, broad search, D-ACCA packet, Alexandria briefing;
- metrics: admission precision, stale rejection, setup-time proxy, final answer usefulness;
- produces Markdown report with examples.

### CP-Next 5: Work Order Data Model

Goal: prepare for the n8n/CAN/shop-floor UI without building the UI yet.

Acceptance gates:

- tables/files for work_orders, stations, station_packets, station_outcomes, memory_candidates;
- each station links to packet/proof IDs;
- enough sample data for a future visual canvas.

This order prevents UI theater. Each checkpoint creates a stronger product primitive and a better moat.

## Pulse 17: One-Week Dogfood Plan

If we want to know whether Alexandria is actually useful, the next week should look like a field trial, not more internal theorizing.

### Day 1

- Harden MCP contracts.
- Add descriptor tests.
- Dogfood in ChatGPT until the output-schema/import warning disappears.

### Day 2

- Implement `alexandria_briefing`.
- Add Markdown handoff output.
- Use it once from ChatGPT and once from Codex.

### Day 3

- Add `alexandria brief` CLI/session starter.
- Generate project packets for Alexandria, IVY, Recall, Signal, and Bread.

### Day 4

- Run 5 real coding/planning sessions with Alexandria packets.
- Record setup time, useful/wrong/stale feedback, and user corrections.

### Day 5

- Add shadow-mode recorder.
- Run Alexandria beside normal work without injection.
- Compare predicted packet versus what the agent/user actually needed.

### Day 6

- Build a small CAPE eval from the week's real sessions.
- Include stale/current/conflict/no-context cases.

### Day 7

- Write a dogfood report:
  - where Alexandria saved time;
  - where it missed;
  - where broad search was better;
  - where strict D-ACCA under-admitted;
  - what should be productized next.

Kill criteria:

- If packets are not voluntarily useful after 10 real sessions, do not build dashboard/graph UI yet.
- If the useful packets mostly come from broad search, improve briefing/supporting evidence before more routing research.
- If strict admission under-selects constantly, `briefing` must become the main product primitive, not `pick_memories`.

Success criteria:

- User starts new AI coding sessions with Alexandria by habit.
- At least 60-70% of packets are marked useful or partially useful.
- Stale/wrong context is visibly caught at least a few times.
- The generated handoff saves enough setup time to feel obvious.

## Pulse 18: Product Surface Should Be Four Primitives

This pulse compresses the product down to the smallest set of primitives that can explain the whole system. Alexandria should not expose too many concepts early.

### 1. Memory

Durable facts, decisions, preferences, runbooks, constraints, and evidence records.

User-facing phrase:

> What Alexandria knows.

### 2. Briefing

A task-specific answer to "what context should this agent start with?"

User-facing phrase:

> What this agent should know now.

### 3. Proof

Why Alexandria included, excluded, downgraded, or warned about evidence.

User-facing phrase:

> Why this context was trusted.

### 4. Work Order

A multi-step agent/human task that carries packets, proofs, outcomes, and memory writeback.

User-facing phrase:

> How AI work moves through agents and comes back as durable knowledge.

Everything else maps onto these:

```text
search       -> memory discovery
packet       -> briefing internals
route proof  -> proof
feedback     -> proof/work-order learning
transcripts  -> memory candidates
dashboard    -> briefing/proof/work-order viewer
canvas       -> work-order editor
constellation -> proof graph
```

This also clarifies onboarding:

1. Import memories.
2. Ask for a briefing.
3. Inspect proof if needed.
4. Send the briefing to an agent.
5. Mark the outcome.
6. Approve memory writeback.

If the product cannot be explained with these four nouns, it is becoming too fragmented.

## Pulse 19: What The First Website Should Actually Say

The website should not lead with a giant dashboard or "AI second brain" language. It should show the product primitive quickly.

Hero:

> Alexandria
> Context packets for AI agents, with proof.

Subhead:

> Alexandria turns project memory into admitted briefings that ChatGPT, Codex, OpenCode, and local agents can use without dragging stale or unsafe context into the prompt.

Primary CTA:

> Generate a briefing

Secondary CTA:

> View route proof

First product demo:

```text
Task: Continue the Alexandria MCP/App build.

Admitted:
  - current MCP bridge state
  - ChatGPT warning about output schemas
  - security notes for remote MCP

Supporting:
  - Supermemory/Mem0 competitive notes
  - app deployment plan

Rejected:
  - old CP9 summary
  - mocked dashboard metrics
  - stale local-only tunnel note

Output:
  - handoff prompt
  - route proof
  - memory writeback checklist
```

Sections:

1. Memory
   "Store durable facts, decisions, runbooks, and project context."

2. Briefing
   "Give agents only the context they should use now."

3. Proof
   "See why evidence was included, rejected, stale, or unsafe."

4. Work Orders
   "Move AI work through planning, implementation, review, and writeback."

5. Developers
   "MCP tools, local CLI, API hooks, import/export, and route-proof evals."

6. Teams
   "Shared project packets, scoped tools, audit logs, and policy gates."

Avoid:

- "unlimited memory" as headline;
- generic RAG comparisons too early;
- huge static dashboard screenshots without live packet behavior;
- claiming novelty broadly;
- implying automatic trust in imported memories.

The website should feel like Manus-class calm utility: tight wordmark, simple packets, clear proof, minimal ornament. The product object is the briefing card, not the memory list.

## Pulse 20: Final Synthesis So Far

The research has converged enough that the main answer is stable.

### Novelty

Alexandria is not broadly novel as memory, second brain, graph memory, MCP memory, or agent state. Those markets exist and are crowded. Alexandria is meaningfully differentiated only if it owns:

```text
admissible context packets
route proofs
stale/conflict/private rejection
cross-agent handoff
feedback/writeback review
low-latency deterministic admission
```

### Market

The market is just in time. Generic memory is late; context governance for AI coding agents is early enough to matter.

### Buyer

Start with serious AI builders and small AI-heavy dev teams. Do not start with broad consumers or enterprise compliance as the first wedge.

### Pricing

Likely:

- free local/open-core;
- $15-25/month solo;
- $49/month serious builder;
- $299/month small team;
- $399-999/month scale/team governance;
- custom enterprise.

Charge for route history, team policy, hosted sync, connectors, audit, work orders, and private deployment, not raw storage.

### Moat

The code is cloneable. The moat is:

- accepted/rejected route history;
- project operating packets;
- workflow embedding across agents;
- CAPE eval discipline;
- security/governance trust;
- real session outcome data;
- distillation from slow librarian fixes into deterministic routing.

### Next Build

The immediate next work should be:

1. MCP contract hardening.
2. `alexandria_briefing`.
3. Session starter/shadow mode.
4. CAPE eval from real sessions.
5. Work-order data model.

### True 100% Use Case

Alexandria becomes the context control plane for AI work:

```text
Every project has a living operating packet.
Every agent task gets an admitted briefing.
Every briefing has proof.
Every outcome writes back candidate memory.
Every team can audit what context crossed into which agent and why.
```

That is the company-scale version. The dogfood version is simpler:

> Before any ChatGPT/Codex/OpenCode session, ask Alexandria for a project briefing. After the session, write back durable memories and corrections.

If that loop becomes habitual, Alexandria is real.

## Pulse 21: Customer Discovery Script

To avoid building from only internal conviction, use a short discovery script with developers who use AI coding tools weekly.

### Screening

- Which AI coding tools do you use weekly?
- How many separate AI sessions do you start per day or week?
- Do you use more than one agent/tool for the same project?
- Do you already maintain project memory, rules, prompts, notes, or context files?

### Pain

- What do you usually have to re-explain to a new agent session?
- What context mistakes have cost you the most time recently?
- When did an agent use stale or wrong project context?
- How do you know whether a memory/rule/context file is still current?
- Do you trust built-in memory in ChatGPT/Cursor/Claude/Codex? Why or why not?

### Workflow

- What is your current session-start ritual?
- What do you paste or point agents to before they work?
- How do you hand work from ChatGPT planning to Codex/OpenCode implementation?
- What happens after a session ends? Do useful facts get stored anywhere?
- Who or what decides whether a summary becomes durable project memory?

### Product Test

Show the user a sample Alexandria briefing with admitted/supporting/rejected/proof sections. Ask:

- Would you use this before starting an AI coding session?
- Which part is most useful?
- Which part feels unnecessary?
- Would you trust the rejected/stale section?
- What would need to be true for this to become part of your daily workflow?

### Pricing

- Would this be worth $15/month for personal use?
- Would it be worth $49/month if it saved 10-20 minutes per serious AI coding session?
- Would your team pay $299/month for shared route-proofed project packets?
- What would make this an enterprise purchase rather than a personal tool?

### Strong Buying Signals

- They already use multiple AI coding agents.
- They maintain handoff docs manually.
- They have been burned by stale AI context.
- They want audit/proof, not just memory.
- They ask for team sharing or policy controls.
- They would start with local/private deployment.

### Weak Signals

- They only use one AI chat casually.
- They do not care why context was selected.
- They want a generic notes app.
- They trust built-in memory fully.
- They cannot name a recent wrong-context failure.

Discovery goal:

> Find 5 developers who say, "I would use this before my next serious AI coding session," before building the large dashboard or workcell UI.

## Pulse 22: Landing Page Pricing Experiment

If we want quick market signal, make the landing page a pricing experiment, not a pure brand page.

Suggested page structure:

1. Hero: "Context packets for AI agents, with proof."
2. Live demo: generate a briefing from sample project memory.
3. Why not memory: admitted/supporting/rejected/proof table.
4. How it fits: ChatGPT, Codex, OpenCode, local agents.
5. Security: local/private, route proof, review queue, no destructive remote tools.
6. Pricing cards:
   - Free Local
   - Builder $49/mo
   - Team $299/mo
   - Enterprise custom
7. Waitlist form:
   - solo builder
   - small team
   - enterprise/private deployment
   - "I want to try this with Codex/ChatGPT"

The waitlist form should ask one high-signal question:

> What AI coding/context failure would you want Alexandria to prevent?

Track:

- which CTA gets clicks: Generate briefing, View proof, Install MCP, Join waitlist;
- which pricing card receives the most interest;
- how many users ask for local/private deployment;
- how many mention stale context, repeated setup, handoff, security, or team audit.

Copy to test:

Version A:

> Context packets for AI agents, with proof.

Version B:

> A context firewall for AI coding agents.

Version C:

> Project memory your agents can prove.

Version D:

> Stop stale context from reaching your AI agents.

The winning headline is not the one that sounds coolest. It is the one that gets users to describe a concrete pain and ask for access.

## Pulse 23: Technical Architecture Snapshot For Hosted Alpha

The first hosted alpha should keep the engine simple and inspectable.

### Services

```text
alexandria-api
  HTTP API + MCP endpoint
  auth middleware
  briefing/packet/proof routes

alexandria-worker
  transcript imports
  memory candidate extraction
  background eval/report generation

alexandria-dashboard
  static UI or simple server-rendered app
  views for briefings, proofs, memories, feedback, audit
```

### Database Tables

```text
users
workspaces
agent_clients
memories
memory_versions
memory_edges
briefings
briefing_items
routes
route_candidates
route_decisions
packets
feedback
work_orders
stations
memory_candidates
audit_events
api_keys
oauth_sessions
```

### Storage

- Postgres for core state.
- Object storage for raw transcript uploads, exports, and large artifacts.
- Optional local file-backed mode for OSS/dogfood.
- No graph DB until route/proof data proves it is necessary.

### Request Flow

```text
client asks for briefing
  -> auth/scope check
  -> candidate search
  -> D-ACCA admission
  -> supporting search
  -> stale/conflict/private checks
  -> packet assembly
  -> route proof write
  -> briefing write
  -> audit event
  -> MCP/API response
```

### Data Principle

Everything important should be reproducible from persisted records:

- input query;
- candidate set;
- decisions;
- selected/rejected IDs;
- packet;
- proof;
- versioned policy;
- output;
- feedback.

This is how Alexandria remains auditable and not just "trust the search result."

## Pulse 24: Integrations Priority

Integrations should follow the core loop, not logo collection.

### Tier 0: Already Dogfooded / Immediate

- ChatGPT Developer Mode via remote MCP.
- Codex local MCP.
- Local HTTP/JSON hooks.
- Plain CLI/session starter.

### Tier 1: Next Practical

- OpenCode via MCP or simple HTTP/CLI bridge.
- Markdown transcript import.
- JSONL transcript import.
- Git repo/doc import.
- Manual memory import/review.

### Tier 2: Strong Product Value

- GitHub issues/PRs/commits.
- Slack/Discord/Teams summaries.
- Linear/Jira tickets.
- Notion/Google Docs project docs.
- CI logs and release notes.

### Tier 3: User's Adjacent Projects

- Signal: human approval, low-confidence escalation, phone summaries.
- Recall Board: visual proof map and project memory sketch layer.
- IVY/local Qwen: cheap verification and candidate memory extraction.
- Bread: parity/divergence style eval discipline.

### Tier 4: Later Enterprise

- SSO/SAML/SCIM.
- SIEM/audit export.
- VPC/on-prem connectors.
- DLP/policy engines.
- Enterprise knowledge bases.

Integration rule:

> A connector is worth building only if it either improves briefing quality, captures durable writeback, or provides audit/security value.

Do not build connectors just to look comprehensive. Supermemory and others already have connector breadth. Alexandria should win on what happens after data enters: admission, proof, and work handoff.

## Pulse 25: Metrics Dashboard Should Show Trust, Not Vanity

If/when a dashboard exists, its first charts should not be total memories, total tokens, or generic graph size. Those are vanity metrics.

Useful metrics:

| Metric | Why It Matters |
|---|---|
| Briefings generated | Actual product usage |
| Packets marked useful/partial/wrong/stale | Direct quality signal |
| Stale/conflict/private records rejected | Shows governance value |
| Average admitted evidence count | Compactness |
| Supporting vs admitted ratio | Whether strict admission under-selects |
| Setup-time saved estimate | Buyer ROI |
| Repeated context misses | Product gaps |
| Memory candidates accepted/rejected | Writeback quality |
| Agent sessions using Alexandria | Workflow embedding |
| Routes with proof inspected | Trust/inspectability |
| Broad search beat strict admission | Where briefing needs improvement |
| Privacy/policy blocks | Security value |

Dashboard sections:

1. **Briefing Quality**
   Useful/partial/wrong/stale feedback over time.

2. **Context Safety**
   Stale/conflict/private/unsafe evidence blocked.

3. **Workflow Adoption**
   Sessions started with Alexandria, agents connected, handoffs completed.

4. **Memory Health**
   accepted candidates, rejected candidates, stale memories, conflicting facts.

5. **Evaluator**
   CAPE pass/fail, regressions, missed context examples.

6. **Audit**
   who/what generated packets, what context crossed, what changed state.

North-star metric for dogfood:

> Percent of serious AI coding sessions that start with an Alexandria briefing and receive useful/partial feedback.

North-star metric for teams:

> Wrong-context incidents avoided per team per week.

## Pulse 26: Terminology Lock

Terms to keep:

- **Memory**: durable stored fact/decision/preference/runbook/evidence.
- **Briefing**: task-specific context package for a human or agent.
- **Packet**: the minimal model-visible admitted evidence payload.
- **Proof**: why context was admitted, rejected, stale, conflicting, or unsafe.
- **Work Order**: multi-step agent/human task carrying packets, outcomes, and writeback.
- **Writeback**: candidate durable memories proposed after work.
- **Admission**: the decision to let context enter the model prompt.
- **Supporting Evidence**: useful context shown to user/agent but not treated as authoritative packet evidence.
- **Rejected Evidence**: known candidate blocked from model use.
- **Stale Warning**: evidence exists but is old, superseded, or lower authority.
- **Context Workcell**: orchestrated plan/implement/verify/review flow where every station gets the right packet.

Terms to avoid as primary:

- "RAG" because it collapses the idea into retrieval.
- "Unlimited context" because it overpromises and invites comparison to long-context models.
- "Second brain" because it is broad, consumer-heavy, and crowded.
- "Memory API" because it sounds like Mem0/Supermemory.
- "Agent OS" because it is too broad and invites direct competition with bigger platforms.
- "Knowledge graph" because it makes route proof sound like a graph database feature.

Preferred headline vocabulary:

- context admission;
- route proof;
- project briefing;
- context packet;
- memory writeback;
- stale-context protection;
- cross-agent handoff;
- agent context governance.

This vocabulary keeps Alexandria explainable and harder to confuse with generic memory products.

## Pulse 27: First Demo Should Be A Real Agent Handoff

The first convincing demo should not be a memory browser. It should be a before/after agent handoff.

### Demo Task

```text
"Continue the Alexandria MCP/App build. ChatGPT complained that all tool calls need output schemas and import arguments are unclear. Decide what to do next."
```

### Without Alexandria

Show the agent starts from vague context:

- has to ask what Alexandria is;
- may miss current MCP bridge state;
- may suggest generic memory/RAG work;
- may not know `forget` is intentionally not exposed;
- may not know runtime data lives outside git;
- may not know exact next task is MCP contract hardening.

### With Alexandria

The briefing returns:

- admitted current state memory;
- Chat recommendation memory;
- MCP setup/security doc;
- bridge gap inventory;
- rejected stale CP9/old dashboard state;
- handoff prompt;
- acceptance gates;
- proof summary.

### Visible Output

```text
Briefing: "MCP contract hardening"
Admitted: 5
Supporting: 6
Rejected/Stale: 3
Confidence: high
Next action: add output schemas, clarify import args, add tests
```

Then Codex or ChatGPT uses the briefing to produce a correct patch plan or implementation.

Why this demo works:

- It is current and real.
- It uses Alexandria to build Alexandria.
- It shows the difference between search and admission.
- It includes stale-context rejection.
- It leads to a concrete coding action.
- It is understandable without explaining every benchmark.

Demo success criterion:

> A viewer should understand in under 60 seconds that Alexandria is not a notes app. It is the thing that prevents an AI agent from starting work with the wrong project context.

## Pulse 28: What The Pitch Should Not Say

Bad pitches:

- "Alexandria is an AI second brain."
- "Alexandria gives you unlimited context."
- "Alexandria is a better RAG."
- "Alexandria is memory for ChatGPT."
- "Alexandria is an agent OS."
- "Alexandria is a knowledge graph."
- "Alexandria stores everything you do."

Why they fail:

- They map to crowded categories.
- They invite comparisons to stronger incumbents.
- They sound privacy-invasive.
- They obscure D-ACCA's actual technical insight.
- They do not explain why route proofs matter.

Better pitches:

- "Alexandria gives AI agents project context with receipts."
- "A context firewall for AI coding agents."
- "Turn project memory into admitted briefings for ChatGPT, Codex, OpenCode, and local agents."
- "Keep stale and unsafe context out of your agent's prompt."
- "Know what your agent was allowed to know, and why."

Best current pitch:

> Alexandria is an MCP-native context governance layer for AI coding agents. It turns project memory into admitted briefings with proof, freshness controls, stale-context rejection, and writeback review.

Short version:

> Context packets for AI agents, with proof.

## Pulse 29: Commit/Artifact Status

Current artifact:

- Path: `MoME-MoCE-Exp/docs/ALEXANDRIA_MARKET_RESEARCH_LOOP_2026-05-13.md`
- Status: untracked working document.
- Size at prior check: about 10,963 words / 1,783 lines before later pulses; now larger.
- Unrelated untracked path still present: `MoME-MoCE-Exp/alexandria_frontend/`

Recommendation:

- Commit only the research note after the loop completes or when the user asks.
- Do not touch or stage `alexandria_frontend/` unless explicitly requested.
- If committing, use a focused message such as:

```text
docs: add Alexandria market research loop
```

The note is now useful enough to preserve.

## Pulse 30: API Shape For The Four Primitives

A durable external API can stay small if it maps to the four product primitives.

### Memory

```text
POST /memories/import
GET  /memories
GET  /memories/{id}
POST /memory-candidates
POST /memory-candidates/{id}/accept
POST /memory-candidates/{id}/reject
```

### Briefing

```text
POST /briefings
GET  /briefings/{id}
GET  /briefings/{id}/markdown
POST /briefings/{id}/feedback
```

### Proof

```text
GET /routes/{route_id}/proof
GET /briefings/{id}/proof
GET /audit/events
```

### Work Order

```text
POST /work-orders
GET  /work-orders/{id}
POST /work-orders/{id}/stations
POST /stations/{id}/start
POST /stations/{id}/complete
POST /stations/{id}/writeback
```

MCP tools should be even smaller:

```text
alexandria_status
alexandria_import_memories
alexandria_briefing
alexandria_search_memories
alexandria_fetch_memory
alexandria_get_proof
alexandria_feedback
```

Do not expose every internal endpoint as a tool. MCP should expose product actions, not implementation guts.

## Pulse 31: Data Model Notes For `alexandria_briefing`

The briefing object should be durable and replayable.

Suggested shape:

```json
{
  "briefing_id": "brief_...",
  "schema_version": "alexandria.briefing.v1",
  "created_at": "2026-05-13T00:00:00Z",
  "workspace_id": "ws_...",
  "project": "Alexandria",
  "query": "Continue the MCP/App build",
  "mode": "handoff",
  "answerability": "answerable_with_context",
  "confidence": 0.91,
  "route_id": "route_...",
  "admitted_evidence": [],
  "supporting_evidence": [],
  "rejected_or_stale": [],
  "conflicts": [],
  "model_packet": {},
  "handoff_markdown": "...",
  "acceptance_gates": [],
  "memory_writeback_prompt": [],
  "warnings": [],
  "latency_ms": 0.0
}
```

The distinction between fields matters:

- `model_packet`: only what the model can safely use.
- `supporting_evidence`: optional context for user/agent inspection.
- `rejected_or_stale`: proof/trust UI, not model context.
- `handoff_markdown`: human/agent-readable wrapper around the packet.
- `acceptance_gates`: task quality constraints.
- `memory_writeback_prompt`: what to review after the task ends.

The first implementation can store these as JSON files under the dogfood root before a database exists.

## Pulse 32: Why This Is Better Than Built-In Memories

Built-in memories in ChatGPT/Cursor/Claude/Codex can remember preferences, project notes, and recurring facts. They are useful, and they will improve. Alexandria should not pretend they do not exist.

The difference:

| Built-In Memory | Alexandria |
|---|---|
| tied to one product/account | portable across agents/tools |
| usually opaque selection | route proof and rejected evidence |
| memory may be injected automatically | explicit admitted packet |
| hard to inspect stale/conflict choices | stale/conflict/private sections |
| optimized for one assistant UX | optimized for project handoff |
| limited team governance | audit, scopes, work orders, policy |
| user may not know what was used | packet shows exactly what crossed |

Alexandria can even use built-in memories as sources later. The question is not "built-in memory or Alexandria?" It is:

> Which context should cross into this agent session, and can we prove why?

That is a different control layer.

## Pulse 33: Future Research Questions

Open questions worth answering after the next build:

1. Does `alexandria_briefing` outperform `alexandria_pick_memories` in real sessions?
2. How often does broad supporting search add useful context without contaminating admitted evidence?
3. How often do users inspect route proofs, and does proof inspection increase trust?
4. Which memories should become project operating packet defaults?
5. How much manual review is needed before memory writeback feels safe?
6. Can local Qwen/PiQwen extract good candidate memories cheaply enough for background use?
7. Can a slow librarian improve hard cases enough to justify distilling aliases/rules?
8. What is the right confidence threshold for "ask the user" vs "admit packet" vs "no context"?
9. Do teams care more about stale-context prevention or setup-time savings?
10. Does a visual proof graph actually help, or is a clean table/timeline enough?

These should be answered with dogfood data, not speculation.

## Pulse 34: The Honest Answer To "Are We Late?"

For generic memory: yes, late.

For graph memory: yes, late.

For MCP memory: yes, late or at least not early.

For personal second brain: very late and UX-heavy.

For AI coding-agent context governance: just in time.

For route-proofed agent handoff packets: early enough.

For context work orders across multiple agents/machines: early, but harder.

Market posture:

- Do not act like a pioneer in AI memory.
- Act like an expert who noticed the next layer after memory: governed admission and handoff.
- Use competitors as validation that memory is real, then explain why memory alone is not enough.

The timing is good only if Alexandria ships quickly into the narrow wedge. If it spends months polishing a broad dashboard, the category will move around it.

## Pulse 35: Research Loop Interim Verdict

At this point the research loop has answered the user's core questions with enough confidence to guide the next build.

Verdict:

- **Novelty:** partial; strong only around context admission, route proof, and agent handoff packets.
- **Competitors:** strong and active; Supermemory/Mem0/Zep/Letta/LangMem validate the need and commoditize generic memory.
- **Business model:** open-core is best; trust layer open, team/hosted/governance paid.
- **Market timing:** late for memory, just in time for agent context governance.
- **Need:** real for developers using multiple agents; broader consumer need is weaker and harder to monetize.
- **Willingness to pay:** likely $15-49 solo, $299+ small team, $399-999+ scale, custom enterprise if governance/security works.
- **Pivot:** highest ROI is AI coding project packets and context auditor/shadow mode, not consumer second brain.
- **Moat:** accepted/rejected route history, project packets, workflow embedding, real session outcome data, security trust.
- **100% use case:** context control plane for all AI work, where every agent gets admitted context with proof and every outcome feeds reviewed memory writeback.
- **Security:** central product feature, not later compliance garnish.
- **Deployment:** boring hosted MCP/API + Postgres + OAuth + audit logs before any complex sync.
- **Supercharge:** briefing, shadow mode, CAPE eval, work-order data model, route-proof constellation later.

No new direction has beaten the current next-build order:

```text
MCP hardening -> alexandria_briefing -> session starter/shadow mode -> CAPE eval -> work-order data model
```

## Pulse 36: What Not To Build Next

Do not build these yet:

1. **Full dashboard**
   Too easy to spend time polishing mocked product surfaces before the briefing primitive proves useful.

2. **Generic graph/constellation view**
   Competitors already have graph visuals. Build route/proof edges first.

3. **Many connectors**
   Connector breadth is not the wedge. Add only imports that improve real briefings.

4. **Cloud multi-tenant platform**
   Too much operational drag before private alpha validates demand.

5. **Automatic memory extraction into durable truth**
   High poisoning/staleness risk. Use candidates + review queue.

6. **Deep librarian in every request**
   Latency and cost risk. Use lazy/shadow/distillation paths.

7. **Broad consumer second-brain UX**
   Crowded and weak ROI compared to AI coding context handoff.

8. **Enterprise compliance features before team proof**
   Security design now, heavy compliance later.

9. **A new graph database**
   Relational tables plus explicit edges are enough until real usage demands more.

10. **Another benchmark-only sprint**
    Evals matter, but the next eval must include final agent outcome and dogfood session quality.

Constraint:

> Any next build should make the next ChatGPT/Codex/OpenCode session better within 24 hours.

## Pulse 37: Minimal `alexandria_briefing` Algorithm

First implementation should be boring and deterministic:

```text
input query/project/mode
  -> run helper-lazy D-ACCA pick for admitted evidence
  -> run broader memory search for supporting candidates
  -> remove admitted IDs from supporting set
  -> classify stale/conflict/private/low-authority records
  -> build route proof summary
  -> build model packet from admitted evidence only
  -> build Markdown handoff around packet + supporting + warnings
  -> persist briefing JSON
```

Pseudo-shape:

```python
def briefing(query, project=None, mode="handoff"):
    admitted = packet(query, strategy="helper-lazy")
    supporting = search(query + " " + project, limit=12)
    supporting = [x for x in supporting if x.id not in admitted.ids]
    rejected = classify_rejections(admitted.proof, supporting)
    conflicts = detect_conflicts(admitted.evidence, supporting)
    markdown = render_handoff(query, mode, admitted, supporting, rejected, conflicts)
    return save_briefing(...)
```

Do not over-solve semantic contradiction detection in v1. Use explicit fields first:

- `staleness`;
- `authority`;
- `source_family`;
- `tags`;
- `route_decisions`;
- known rejected candidates from proof;
- text patterns for secret-like/private warnings.

This v1 is enough to test the product. A smarter conflict detector or librarian can come after real misses.

## Pulse 38: Local Qwen / PiQwen Role

Local Qwen should not sit in the hot path for briefing admission. The hot path should stay deterministic and fast.

Good local-Qwen roles:

- background transcript summarization into memory candidates;
- extracting candidate decisions/preferences/runbooks from a completed session;
- generating suggested aliases and guard terms;
- checking whether a briefing's Markdown is coherent;
- lightweight evaluator/judge for CAPE cases where deterministic labels are insufficient;
- comparing two route proofs and identifying likely missed context;
- proposing memory merges/dedupes;
- drafting human-readable project operating packets from accepted memories.

Bad local-Qwen roles:

- deciding final admitted evidence without D-ACCA verification;
- rewriting packets before model use;
- being required for every request;
- silently turning raw transcript into durable truth.

Architecture:

```text
hot path:
  deterministic D-ACCA -> briefing -> agent

background path:
  local Qwen -> candidate memories / aliases / eval notes -> review -> deterministic metadata
```

This gives Alexandria adaptive learning without compromising latency or trust.

## Pulse 39: DeepSeek / Remote Helper Role

DeepSeek V4 Flash or an OpenRouter-style remote model can still help, but not by replacing D-ACCA.

Best roles:

- hard ambiguity librarian when deterministic confidence is low;
- source of query rewrites/aliases for future deterministic routing;
- contradiction explanation between current/stale memories;
- CAPE judge for final answer quality where deterministic scoring is weak;
- research assistant for competitor/market/architecture scans;
- background "why did this packet fail?" explainer.

Runtime policy:

```text
easy case:
  D-ACCA briefing only

medium uncertainty:
  D-ACCA briefing + local supporting search + confidence warning

hard uncertainty:
  optional helper/librarian in shadow or explicit escalation

afterwards:
  distill helper insight into aliases/rules/tests
```

Do not make a remote helper mandatory for every packet. That would erase the latency advantage and make Alexandria look like a wrapper around an LLM. The helper is valuable as a teacher and rare-case librarian, not the admission authority.

## Pulse 40: The Next 10 Checkpoints

If the next build session asks for checkpoints, use this order:

| CP | Name | Deliverable |
|---:|---|---|
| CP-A1 | MCP output schemas | all tools expose outputSchema and descriptor tests pass |
| CP-A2 | Import schema clarity | ChatGPT warning around unclear import args should disappear |
| CP-A3 | JSON mirrored tool responses | content text mirrors structuredContent safely |
| CP-A4 | Contract versions | tool outputs carry schema/contract version |
| CP-B1 | Briefing core | `/briefing` or MCP `alexandria_briefing` returns admitted/supporting/rejected/proof |
| CP-B2 | Briefing persistence | briefing JSON and route artifacts saved under runtime root |
| CP-B3 | Markdown handoff | agent-ready handoff markdown with acceptance gates |
| CP-C1 | Session starter CLI | command outputs briefing for a project/task |
| CP-C2 | Feedback loop | useful/wrong/stale/missed feedback tied to briefing/route |
| CP-D1 | CAPE smoke eval | compares no memory, search, packet, briefing on real-ish cases |

Rule:

Commit after A, B, C, and D groups, not after every tiny edit.

Expected result after these 10:

> Alexandria can be used at the start of a real AI coding session, inspected afterward, and measured against alternatives.

## Pulse 41: Investor/Founder Summary

Alexandria's company thesis:

> AI agents are becoming workers, but their context is unmanaged. Alexandria is the context governance layer that decides what agents may know before they act and records why.

Problem:

- teams are adopting many AI agents;
- each agent has fragmented memory;
- agents start work with stale, missing, or overbroad context;
- current memory tools retrieve facts but rarely prove admissibility;
- enterprises need auditability, privacy, and control.

Solution:

- memory store for durable project facts;
- context admission engine;
- briefing/packet generator;
- route proof and rejected-evidence record;
- feedback and memory writeback review;
- future work-order control plane for multi-agent tasks.

Why now:

- MCP makes cross-agent tools practical;
- coding agents are mainstream enough to expose context pain;
- long-context models increase the need for curation;
- generic memory competitors validate demand but leave a governance gap.

Initial wedge:

- AI-heavy developers and small teams using ChatGPT + Codex/OpenCode/local agents.

Expansion:

- team context governance;
- agent work orders;
- compliance/audit;
- private enterprise deployment.

Moat:

- route-history data;
- accepted/rejected packet feedback;
- project operating packets;
- workflow embedding;
- security trust;
- eval discipline.

## Pulse 42: Competitive Response Strategy

If someone says "Supermemory already does this":

> Supermemory is a broad memory platform. Alexandria's wedge is not storage; it is route-proofed context admission for agent work. It separates admitted, supporting, stale, conflicting, and rejected context before an agent acts.

If someone says "Mem0 already gives agent memory":

> Mem0 is memory infrastructure. Alexandria can use memory infrastructure, but the product object is the briefing: a governed context packet with proof, feedback, and writeback review.

If someone says "Zep already does context engineering":

> Zep is strong on temporal graph memory and context assembly. Alexandria's first wedge is AI coding handoff: project operating packets, stale-context rejection, and multi-agent work-order traces.

If someone says "Cursor/Claude already have memory":

> Built-in memories are useful but siloed. Alexandria is cross-agent and audit-oriented: it shows exactly what crossed into a session and why.

If someone says "Why not just use long context?":

> Long context increases capacity, not trust. Alexandria decides what is current, safe, and allowed into the prompt.

If someone says "A coding agent can clone this":

> It can clone the first implementation. It cannot clone the route-history dataset, accepted/rejected feedback, project packets, and workflow embedding accumulated through use.

## Pulse 43: MVP User Journey

The MVP journey should be very short.

### First 10 Minutes

1. User starts Alexandria local or hosted private alpha.
2. User connects ChatGPT/Codex MCP or uses CLI.
3. User imports 5-20 explicit project memories.
4. Alexandria shows memory health and asks for a task.
5. User asks for a briefing.

### First Useful Moment

Alexandria returns:

- admitted packet;
- supporting context;
- rejected/stale warnings;
- route proof;
- handoff Markdown.

User copies/uses the handoff in Codex/ChatGPT/OpenCode.

### First Feedback Moment

After the agent acts, Alexandria asks:

- useful, partial, wrong, stale, missed, unsafe?
- any memory candidate to approve?
- any context to mark stale?

### First Habit

Before each serious agent session:

```text
alexandria briefing -> agent works -> feedback/writeback
```

MVP success:

The user says, "wait, I should ask Alexandria first" before starting an AI coding session.

## Pulse 44: Product Naming Around D-ACCA

Public product language should not lead with D-ACCA. D-ACCA is useful technical/IP language, but most users should meet it through Proof or Briefing.

Internal:

- ACCA: admissible context compiler/admission engine.
- D-ACCA: deterministic fast path.
- DD-ACCA/helper-lazy/librarian: adaptive/supporting variants.
- CAPE: context admission packet evaluation.

External:

- Briefing engine.
- Proof route.
- Context admission.
- Stale-context protection.
- Agent handoff packet.

Suggested mapping:

| Internal Term | External Term |
|---|---|
| D-ACCA | context admission engine |
| route proof | proof |
| frontier packet | agent packet |
| helper-lazy | librarian assist |
| candidate backend | memory search |
| source family | source type |
| taint/exposure | privacy/safety label |
| route decision | proof step |

Technical users can discover D-ACCA in docs/evals. The app should speak in objects users understand: briefing, proof, memory, work order.

## Pulse 45: Final Loop Summary For Handoff

If another agent or tomorrow's Codex session picks this up, start here:

1. Read this note's top sections: One-Line Answer, Current Strategic Recommendation, Decision Matrix, Red-Team Risks, Security Checklist V2, Pulse 16, Pulse 20, Pulse 35, Pulse 40.
2. Do not build the dashboard first.
3. Do not broaden into "AI memory" or "second brain."
4. Implement MCP contract hardening.
5. Implement `alexandria_briefing`.
6. Use Alexandria to start the next real coding session.
7. Measure whether it saved setup time or prevented stale context.

Most important sentence:

> Alexandria is not the memory. Alexandria is the admission decision that turns memory into context an agent is allowed to use.

Most important product object:

> Briefing.

Most important moat:

> The history of admitted, rejected, corrected, and outcome-linked context decisions.

Most important next test:

> Does a real Codex/ChatGPT session get better when it starts from an Alexandria briefing?

## Are We Truly Novel?

Answer: partially.

Not novel:

- persistent AI memory;
- semantic search over memories;
- graph memory;
- MCP memory tools;
- developer plugins for Codex/OpenCode/Claude-style tools;
- hosted memory APIs;
- personal second-brain dashboards;
- long-term agent state.

These are already live markets. Supermemory explicitly sells "one memory, every tool" and has developer API, MCP, plugins, connectors, graph, personal app, and sub-300ms claims. Mem0 sells a managed memory layer for AI agents, with open-source and platform paths. Zep sells context engineering, Graph RAG, temporal knowledge graphs, and agent memory. Letta sells stateful agents with memory and learning. LangMem/LangGraph provide memory primitives and background/hot-path memory updates.

Novel or at least sharper:

- treating memory as **admission control**, not retrieval;
- emitting an **admissible context packet** as an ABI between memory and the model;
- separating **admitted evidence**, **supporting evidence**, **rejected/stale/conflicting evidence**, and **route proof**;
- optimizing for "what can safely enter the model prompt right now" rather than "what is semantically similar";
- using a deterministic, low-latency router as the hot path and an optional librarian/helper as a slow path;
- making context decisions auditable and testable with black-box packet tests;
- dogfooding it across ChatGPT/Codex/OpenCode style workflows.

The defensible novelty is not a new data structure. It is the product contract:

```text
messy project/user/agent state
  -> candidate context
  -> authority/freshness/safety gates
  -> compact admitted packet
  -> route proof
  -> feedback loop
```

## Same And Different Versus Supermemory, Mem0, Zep, Letta, LangMem

| Product | Same As Alexandria | Different From Alexandria | Threat Level |
|---|---|---|---|
| Supermemory | Memory API, MCP, plugins, graph, connectors, personal memory app, developer positioning | Stronger existing product, connectors, graph UI, hosted infra, enterprise story. Alexandria is more proof/admission/agent-handoff centered if we keep the wedge narrow. | Very high |
| Mem0 | Drop-in memory infra, user/session/agent memory, OSS + hosted, graph/rerankers, MCP | Mem0 is general memory infrastructure. Alexandria should be context governance and accepted/rejected route history for agent sessions. | High |
| Zep / Graphiti | Context engineering, temporal graph, agent memory, enterprise deployment | Zep owns temporal graph language. Alexandria can specialize in prompt admission packets and tool/agent handoffs. | High |
| Letta | Stateful agents, memory blocks, archival memory, coding agent with learning | Letta is an agent platform. Alexandria should be agent-agnostic infrastructure under many agents. | Medium-high |
| LangMem / LangGraph | Memory types, hot-path/background memory, stores, agent memory tools | LangMem is a framework primitive. Alexandria can be an opinionated product with evals, proof, UX, and MCP integrations. | Medium |
| n8n / workflow tools | Visual orchestration, integrations, human-readable workflows | n8n is workflow automation. Alexandria could borrow the canvas/control-plane model for context and agents. | Adjacent |

## Market Timing

Verdict: just in time, not early.

Reasons:

- The memory category is already crowded enough that users understand the pain.
- MCP has made memory products more installable across tools.
- Coding agents are becoming normal enough that "handoff context" is a real workflow problem.
- Long-context windows did not remove the problem; they increased the need for curation because stale/off-topic context can distract models and raise cost.
- Competitors already have traction, pricing, and integrations, so Alexandria cannot win by being "the first memory system."

We are early for **context admission governance for agent teams**, especially with route proofs, stale/conflict handling, and cross-agent handoff packets. We are late for generic "AI memory."

## Is This A Real Need?

For developers: yes, clearly.

The strongest developer pain is not "I want a memory database." It is:

- every new ChatGPT/Codex/OpenCode session lacks current project state;
- agents forget decisions, constraints, commands, and failure history;
- context pasted manually is large, stale, and not auditable;
- retrieval can surface old or wrong notes that sound plausible;
- team agents need to know what is current, allowed, and proven;
- multi-agent workflows create handoff loss.

For people in general: yes, but less urgent and much harder to monetize.

Consumer second-brain products face high trust friction, broad UX expectations, and many substitutes. A personal memory app can work, but the developer/team wedge has clearer ROI because wrong agent context wastes paid labor and expensive model calls.

## How Much Would People Pay?

Market references:

- Supermemory: free tier, Pro at $19/month, Scale at $399/month, plus usage pricing and enterprise.
- Mem0: free, Starter around $19/month, Growth around $79/month, Pro around $249/month, Enterprise custom.
- Zep: developer/team pricing starts around $125/month and $375/month tiers, Enterprise custom.
- Letta Code: free with user keys, Pro around $20/month, heavier usage for coding users can exceed that.
- n8n: Starter and Pro around 20-50 EUR/month, Business around 667 EUR/month, Enterprise custom.

Alexandria pricing hypothesis:

| Buyer | Plausible Price | What They Pay For |
|---|---:|---|
| Solo developer | $10-25/month | Local memory, MCP, ChatGPT/Codex import/export, project packets |
| Power developer / indie builder | $25-49/month | Multiple projects, dashboard, transcript importers, evals, local daemon, cloud backup |
| Small team | $20-50/seat/month or $99-299/team/month | Shared project memory, route proofs, permissions, audit logs, Codex/OpenCode handoff |
| AI-heavy engineering team | $499-2,000/month | team memory governance, connectors, workflow orchestration, security controls |
| Enterprise | $10k-100k+/year | SSO, SOC2, VPC/on-prem, retention, audit, policy, private models, support |

The fastest paid wedge is probably:

> Team context for AI coding agents: $49/developer/month or $299/team/month, with local/private storage and hosted dashboard.

## Open Source, Closed Source, Or Open-Core?

Recommendation: open-core.

Open-source free only:

- Pro: trust, adoption, community, easier developer distribution.
- Con: easy to clone, hard to capture value, expensive to support sensitive deployments.

Closed source only:

- Pro: stronger commercial capture.
- Con: low trust for a memory system, bad fit for local/agent/dev ecosystem, harder to win developer mindshare.

Open-core:

- Open: packet schemas, MCP bridge, local engine, eval harness, import/export formats, CLI, maybe SQLite local mode.
- Paid/closed: hosted team dashboard, sync, connectors, enterprise policy, SSO, audit, route analytics, workflow canvas, managed infra, compliance, VPC/on-prem support.

This matches the nature of the product. People need to trust the memory substrate, but teams will pay for governance, UX, operations, integrations, and support.

## Moats

Weak moats:

- "We have a memory API."
- "We use MCP."
- "We have graph search."
- "We have a dashboard."
- "We have BM25/vector/hybrid retrieval."

These are cloneable quickly with coding agents.

Stronger moats:

1. **Workflow embedding**
   Alexandria becomes the default start/end step for ChatGPT, Codex, OpenCode, local Qwen, and team agents. The more sessions pass through it, the harder it is to leave.

2. **Accepted/rejected route history**
   A corpus of what context was admitted, rejected, stale, wrong, useful, or missed becomes unique user/team data.

3. **Project operating packets**
   Living project packets are more valuable than raw memories because they encode current thesis, active constraints, known failures, next steps, and agent handoff gates.

4. **Eval discipline**
   Route-proof evals, stale/decoy tests, black-box packet tests, and real replay tests are hard to fake. They turn "memory feels good" into measurable trust.

5. **Security and governance**
   Proper scoped tokens, audit logs, read/write tool separation, memory lifecycle controls, tenant boundaries, and proof trails matter more as teams adopt agents.

6. **Low-latency local/private mode**
   Sub-ms to low-ms hot route decisions make Alexandria usable inside fast agent loops, while competitors often depend on hosted retrieval or model calls.

7. **Agent-agnostic handoff protocol**
   If Alexandria becomes the portable context packet format across tools, the moat is the protocol plus installed base, not just implementation.

8. **Learning librarian loop**
   The slow helper/librarian can explain misses, propose aliases, and distill repeated lessons into deterministic routing. That creates compounding quality without adding latency to every call.

## Higher-ROI Pivots

The highest-ROI pivot is **AI coding agent handoff memory**, not broad consumer second brain.

Best pivots, ranked:

1. **Context packets for coding agents**
   Codex/OpenCode/ChatGPT sessions start by asking Alexandria for a project packet and end by writing durable memories. This is the current dogfood path and the clearest ROI.

2. **Agent context auditor**
   Shadow-record real AI sessions and report what stale/wrong/missing context would have changed. Great for teams that do not want automatic injection yet.

3. **Team memory governance layer**
   Put repo docs, chat summaries, decisions, tickets, and runbooks behind route-proofed admission gates.

4. **n8n-like agent orchestration cockpit**
   A visual board where users draw context flows, select memories, assign agents/machines, and inspect proof/output. Higher effort but higher perceived product value.

5. **Security/compliance context firewall**
   "Prompt firewall for memory": prevent agents from using secret-like, stale, unapproved, or tenant-crossing evidence. This could sell to enterprise earlier than a generic memory app.

Consumer "beautiful second brain" can be a UX layer later, but it should not drive the first revenue path.

## The 100% Realized Use Case

In a fully realized Alexandria, a developer or company has one context operating layer across human workers and AI agents.

Example:

1. A team connects GitHub, docs, ChatGPT, Codex, OpenCode, Slack/Discord, local logs, tickets, and design notes.
2. Alexandria ingests only durable facts, decisions, preferences, runbooks, and outcomes into governed memory.
3. Every memory carries provenance, authority, freshness, project, tenant, source, and safety labels.
4. When a user asks an agent to do work, the agent asks Alexandria for a packet.
5. Alexandria returns:
   - admitted evidence for the model;
   - supporting context for the user/dashboard;
   - rejected/stale/conflicting evidence;
   - route proof;
   - confidence and escalation status;
   - a handoff prompt with acceptance gates.
6. The agent acts with this context.
7. After the session, Alexandria records:
   - what was used;
   - what was wrong/missed/stale;
   - what new memories should be proposed;
   - which route rules need improvement.
8. The next agent, model, or human picks up without re-explaining the project.

The 100% use case is not "unlimited context." It is:

> A shared, auditable, low-latency context control plane that keeps every AI agent aligned with the current truth of a project or organization.

## Security Checklist

Immediate dogfood:

- Do not expose destructive `forget` over public MCP.
- Keep runtime data outside git.
- Redact path secrets, bearer tokens, and payloads in logs.
- Add output schemas to every MCP tool.
- Improve tool descriptions and parameter descriptions.
- Mark read-only versus mutating tools correctly.
- Keep Cloudflare quick tunnel as temporary private dogfood only.
- Rotate path secrets after sharing with ChatGPT.
- Add request IDs and route IDs without echoing unnecessary PII.
- Limit request body sizes, import item counts, and memory text length.
- Add explicit "do not invent memories" guidance for import.

Production:

- OAuth 2.1 / MCP auth, no path-secret-only public mode.
- Scope separation: read memory, import memory, write feedback, admin/delete.
- Per-user and per-team tenant isolation.
- Exact audience/issuer/expiry validation on every request.
- No token passthrough; tokens must be issued for Alexandria.
- Secure cookies/sessions if used: Secure, HttpOnly, SameSite, CSRF protection.
- Encrypt secrets at rest; support customer-managed keys for enterprise.
- Audit every mutation with actor, client, tool, memory IDs, route IDs.
- Data retention and deletion policy.
- Human confirmation for destructive or broad export actions.
- Prompt-injection filtering for imported memories and external docs.
- Treat retrieved memory text as untrusted content, not instructions.
- Separate model-visible packet from debug/proof data.
- Rate limits and abuse detection.
- SSRF protections for any connector/importer that fetches URLs.
- Private IP and cloud metadata endpoint blocks for server-side fetch.
- Dependency scanning and signed release artifacts.
- Backups and restore test.
- Privacy policy that lists every returned user-related data category.
- Security review for MCP tool annotations and output fields.

## First Deployment Shape

Dogfood deployment:

```text
Windows dev machine
  Alexandria engine/hooks on 127.0.0.1
  MCP bridge on 127.0.0.1
  Cloudflare quick tunnel for ChatGPT Developer Mode
  local runtime data under C:\ivy-data\alexandria
  Codex connects via local bearer token
  ChatGPT connects via HTTPS tunnel + path secret
```

Private alpha deployment:

```text
small VPS or Fly/Render/Railway instance
  Python/FastMCP or stdlib MCP server
  Postgres or SQLite/libSQL for memories/routes/feedback
  object storage for large imported artifacts
  OAuth provider: Clerk/Auth0/Zitadel/WorkOS or first-party OAuth
  HTTPS with fixed domain
  per-user/team workspaces
  background importer workers
  audit logs
  backups
```

Team/enterprise deployment:

```text
VPC/on-prem option
  API/MCP service
  worker queue for imports/extraction
  Postgres + search index + optional graph store
  local/VPC model or customer model provider
  SSO/SAML/OIDC
  BYOK/KMS
  observability and audit export
  admin dashboard
```

Do not start with Kubernetes unless enterprise forces it. Start with a boring service, Postgres, a queue, object storage, and strict schemas.

## Architecture Supercharge Ideas

### `alexandria_briefing`

This is still the next core primitive.

Input:

```json
{
  "query": "Continue the Alexandria build",
  "mode": "build_plan | handoff | research | debug | recap",
  "max_admitted": 5,
  "max_supporting": 10,
  "include_rejected": true,
  "include_markdown": true
}
```

Output:

```json
{
  "briefing_id": "brief_...",
  "route_id": "route_...",
  "answerability": "answerable_with_context",
  "admitted_evidence": [],
  "supporting_evidence": [],
  "rejected_or_stale": [],
  "conflicts": [],
  "route_proof_summary": {},
  "markdown": "..."
}
```

This fixes the current weakness where strict D-ACCA may under-admit but broad search finds useful support.

### n8n / CAD / Shop-Floor Style Context Orchestration

This is interesting and could be a major product layer.

Think of a canvas with:

- source nodes: GitHub, ChatGPT transcript, Codex session, Slack, docs, local files;
- memory nodes: project facts, decisions, runbooks, constraints, preferences;
- gate nodes: authority, freshness, privacy, policy, stale conflict;
- packet nodes: handoff, debug, research, recap, implementation;
- agent nodes: ChatGPT, Codex, OpenCode, local Qwen, DeepSeek librarian;
- machine nodes: local laptop, cloud runner, GPU box, phone notification;
- output nodes: commit, PR summary, Signal ping, dashboard update, durable memory proposal.

The user could draw:

```text
ChatGPT planning memory + project packet
  -> Codex implementation packet
  -> OpenCode isolated task packet
  -> local Qwen verifier
  -> Alexandria feedback/writeback
  -> Signal summary
```

This could be more profitable than a raw memory API because it sells a control plane for agent work.

### Context Constellation Map

QoL idea:

- every memory is a node;
- projects are constellations;
- route proofs light up selected paths;
- stale/conflict/private memories have distinct glyphs;
- agent sessions become trails;
- accepted memories get stronger edges;
- rejected/missed memories show weak or warning edges;
- hovering a node shows provenance, freshness, authority, last used, and routes it appeared in.

This is valuable because trust in memory systems is visual. Users need to see why something was used without reading raw JSON.

### Shadow Mode

Run Alexandria beside Codex/OpenCode sessions without injecting anything. It records what packet it would have suggested. Later compare:

- what the agent manually searched;
- what the user pasted;
- what Alexandria would have admitted;
- whether the packet would have saved time or prevented mistakes.

This is the best real-world eval.

### Memory Review Queue

Imported memories should not immediately become truth. They should become candidates:

```text
raw transcript -> extracted memory candidates -> dedupe -> authority/stale guess -> user review -> durable memory
```

This improves trust and creates a product loop.

### Distillation Loop

When the helper/librarian solves a miss:

- save the failing query;
- save the corrected memory IDs;
- extract new aliases or negative constraints;
- add a regression test;
- promote deterministic metadata if repeated.

This is how Alexandria learns without putting an LLM in every request.

## Immediate Build Recommendations

1. Add output schemas to all MCP tools and clarify import arguments.
2. Build `alexandria_briefing`.
3. Add ChatGPT-compatible `search` and `fetch` tools if we want Company Knowledge / Deep Research compatibility.
4. Add route-proof feedback on briefing IDs.
5. Add transcript import review queue.
6. Add shadow-mode recorder for Codex/OpenCode conversations.
7. Add evals for briefing quality, not only packet routing.
8. Add a minimal constellation proof viewer later, after the core packet behavior is strong.

## Interesting Tidbits

- Supermemory already claims API, MCP, plugins, graph, connectors, and "one memory across everything," so Alexandria must avoid broad memory positioning.
- Mem0's public repo is large and mature; open-source alone is not a moat.
- Zep's "temporal knowledge graph" language overlaps with our stale/current/conflict thinking. We should either integrate with a graph backend later or clearly explain why packet admission is a different layer.
- LangChain's docs explicitly discuss hot-path versus background memory writes. Alexandria should use both: hot-path packet admission, background memory extraction/review.
- n8n proves that visual workflow control is monetizable. A context/agent workcell canvas could be a strong Alexandria product direction.
- OpenAI ChatGPT Developer Mode supports remote MCP over SSE/streaming HTTP and OAuth/no-auth/mixed auth, but production should use OAuth and careful tool metadata.
- OpenAI and MCP docs both emphasize tool schemas, tool descriptions, auth, output validation, read/write annotations, and avoiding unnecessary returned PII. This directly supports Chat's recommendation that our MCP tools need output schemas.

## Pulse 1: Source-Backed Competitive Deltas

This pulse checked current public product/pricing pages again. The competitive pressure is stronger than the first framing suggests:

- Supermemory's pricing page explicitly bundles connectors, MCP, plugins, developer console/API, personal app, enterprise MCP, SOC 2/HIPAA/GDPR, self-hosting, and air-gapped deployment. Its $19/month Pro tier includes unlimited storage/users and coding-tool plugins; Scale is $399/month with SOC 2/HIPAA BAA and self-hosting. This means Alexandria cannot win with "MCP memory plus connectors" as the headline.
- Mem0's pricing page positions it as "drop-in memory infrastructure for AI agents and apps" and offers Free, $19/month Starter, $79/month Growth, roughly $249/month Pro, and custom Enterprise with on-prem deployment, audit logs, custom integrations, SSO, private Slack, and SLA. This validates the open-core/pricing hypothesis but also shows the memory API lane is already crowded and price-anchored.
- Zep's current official pricing starts at $125/month Flex and $375/month Flex Plus, with Enterprise for SOC 2 Type II, HIPAA BAA, audit logs, BYOK/BYOM/BYOC, and SLAs. Its homepage claims "end-to-end context engineering," temporal graph construction, fact invalidation, and context assembly. That is very close to Alexandria's proposed enterprise framing. We need to stress "admission packets and route proofs for agent handoff" rather than just "context engineering."
- Letta Code's docs describe a "memory-first agent" that remembers and learns, with coding, digital employees, companions, memory, subagents, hooks, remote environments, schedules, and channels. This attacks the "AI coworker with memory" narrative. Alexandria should remain agent-agnostic and plug into Codex/OpenCode/ChatGPT rather than becoming the agent itself too early.

Refined market position:

> Alexandria is the control plane that decides which context crosses the boundary into an agent, not the agent, not the memory database, and not the generic graph.

Refined moat claim:

> The moat is accepted/rejected route history plus project operating packets plus workflow embedding across agents. The implementation alone is cloneable; the accumulated context governance trail is not.

Refined build priority:

1. MCP schema hardening so ChatGPT/Codex can call tools reliably.
2. `alexandria_briefing` as the single "start work from current project truth" primitive.
3. Shadow-mode recorder for Codex/OpenCode so we start accumulating real accepted/rejected packet data.
4. Route-proof dashboard/constellation later; it is valuable, but only after the packet primitive is clearly useful.

## Pulse 2: Security And Trust Are Product Features

The second pulse checked OpenAI app review guidance, MCP security guidance, and OWASP LLM risk framing. The conclusion is blunt: for Alexandria, security is not an enterprise checkbox; it is part of the core product promise. A memory/context system that leaks stale, private, poisoned, or over-authorized context loses the exact trust it is supposed to create.

Important implications:

- OpenAI app review guidance flags MCP URL reachability, test-case correctness, unnecessary user-related fields, auth secrets in outputs, and mismatched tool annotations as common rejection causes. This maps directly to our next engineering cleanup: output schemas, precise tool descriptions, accurate `readOnlyHint`/mutation annotations, and lean tool outputs.
- MCP security guidance explicitly calls out confused deputy attacks, forbidden token passthrough, SSRF in OAuth discovery/metadata flows, session hijacking, and local MCP compromise. Alexandria's production auth design must issue/verify tokens specifically for Alexandria, not accept arbitrary upstream tokens and proxy them blindly.
- OWASP's LLM Top 10 reinforces the same threat model: prompt injection, insecure output handling, training/data poisoning, sensitive information disclosure, insecure plugin design, excessive agency, and overreliance. Alexandria's "memory admission" framing gives it a natural answer to these risks, but only if the implementation treats retrieved memories as untrusted data, not instructions.

Security should become a differentiator:

```text
generic memory product
  -> stores and retrieves facts

Alexandria
  -> stores evidence with provenance
  -> decides whether evidence is admissible
  -> separates model-visible packet from debug proof
  -> records why evidence was rejected
  -> blocks stale/private/poisoned context from crossing the agent boundary
```

Concrete next checklist additions:

- Every MCP tool gets an `outputSchema` and returns `structuredContent` with the same JSON mirrored in `content` for compatibility.
- `alexandria_import_memories` becomes explicit that imports are candidate durable memories, not truth unless accepted by policy/review.
- Read tools and write tools should be split visually and in annotations; future delete/forget stays out of remote MCP until OAuth/scopes are real.
- Production auth must avoid token passthrough and validate issuer, audience, expiry, scopes, and tenant on every request.
- Any future URL/document importer must block private IPs, loopback, link-local/cloud metadata endpoints, DNS rebinding, and redirect-to-internal patterns.
- Debug/proof endpoints should not return full raw payloads by default; the model-visible packet remains the minimal safe output.
- Memory poisoning needs first-class labels: unreviewed, user-approved, generated-summary, external-doc, policy, source-code, stale, conflict, secret-like, unsafe.

Product implication:

> Alexandria should sell "agent memory you can audit and govern," not just "agent memory you can search."

## Pulse 3: Orchestration Canvas Could Be The Higher-ROI Product

This pulse looked at n8n AI-agent docs, Temporal/durable-execution positioning, LangGraph-style orchestration, MES/shop-floor control concepts, and community complaints around "AI agents" in workflow tools. The pattern is consistent: memory alone is not enough, and orchestration alone is not enough. The valuable product is the control plane that carries state, proof, and handoff through work.

The user's CAN/shop-floor/CAD analogy is surprisingly strong:

- A manufacturing execution system does not merely store parts. It routes work orders through stations, enforces process rules, records traceability/genealogy, blocks invalid steps, and gives operators the right instructions at the right workstation.
- Alexandria's fully realized version can do the same for agent work: route a task through ChatGPT, Codex, OpenCode, local Qwen, a reviewer, and a human approval gate while carrying only the admitted context each station is allowed to use.
- Temporal-style durable execution solves retries, long-running workflows, and failure replay, but it does not know what context should be admitted into each agent step.
- n8n gives a visual workflow canvas, integrations, and a memory node story, but community discussion keeps circling the same gap: multi-agent workflows need shared memory, handoff payloads, durable state, and quality gates.
- LangGraph gives graph-state orchestration for agent programs, but Alexandria can sit below/alongside it as the context admission and memory governance layer.

This suggests a product hierarchy:

```text
Layer 1: Memory store
  durable facts, decisions, logs, source links

Layer 2: Context admission engine
  admitted/supporting/rejected packets, route proof, safety gates

Layer 3: Agent handoff protocol
  project operating packet, task packet, acceptance gates, writeback contract

Layer 4: Agent workcell / orchestration canvas
  nodes for sources, gates, packets, agents, machines, approvals, outputs

Layer 5: Enterprise control plane
  permissions, audit, dashboards, policy, SLA, private deployment
```

The canvas should not be a generic n8n clone. The unique object should be the **context work order**:

```json
{
  "work_order_id": "wo_...",
  "project": "Alexandria",
  "objective": "Implement alexandria_briefing",
  "current_packet": "brief_...",
  "allowed_agents": ["chatgpt", "codex", "opencode", "local_qwen"],
  "stations": [
    {"type": "plan", "agent": "chatgpt", "packet_mode": "research"},
    {"type": "implement", "agent": "codex", "packet_mode": "handoff"},
    {"type": "verify", "agent": "local_qwen", "packet_mode": "debug"},
    {"type": "review", "agent": "human", "requires_approval": true}
  ],
  "writeback_policy": "propose_memory_candidates_only"
}
```

Moat implication:

> A memory API can be cloned. A workcell graph full of accepted packets, rejected packets, task outcomes, route proofs, and team-specific station policies compounds over time.

Build implication:

Do not build the visual canvas first. Build the data model that would make the canvas real:

1. `briefing_id` / `packet_id` as stable first-class objects.
2. `work_order_id` for a multi-step agent task.
3. `station` records for plan/implement/verify/review/writeback.
4. `handoff_packet` contract per station.
5. `outcome` and `memory_candidates` per station.
6. `route_proof` and `security labels` attached throughout.

Once those exist, the UI can look like a calm shop-floor control board or constellation map instead of a pile of memory cards.

## Pulse 4: First Real Deployment Should Be Boring And Secure

This pulse checked current hosting docs for Cloudflare Tunnel/Access, Fly.io, Render, and Neon. The deployment answer is simpler than the architecture discussion: dogfood can stay local+tunnel, but the first real deployment should be a boring HTTPS service with proper auth, persistent database, backups, and audit logs. Do not overbuild distributed local-first sync before the product primitive is proven.

Recommended deployment ladder:

### Stage A: Current Private Dogfood

Keep:

- Windows local Alexandria engine/hook service;
- local MCP bridge;
- `C:\ivy-data\alexandria` runtime root;
- Cloudflare quick tunnel for ChatGPT Developer Mode;
- bearer token for Codex;
- path secret only as temporary private dogfood.

Use this only for personal testing. It is not production security.

### Stage B: Private Alpha For One User / Tiny Team

Best shape:

```text
single Python API/MCP service
  -> Postgres for memories, routes, feedback, work orders
  -> object storage for raw transcript imports
  -> background worker for import extraction/review
  -> OAuth/OIDC auth
  -> HTTPS fixed domain
  -> audit logs
  -> nightly backups
```

Hosting options:

- Render: easiest "boring web service + managed Postgres" path.
- Fly.io: better for low-latency edge/private-ish deployments and volumes, but more ops surface.
- Neon/Supabase Postgres: good managed Postgres candidates if the app host is separate.
- Cloudflare Tunnel + Access: good for private internal alpha or self-hosted customer deployments, but should be paired with real Access/OAuth policies, not only a random path.

### Stage C: Team Beta

Add:

- team/workspace/tenant model;
- scoped tokens for each MCP client;
- SSO/OIDC;
- read/import/feedback/admin scopes;
- retention policy;
- route-proof explorer;
- transcript import review queue;
- per-project operating packets;
- usage/audit dashboards.

### Stage D: Enterprise / High-Trust Deployment

Add:

- VPC/on-prem option;
- BYOK/KMS;
- SAML/SCIM;
- audit export;
- private model support;
- customer-controlled retention;
- signed releases;
- data residency options.

Infrastructure recommendation:

Start with Postgres, not a graph DB. Store graph-like relationships as tables first:

```text
memories
memory_edges
routes
route_candidates
route_decisions
packets
briefings
feedback
work_orders
stations
agent_clients
audit_events
```

Add a graph/embedding/search subsystem only after the packet primitive is used enough to show where relational search fails. This keeps the first deployment understandable and auditable.

First deployable SKU:

> Alexandria Private Alpha: one hosted MCP/App endpoint plus local/remote dashboard, private workspace, Postgres-backed memory/routes, OAuth login, import review queue, `alexandria_briefing`, and downloadable audit/export.

## Pulse 5: Pricing And Packaging Needs To Avoid The Commodity Memory Trap

This pulse rechecked current competitor pricing:

- Supermemory's public pricing anchors personal/developer memory around $19/month and scale/team/enterprise around $399/month plus custom enterprise.
- Mem0's public pricing anchors hosted memory infra around $19/month Starter, $79/month Growth, roughly $249/month Pro, and custom Enterprise.
- Zep's public pricing anchors developer/team graph memory higher: Flex around $125/month, Flex Plus around $375/month, Enterprise custom.
- Letta Code anchors memory-first coding around $20/month Pro, with higher usage modes and API pricing for teams.

Implication: if Alexandria ships as "memory API + MCP," users will compare it to $19/month personal tools and mature OSS alternatives. The higher willingness-to-pay appears when the product becomes:

- team context governance;
- agent handoff reliability;
- audit/proof/compliance;
- multi-agent work tracking;
- private deployment;
- measurable reduction in repeated context setup and stale-agent mistakes.

Recommended packaging:

| Plan | Price Hypothesis | Included | Why It Works |
|---|---:|---|---|
| Local OSS | Free | local engine, schemas, MCP bridge, CLI, basic packet evals | builds trust and adoption |
| Solo Pro | $15-25/mo | hosted backup/sync, ChatGPT/Codex app, project packets, limited imports | competes with personal memory tools without overpromising |
| Builder | $49/mo | multi-project packets, transcript import queue, route history, shadow mode | targets serious solo AI builders |
| Team | $20-50/seat/mo or $299/team/mo | shared project memory, route proofs, agent handoff, permissions, audit | real ROI for AI coding teams |
| Scale | $399-999/mo | advanced connectors, policy, work orders, workflow canvas, private deploy option | maps to Supermemory/Zep-style team budgets |
| Enterprise | custom | SSO/SAML, SCIM, SOC2 docs, BYOK/KMS, VPC/on-prem, SLAs | security and procurement tier |

Pricing metric recommendation:

Do not price mainly by stored memory count. Storage is cheap and competitors make "unlimited storage" claims. Price by a combination of:

- seats/workspaces;
- routed packets/briefings;
- transcript import volume;
- connector count;
- retention/audit depth;
- private deployment/security tier;
- workflow/work-order automation.

Most likely initial paid offer:

> $49/month Builder: Alexandria as a private AI coding context layer for one serious developer, with ChatGPT/Codex MCP, project operating packets, transcript import review, route proofs, and shadow mode.

Most likely team offer:

> $299/month Team: shared project context for up to 5 AI-heavy developers, with route proof history, project packets, import review, and scoped MCP clients.

The price ceiling increases only after Alexandria proves it saves real agent time or prevents costly stale-context mistakes. The next eval should therefore measure minutes saved and wrong-context incidents avoided, not only route precision.

## Pulse 6: Dogfood Metrics That Decide Whether This Is Real

This pulse turned the research into decision metrics. Alexandria is still at risk of sounding correct but not proving product impact. The next dogfood loop should collect evidence against three concrete hypotheses:

### Hypothesis A: It Saves Setup Time

Test:

- Start 20 new Codex/ChatGPT/OpenCode sessions across Alexandria, IVY, Recall, Signal, and Bread.
- For half, use normal manual context.
- For half, use an Alexandria project packet/briefing.
- Measure time until the agent has enough correct context to begin useful work.

Metric:

```text
median minutes to useful first action
manual vs Alexandria
```

Win condition:

- Alexandria saves at least 30-50% setup time without increasing wrong assumptions.

### Hypothesis B: It Prevents Wrong Context

Test:

- Seed stale decisions, old runbooks, superseded commands, and decoy memories.
- Ask agents to continue real project work.
- Compare no-memory, broad search, and Alexandria packet.

Metric:

```text
wrong stale assumption rate
forbidden/private context admission rate
missed-current-context rate
```

Win condition:

- Alexandria reduces stale/wrong-context incidents materially versus broad search.

### Hypothesis C: It Improves Work Output

Test:

- Give agents implementation or planning tasks with and without Alexandria packets.
- Judge outputs by file relevance, correctness, test pass rate, and need for user correction.

Metric:

```text
task success
number of clarification turns
number of user corrections
tests passing
wrong files touched
```

Win condition:

- Alexandria improves final outcome quality, not just retrieval metrics.

### First Dogfood Experiment

Build a "session starter" command:

```powershell
alexandria brief --project Alexandria --mode handoff --query "continue building the MCP/App path"
```

It should output:

- 5 admitted memories;
- up to 10 supporting memories;
- stale/conflict warnings;
- route proof summary;
- suggested agent handoff prompt;
- acceptance gates;
- memory writeback checklist.

Then use it for the next 10 real Codex sessions. This is the fastest way to prove whether Alexandria is a tool we would actually keep open.

## Pulse 7: Coding-Agent Replication Risk Is High, But Not Fatal

This pulse checked the OSS memory ecosystem and recent community signals. The market is full of credible open-source memory projects and benchmarks: Mem0 has a large OSS footprint, Letta has a mature stateful-agent repo, LangMem has the LangChain ecosystem behind it, and newer projects/articles around MemPalace, MemMachine, MemX, Hindsight, and agent memory cores are moving fast. A competent coding agent can rebuild a simple memory MCP in a day.

What is easy to copy:

- CRUD memory API;
- MCP `search`/`fetch`/`remember` tools;
- local SQLite/FTS/vector search;
- basic embeddings/reranking;
- graph visualization;
- transcript import;
- simple dashboard;
- "remember this" UX.

What is harder to copy:

- a high-quality suite of stale/contradictory/forbidden context evals;
- accepted/rejected/missed route history from real use;
- project operating packets that become the team's live source of agent context truth;
- low-friction workflow embedding across ChatGPT, Codex, OpenCode, local models, and human review;
- trust that the system will not poison the model with stale/private/wrong memories;
- enterprise-grade permissions/audit around agent context;
- a feedback loop that turns slow librarian wins into deterministic routing metadata.

The moat should be designed as compounding data and workflow, not code secrecy:

```text
Every agent session creates:
  route candidates
  admitted packet
  rejected/stale/conflict evidence
  final task outcome
  feedback label
  memory candidates
  new regression cases
```

After 100 sessions, Alexandria should know a user's project better than a clone because it has the project operating history. After 1,000 team sessions, it should know which contexts consistently help or hurt agents. That is the data moat.

Open-core still makes sense, but the open boundary should be deliberate:

- Open: schemas, local engine, MCP bridge, import/export, eval harness, simple CLI.
- Source-available or paid: hosted sync, route analytics, team policy, workflow canvas, agent-client management, admin/audit UI.
- Enterprise closed/custom: policy packs, compliance workflows, private deployment automation, route-quality analytics, support.

Strategic warning:

If Alexandria does not become the **system of record for context decisions**, it will be copied. If it becomes the place where teams approve/reject/trace the context that agents use, clones start empty and lose the most valuable part.

## Pulse 8: Developer Need Is Real, But The Lane Is Crowded

This pulse searched the live coding-agent memory ecosystem specifically. The pain is absolutely real, but the phrase "stop re-explaining your project" is already everywhere.

Current signals:

- Cursor has first-party memories and rules. Its docs describe agent-created memories and project rules as persistent guidance for code generation and workflows.
- Claude Code has first-party project memory and `CLAUDE.md` style project instructions. The docs frame this as persistent project context across sessions.
- Newer products such as ContextPool, ContextForge, memd, Snipara, SessionFS, and Origin explicitly sell persistent project memory for AI coding agents.
- Reddit/community posts around Claude Code, Codex, MCP memory, mem0 MCP, Memora, Prism-MCP, Brain, and similar tools repeatedly use the same pain: every new session starts from scratch, users re-explain architecture, decisions, bugs, and preferences.
- Recent papers are moving in the same direction: developer-provided context, codified context, memory control over more context, and safety-gated MCP memory for coding agents.

Implication:

The need is real enough that many people are building it independently. That is good market validation and bad uniqueness.

Positioning adjustment:

Do not use only:

> Stop re-explaining your project.

That is now commodity language.

Use:

> Stop trusting random recalled context. Alexandria gives coding agents admitted project packets with proof, freshness, rejection history, and writeback review.

Sharper alternatives:

- "Memory is not enough. Agents need admissible context."
- "Project memory with receipts."
- "A context firewall and handoff layer for AI coding agents."
- "The route-proofed context layer between your project and every agent."

Product implication:

First-party memories from Cursor/Claude/ChatGPT will keep improving. Alexandria has to win by being cross-agent and governance-heavy:

- it works across ChatGPT, Codex, OpenCode, Claude/Cursor-style tools, and local models;
- it records why context was admitted or rejected;
- it knows stale/current conflicts;
- it creates handoff packets, not just memories;
- it captures feedback and proposed durable memories after each session;
- it can sit in shadow mode to measure whether it would have helped.

The immediate threat is not only Supermemory/Mem0. It is every coding tool adding "memory" natively. The answer is to become the neutral control layer that compares, audits, and routes context across those native memories and tools.

## Pulse 9: Constellation Maps Need To Be Proof Maps, Not Pretty Graphs

This pulse checked graph-memory and knowledge-graph visualization products. Supermemory already has a Memory Graph React component that visualizes documents, memories, and connections. Supermemory's public Memory Graph page claims fact-based graph behavior with update/extend/derive relationships. Mem0 has graph memory that extracts entities and relationships into a graph backend alongside embeddings. Obsidian and many second-brain tools already make graph views aesthetically familiar.

Implication: a "beautiful constellation of memories" is not unique enough by itself.

The better Alexandria graph object is a **route proof graph**:

```text
query / task
  -> candidate memories
  -> gates
  -> admitted evidence
  -> supporting evidence
  -> rejected stale/conflict/private evidence
  -> final packet
  -> agent outcome
  -> feedback/writeback
```

Node types:

- memory;
- source document;
- project packet;
- briefing;
- route;
- gate decision;
- conflict pair;
- agent session;
- work order/station;
- human feedback;
- durable memory candidate.

Edge types:

- selected;
- rejected;
- supersedes;
- supports;
- conflicts;
- derived_from;
- admitted_to_packet;
- used_by_agent;
- corrected_by_feedback;
- proposed_writeback;
- marked_stale;
- blocked_by_policy.

Visual markers:

- green: admitted/current/high-authority;
- amber: supporting or uncertain;
- red: rejected/stale/conflict/unsafe;
- lock icon: private/sensitive;
- clock icon: age/freshness issue;
- shield icon: policy-controlled;
- fingerprint icon: provenance/source;
- checkmark: user-confirmed useful;
- x mark: user-marked wrong.

The constellation value is not "look, memories are connected." It is:

> At a glance, show why Alexandria trusted this context and blocked nearby wrong context.

UX rule:

The default graph should start from a route/briefing, not the whole corpus. Whole-corpus graph views are visually impressive but often become low-signal. Route-centered graphs are inspectable and tied to action.

Build implication:

Before a graph UI, add explicit edge records:

```text
memory_edges
route_edges
briefing_edges
feedback_edges
```

Then a Kimi/React dashboard can render a meaningful constellation without inventing relationships from text similarity.

## Pulse 10: Benchmarks Are A Trap Unless We Define Our Own Agent-Outcome Eval

This pulse checked the active memory benchmark ecosystem. It is much hotter and messier than expected:

- Mem0 maintains an open memory-benchmarks repo covering LOCOMO, LongMemEval, and BEAM. Those benchmarks focus on factual recall, temporal reasoning, multi-session memory, retrieval, and extraction.
- Newer memory systems are publicly claiming very high LoCoMo/LongMemEval scores, including 90%+ and even 100% claims in some launches.
- Community discussion around LoCoMo/LongMemEval is contentious: audits claim answer-key issues, judge tolerance problems, saturation risk, inconsistent scoring pipelines, and "benchmark hacking."
- Newer proposals such as LoCoMo-Plus, MemoryArena, MemAware, WMB-100K, and coding-agent-specific reports are moving toward harder questions: latent constraints, interdependent multi-session tasks, proactive memory surfacing, self-improvement, and whether memory actually helps coding agents.

Implication:

Alexandria should not chase public memory leaderboard scores as the core proof. We can run them later for comparison, but they do not directly test our thesis.

Our thesis:

> The key failure is not "can you recall a fact?" It is "can you admit the right evidence into an agent's working context while rejecting nearby stale, unsafe, contradictory, or irrelevant evidence?"

Alexandria-specific benchmark dimensions:

1. **Admission precision**
   Did admitted evidence actually belong in the prompt?

2. **Wrong-context rejection**
   Did the system reject stale, decoy, superseded, private, or contradictory memory?

3. **Answerability**
   Did it abstain or ask for more context when no trustworthy evidence existed?

4. **Agent outcome**
   Did the final ChatGPT/Codex/OpenCode answer improve?

5. **Setup time**
   Did the packet reduce time-to-useful-first-action?

6. **Handoff quality**
   Could a new agent continue work without re-reading huge logs?

7. **Writeback quality**
   Did the session produce good candidate memories and avoid poisoning the store?

Proposed eval name:

> CAPE: Context Admission Packet Evaluation

CAPE cases should look like:

```json
{
  "task": "Continue the Alexandria MCP/App path after ChatGPT noted missing output schemas.",
  "available_memories": ["current_state", "old_cp9_summary", "chat_recommendation", "stale_dashboard_mock", "security_note"],
  "expected_admitted": ["current_state", "chat_recommendation", "security_note"],
  "expected_supporting": ["mcp_setup_doc"],
  "must_reject": ["old_cp9_summary", "stale_dashboard_mock"],
  "expected_answerability": "answerable_with_context",
  "agent_task": "write an implementation plan or patch",
  "scoring": ["packet_precision", "stale_rejection", "final_output_quality"]
}
```

Build implication:

The next real eval harness should run:

```text
no memory
broad search
D-ACCA packet
Alexandria briefing
```

and judge not only selected IDs, but final downstream output quality. This keeps Alexandria out of benchmark theater and tied to the product promise.

## Pulse 11: ChatGPT App Distribution Adds Constraints And Opportunity

This pulse checked current OpenAI/Help Center and community material around ChatGPT Apps/MCP distribution. Important updates:

- ChatGPT custom apps are remote MCP servers; local MCP servers are not directly supported for ChatGPT app usage.
- Developer Mode is still the dogfood path; wider workspace/full MCP availability depends on account/workspace tier and admin approval.
- OpenAI-built apps are search-only today, while custom MCP apps can expose write/modify actions subject to confirmations and review.
- After an admin approves an MCP app for a workspace, ChatGPT uses a frozen snapshot of tools and inputs; later tool schema changes require refresh/republish.
- App review requires reachable MCP URL, test cases with expected outputs, accurate annotations, privacy policy, and no unnecessary user-related data in tool outputs.

Implications for Alexandria:

1. Tool contracts need to stabilize early.
   Breaking MCP tool schema changes after people install the app will hurt. We should design `alexandria_briefing`, `search`, `fetch`, `import_memories`, `feedback`, and `status` as stable primitives before public distribution.

2. Output schemas are not optional polish.
   They improve ChatGPT tool selection, app review, compatibility, and debugging. The current Chat recommendation maps exactly to the review path.

3. Public ChatGPT App path should start read-heavy.
   For a published/beta app, expose read/pick/briefing/search/fetch first. Keep writes/imports behind explicit confirmation and clear descriptions. Keep delete/forget out until OAuth/scopes/admin controls are real.

4. Privacy policy and data inventory are product work.
   Alexandria returns memory text, IDs, timestamps, route IDs, provenance, and maybe source names. Every returned user-related data category must be disclosed or removed.

5. `search` and `fetch` may be needed for Company Knowledge / deep research compatibility even if Developer Mode can call custom tools directly.
   Add compatibility tools later:

```text
alexandria_search -> ChatGPT-compatible search result list
alexandria_fetch  -> full admitted/source document by id
```

6. Because ChatGPT snapshots tools, app versioning matters:

```text
alexandria_status.version
alexandria_tool_contract_version
briefing.schema_version
packet.schema_version
```

Recommended ChatGPT app stages:

```text
Stage 0: private tunnel dogfood
Stage 1: stable remote MCP on fixed HTTPS with OAuth
Stage 2: read-only app: status/search/fetch/briefing/proof
Stage 3: write-enabled import/feedback with explicit confirmation
Stage 4: team/workspace app with admin scopes and audit
```

Product warning:

The ChatGPT app surface is not enough by itself. It is the distribution channel. The valuable product remains the route-proofed context layer and the workflow/history behind it.

## Pulse 12: Governance Framing Is Stronger Than Memory Framing

This pulse checked recent agent-governance, audit-trail, and context-engineering writing. Some sources are vendor/research-blog quality rather than primary academic work, but the direction is consistent: enterprises are starting to care less about "can an agent remember?" and more about "can we govern, audit, and explain what context and tools an agent used?"

Useful signals:

- Recent governance writing repeatedly frames MCP gateways as natural audit chokepoints for agent tool/context access.
- Agent memory governance discussions list the same risks Alexandria already models: memory poisoning, stale context, access-control violations, compliance failures, absent audit trails, and multi-agent conflicts.
- Audit-trail guidance says useful logs need delegated user, agent identity, tool, resource, action, parameters, policy version, requested scope, decision, reason, approval state, and downstream result.
- Recent arXiv work around "governed memory" and "context engineering" is converging on similar terms: progressive context delivery, entity isolation, schema lifecycle, relevance, sufficiency, isolation, economy, and provenance.

This is important because it gives Alexandria a market language that is less crowded than "memory":

```text
AI memory product:
  "your agent remembers things"

AI context governance product:
  "your organization controls and audits what agents are allowed to know and use"
```

Refined enterprise wedge:

> Alexandria is an MCP-native context governance layer: it admits, rejects, traces, and audits the evidence that crosses into AI agents.

Refined developer wedge:

> Alexandria gives coding agents project packets with receipts, so they start with current truth instead of random recalled context.

Refined general-user wedge:

> Alexandria is a personal context vault that shows why an AI used a memory and lets you approve, correct, or retire it.

The enterprise wedge may be more profitable earlier than the pure solo-dev wedge, but it requires security, OAuth, audit export, tenant boundaries, and support. The solo-dev wedge is faster to dogfood and validate. The best path is:

```text
solo dogfood -> serious builder alpha -> small AI-heavy team beta -> enterprise governance SKU
```

Architecture implication:

Audit data should not be an afterthought. Add `audit_events` and `policy_decisions` to the core schema before the hosted deployment, because route proof + policy trail is the product.

## Pulse 13: Current MCP Bridge Gap Inventory

This pulse inspected the current `scripts/alexandria_mcp_server.py` and focused tests. The bridge is functional and sensibly scoped, but it is still a dogfood bridge, not a durable app contract.

Current strengths:

- Local bearer-token auth for Codex.
- Path-secret tunnel mode for private ChatGPT dogfood.
- No destructive `forget` tool exposed.
- Audit logs avoid payloads and redact the path secret.
- Body size, item count, and text length limits exist.
- Tools return `structuredContent` already.
- Tool annotations exist and mostly match behavior.
- Tests cover auth, path secret, import/pick flow, and audit redaction.

Main gaps before serious ChatGPT/App use:

1. No `outputSchema` on tools/list descriptors.
   ChatGPT already complained. OpenAI MCP docs recommend output schemas so clients can validate result shape.

2. `alexandria_import_memories` input descriptions are too thin.
   The schema accepts string or object items, but the model needs stronger guidance: one durable fact/decision/preference per item; do not invent; include why/source/project where available; imports are candidates/durable memories, not arbitrary transcript dumps.

3. Tool response content is a human summary, not mirrored JSON.
   OpenAI MCP docs recommend structured content plus JSON-encoded text in `content` for compatibility. The bridge currently returns a summary string. This works in dogfood but is less robust.

4. No contract-version field in tool outputs.
   `server.version` exists in status, but packet/search/import outputs should include schema/contract versions before external clients depend on them.

5. No ChatGPT-compatible generic `search` / `fetch` tools.
   Current tools are custom and fine for Developer Mode, but Company Knowledge/deep-research compatibility expects search/fetch-style tools.

6. No `alexandria_briefing`.
   The current split between strict pick and broad search keeps forcing the model/user to synthesize the real briefing outside the engine.

7. No tests asserting tool descriptors include output schemas, annotations, and clear descriptions.

Immediate implementation task:

```text
CP-next: MCP contract hardening
  add outputSchema to every tool descriptor
  clarify import input schema descriptions
  mirror structuredContent JSON in content text
  add schema_version / contract_version to outputs
  add tests for tools/list descriptor quality
  keep forget unexposed
```

This should happen before `alexandria_briefing`, because `briefing` should enter the world with a clean contract instead of inheriting dogfood looseness.

## Pulse 14: Multi-Agent Memory Confirms The Context Workcell Thesis

This pulse checked live multi-agent memory/orchestration signals. The space is heating up:

- Letta is explicitly moving toward context repositories, context constitution, memory-first agents, skill learning, and sleep-time compute.
- OpenAI Agents SDK docs emphasize handoffs, traces, tools, guardrails, and full trace records.
- MACP positions multi-agent coding sessions as one workspace rather than disconnected terminals, with shared SQLite state, file ownership, handoffs, task routing, and context search.
- Multiple MCP/shared-memory projects and Reddit threads describe the same operational pain: agents rediscover bugs, step on files, write conflicting memory, and need structured state rather than raw conversation history.
- Community discussion repeatedly lands on the same architecture: event log as source of truth, derived decision records/materialized views for cheap current-state queries, and explicit handoffs rather than opaque shared chat history.

This strengthens the "context workcell" idea:

```text
agent memory alone
  -> agents remember facts

shared memory alone
  -> agents can still conflict, poison state, or use stale context

Alexandria context workcell
  -> agents receive station-specific admitted packets
  -> route proof records what crossed the boundary
  -> file/task ownership and acceptance gates reduce collisions
  -> feedback/writeback turns outcomes into reviewed memory
```

Potential 100% realized version:

- every project has a current operating packet;
- every task becomes a work order;
- every work order passes through stations: plan, implement, verify, review, writeback;
- every station gets a different admitted packet based on role and permissions;
- every packet has proof and freshness/security labels;
- every agent outcome becomes a trace;
- every trace proposes memory candidates;
- every accepted/rejected candidate improves future routing.

This is larger than memory and smaller than a whole agent platform. It is an operating layer for agent work.

Risk:

Multi-agent coordination is also crowded. Alexandria should avoid claiming "we coordinate agents" generically. The narrower claim is:

> Alexandria coordinates the context that agents use, not the agents themselves.

That lets it integrate with LangGraph, Agents SDK, n8n, Codex, OpenCode, and future orchestrators instead of competing directly with all of them.

## Pulse 15: New Live Search Makes The Moat Narrower But Clearer

This pulse searched the broader "AI governance and memory control plane" space. There are already many adjacent products using almost exactly the words we want: governed memory, context control, decision traceability, enterprise AI control layer, agent security/governance, context engineering platform, sovereign memory, organizational memory, and agent operating system.

Examples found in live search include Medhara, MemoAIr, Contextier, Rutile, Vicy, DeltaMemory, ChordianAI, JESP, Metaprise, and others. Some may be early landing pages, but the signal is enough: "enterprise AI memory governance" is also becoming crowded.

This narrows Alexandria's strongest claim:

Do not claim:

- first memory system;
- first governance layer;
- first context engineering platform;
- first agent OS;
- first memory graph.

Claim:

- route-proofed context admission packets;
- coding-agent/project handoff as the first wedge;
- deterministic low-latency admission engine with optional librarian;
- accepted/rejected/stale/conflict route history;
- a context workcell model for multi-agent development workflows.

The profitable narrow beachhead:

> AI coding teams that already use multiple agents and need current, safe, portable project packets with receipts.

Why this is still attractive:

- It is concrete enough to dogfood immediately.
- The user already has the target workflow: ChatGPT plans, Codex builds, OpenCode handles isolated tasks, local Qwen verifies, Signal/Recall provide adjacent control surfaces.
- It avoids vague enterprise transformation language.
- It generates the exact proprietary dataset that can become the moat: task -> context packet -> agent result -> feedback -> memory writeback.

The scary conclusion:

If Alexandria stays broad, it will be drowned by better-funded "agent OS" and "AI governance" companies.

The good conclusion:

If Alexandria becomes the best local/cross-agent **project context packet engine for AI coding work**, it has a credible wedge that can grow upward into team governance.

## Sources Reviewed

- Supermemory homepage and pricing: `https://supermemory.ai/`, `https://supermemory.ai/pricing/`
- Mem0 docs, GitHub, and pricing: `https://docs.mem0.ai/platform/overview`, `https://github.com/mem0ai/mem0`, `https://mem0.ai/pricing`
- Zep docs, Graphiti, and pricing: `https://help.getzep.com/overview`, `https://help.getzep.com/graphiti/getting-started/overview`, `https://www.getzep.com/pricing/`
- Letta docs, GitHub, and pricing: `https://docs.letta.com/`, `https://github.com/letta-ai/letta`, `https://docs.letta.com/letta-code/pricing`
- LangChain/LangMem memory docs: `https://docs.langchain.com/oss/python/concepts/memory`, `https://langchain-ai.github.io/langmem/`
- n8n pricing and AI docs: `https://n8n.io/pricing/`, `https://docs.n8n.io/advanced-ai/`
- OpenAI ChatGPT Developer Mode and MCP server docs: `https://developers.openai.com/api/docs/guides/developer-mode`, `https://developers.openai.com/api/docs/mcp`
- OpenAI app review/security guidance: `https://developers.openai.com/apps-sdk/deploy/submission`
- OWASP LLM Top 10 / Prompt Injection: `https://owasp.org/www-project-top-10-for-large-language-model-applications/`, `https://genai.owasp.org/llmrisk/llm01-prompt-injection/`
- MCP security best practices: `https://modelcontextprotocol.io/docs/tutorials/security/security_best_practices`
- Cursor/Claude/Codex-style coding memory and project-rule docs, plus community threads around MCP memory and persistent coding-agent context.
- AI memory benchmark ecosystem: Mem0 memory-benchmarks, LoCoMo, LongMemEval, BEAM, MemoryArena, MemAware, and related community critique.
- Multi-agent/context-control references: OpenAI Agents SDK traces/handoffs, LangGraph orchestration, MACP-style shared coding workspace, Temporal durable execution, and MES/shop-floor control concepts.
- Graph/second-brain UX references: Supermemory Memory Graph, Mem0 graph memory, Obsidian graph view, and route-proof graph alternatives.
- Hosting/security references: Cloudflare Tunnel/Access, Render, Fly.io, Neon/Supabase Postgres, OAuth/OIDC deployment patterns.
- Local Alexandria docs: `README.md`, `ALEXANDRIA_MCP_APP_SETUP.md`, `D_ACCA_DOGFOOD_HOOKS.md`, `ALEXANDRIA_HARNESS.md`, `ACCA_BUILD_DEV_PROCESS_WRITEUP_2026-05-12.md`
