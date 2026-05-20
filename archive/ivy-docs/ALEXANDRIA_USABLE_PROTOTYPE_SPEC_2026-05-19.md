# Alexandria Usable Prototype Spec

Date: 2026-05-19

Scope: product and UX specification for a usable Alexandria web/local application prototype.

Status: design target, not implementation. This document intentionally avoids code except for naming contracts and acceptance criteria.

## Goal

Build Alexandria as a local-first context library and agent command desk.

The user should be able to:

- talk to an AI agent that can read, summarize, search, visualize, and route local knowledge;
- inspect what Alexandria selected, rejected, inferred, and noted from memories across workspaces;
- create workspaces and sort stored memories into those workspaces;
- control which stored memories are available to agents, which remain stored but hidden, and which are forgotten;
- search, filter, inspect, connect, promote, downgrade, archive, and forget memory records;
- compile context packets for Codex, OpenCode, Qwen, ChatGPT, or other agent harnesses;
- launch or assist agent loops on remote/local machines while Alexandria supplies relevant context and records progress;
- hand off prepared context into a ChatGPT conversation with the text already placed in the composer, waiting for the user to send;
- review chat history, context packet history, agent run history, and memory provenance.

Alexandria is not a lifestyle assistant. It is a library. Users arrive with intent: find something, understand something, compile context, supervise agents, audit memory, or clean the catalog. The system should be quiet, precise, inspectable, and strict.

## Current Local Grounding

The local Alexandria service is live and exposes a useful hook surface:

- `GET /health`
- `GET /hooks`
- `GET /memories`
- `GET /search`
- `GET /proof/{route_id}`
- `GET /graph`
- `POST /ingest`
- `POST /packet`
- `POST /feedback`
- `POST /graph/update`
- `POST /forget`

The live MCP status reports an indexed backend and a local root under `C:\ivy-data\alexandria\engine`.

Existing IVY work also provides:

- passive SQLite memory ledger;
- FTS5/LIKE search;
- deterministic vector-ish retrieval fallback;
- hybrid memory search;
- memory packet preview;
- route proof and packet evaluation concepts;
- MoME/MoCE policies for task-specific packet assembly;
- Signal/Recall architecture notes for event logs, boards, artifacts, asks, approvals, and context snapshots;
- an existing mock frontend under `artifacts/alexandria_mock_frontend`.

This spec assumes Alexandria v0 should stand on top of that local hook surface before inventing a larger platform.

## Design Philosophy

### Library, Not Companion

Alexandria should behave like a serious research library:

- it does not flatter the user;
- it does not over-personalize the interface;
- it does not invent memory because the user might like it;
- it does not hide provenance behind cheerful summaries;
- it does not recommend for entertainment;
- it does not use decorative UI when dense inspection is needed.

The user enters to perform work. Alexandria helps by making the catalog, evidence, context packets, and agent activity legible.

### Intent-First

Every primary screen must answer one of these intents:

- "Find the relevant memory."
- "Understand why this was selected."
- "Compile context for this agent."
- "Control who can see this memory."
- "See what agents are doing."
- "Clean or correct the catalog."
- "Reconstruct what happened."

If a UI element does not serve one of these intents, remove it or move it to settings.

### Evidence Over Vibes

The application must show:

- source path, URL, commit, conversation, run, or artifact;
- when a memory was created and last observed;
- who or what created it;
- whether it is user-authored, system-derived, agent-derived, imported, inferred, or stale;
- why it entered a packet;
- why other plausible records were rejected;
- what access policy applies.

### Model-Agnostic, Harness-Agnostic

Alexandria stores and routes context. Models are clients.

Supported clients should include:

- Codex;
- OpenCode;
- Qwen through llama.cpp or a local harness;
- ChatGPT;
- scripted workers;
- future MCP clients;
- remote PCs reachable through a configured harness.

No memory record should be shaped only for one provider.

## Product Shape

Alexandria has five top-level surfaces:

1. **Chat**
   Conversational command surface for asking questions, compiling packets, and launching supervised workflows.

2. **Library**
   Search, filter, inspect, edit, connect, archive, hide, and forget memories.

3. **Workspaces**
   Project spaces that group memories, sources, agents, tools, packet policies, and access grants.

4. **Packets**
   Context packet compiler, packet history, route proofs, rejected evidence, export targets, and replay.

5. **Harnesses**
   Local/remote machines, agent adapters, running jobs, helper loops, approvals, artifacts, and notifications.

Secondary surfaces:

- **Insights**
  Things Alexandria noticed, with proof and action controls.

- **Sources**
  Repositories, folders, docs, chat imports, Signal logs, Recall boards, run artifacts, databases, and uploads.

- **Audit**
  Append-only timeline of memory writes, packet compiles, access grants, forget operations, agent launches, and user approvals.

- **Settings**
  Local service, storage, models, tokens, harnesses, notification channels, privacy, export/import, and backups.

## Core Vocabulary

Use precise names in the implementation, and friendlier names only where they help the UI.

| Concept | UI Label | Meaning |
|---|---|---|
| Memory record | Memory | Durable stored unit with provenance and state. |
| Graph node | Node or neuron | A memory as placed in a graph or board. "Neuron" is optional visual language, not the database term. |
| Context packet | Packet | Model-visible bundle of selected evidence for a target task. |
| Route proof | Proof | Debug/audit evidence explaining packet selection and rejection. |
| Insight | Insight | A proposed pattern, risk, reminder, or conclusion derived from memories. |
| Workspace | Workspace | Scoped project or domain grouping memories, sources, policies, and agents. |
| Source | Source | Repo, file tree, chat, board, run artifact, database, import, or service that produced memory. |
| Harness | Harness | A configured machine or agent runtime Alexandria can command or assist. |
| Agent run | Run | One launched or monitored agent workflow. |
| Access grant | Grant | Policy that allows a model, tool, workspace, or harness to read certain memories. |
| Forget tombstone | Tombstone | Record that something was deleted, without retaining the deleted content. |

Avoid changing labels randomly. A user must be able to learn the system once and trust it.

## Information Architecture

### Global Layout

Desktop layout:

- left sidebar, fixed width;
- main work area;
- optional right inspector drawer;
- command palette available everywhere;
- global search input available from sidebar or keyboard;
- status bar showing local service, active workspace, selected harness, and packet policy.

Sidebar order:

1. Chat
2. Library
3. Workspaces
4. Packets
5. Harnesses
6. Insights
7. Sources
8. Audit
9. Settings

The active workspace selector should sit near the top or bottom of the sidebar and always show:

- workspace name;
- memory access mode;
- active harness status;
- packet policy.

Right inspector drawer:

- opens for selected memory, packet, insight, source, workspace, or run;
- never replaces the main view;
- supports copy, export, open source, edit metadata, access control, proof, and audit.

### Mobile Layout

Mobile should be a serious control surface, not a reduced toy:

- bottom navigation for Chat, Library, Workspaces, Packets, Harnesses;
- search button always visible;
- inspector opens as full-height sheet;
- destructive actions require a confirmation sheet;
- agent approvals and blocked asks must be readable and actionable from phone.

Do not hide memory access controls on mobile. It is exactly where urgent approvals often happen.

## Primary User Flows

### Flow 1: Ask Alexandria A Question

Example: "What context matters for the Signal PR from yesterday?"

Steps:

1. User opens Chat.
2. User types or pastes question into the composer.
3. User can optionally attach a workspace, source, repo, file, PR URL, packet policy, or harness target.
4. User clicks Send or presses Ctrl+Enter.
5. Alexandria creates a chat turn.
6. Alexandria runs retrieval against accessible memory only.
7. Alexandria displays a streaming answer if enabled.
8. A "Context used" pill appears above or below the answer.
9. User clicks the pill.
10. Right inspector opens with:
    - selected memories;
    - rejected candidates;
    - route proof;
    - packet budget;
    - access policy used;
    - stale/conflict warnings;
    - exact model-visible text.
11. User can mark the answer useful, wrong, partial, stale, or unsafe.
12. Feedback writes to Alexandria feedback, not to memory content unless the user explicitly saves a correction.

Acceptance:

- the answer is not enough by itself;
- the user can always inspect the evidence;
- the UI never implies inaccessible memories were used;
- if retrieval is empty, the answer says so and offers search/import/attach actions.

### Flow 2: Compile Context For Qwen/OpenCode/Codex

Example: "I have a PR on this project. Supply relevant context to Qwen3.6 on OpenCode on machine A. Read PR and main, refer to the context, return a SWOT analysis."

Steps:

1. User types the command in Chat.
2. Alexandria parses target:
   - workspace/project;
   - PR or branch;
   - harness: machine A;
   - agent: OpenCode;
   - model: Qwen3.6;
   - task: PR/main comparison and SWOT.
3. Alexandria opens a "Planned Run" card before launch.
4. Card shows:
   - target machine;
   - repository;
   - branches/PR;
   - selected memory scope;
   - packet policy;
   - tools needed;
   - whether codebase read access is required;
   - whether writes are disabled;
   - expected output artifact.
5. User reviews and clicks Launch.
6. Alexandria compiles a packet.
7. Alexandria sends packet and task to harness.
8. Harness reads PR and main.
9. Agent produces SWOT analysis.
10. Alexandria stores:
    - run request;
    - packet id;
    - proof id;
    - agent transcript;
    - final artifact;
    - source refs;
    - any proposed memories as drafts.
11. User receives result in Chat and Harnesses.

Required controls on the Planned Run card:

- Edit context
- Preview packet
- Change target harness
- Change model
- Disable writes
- Require approval before edits
- Set timeout
- Set max loops
- Set notify condition
- Launch
- Cancel

Acceptance:

- no remote harness action launches invisibly;
- the final SWOT cites code and memory context separately;
- memory packet proof is attached to the run;
- agent writes are impossible unless the run grants write permissions.

### Flow 3: Prepare A ChatGPT Conversation

Example: "Set up a ChatGPT conversation with relevant context."

Target UX:

1. User asks Alexandria for a ChatGPT handoff.
2. Alexandria asks for missing scope only if needed.
3. Alexandria compiles a packet for ChatGPT.
4. Alexandria shows a handoff card:
   - target: ChatGPT;
   - workspace;
   - packet size;
   - included memories;
   - omitted sensitive memories;
   - opening behavior: new chat or existing chat.
5. User clicks "Open ChatGPT Draft".
6. Browser opens ChatGPT.
7. A new or selected existing conversation opens.
8. The composed prompt and context are inserted into the message box.
9. The message is not sent automatically.
10. User reviews and manually sends.

Important constraint:

- Alexandria should never silently submit to ChatGPT on the user's behalf unless an explicit future automation mode is created and approved.

Fallback if browser injection is unavailable:

- show "Copy ChatGPT Draft";
- show exact packet and prompt;
- include a "Copy all" button;
- preserve the handoff in packet history.

Acceptance:

- the user can see what will be pasted before opening ChatGPT;
- private/hidden memories are omitted by policy;
- the handoff artifact remains available for replay.

### Flow 4: Launch A Parallel Security Agent Loop

Example: "Launch a loop on Codex GPT-5.5 medium that identifies and fixes P0 and P1 security bugs, loops until zero bugs, packages an MSI release binary, and notifies me with an executive summary. Launch a helper agent that continuously supplies and reads incoming context from Codex and assists it."

Alexandria should not take this literally as unlimited authority. It should convert it into a bounded supervised plan.

Planned run should include:

- primary agent: Codex GPT-5.5 medium;
- helper agent: context assistant;
- workspace/repo;
- severity scope: P0/P1 security only;
- allowed actions: read code, run tests, edit code, build MSI if configured;
- prohibited actions: credential exfiltration, destructive git reset, publishing release without approval;
- loop condition: run security scan/review, fix, verify, repeat until no P0/P1 findings or max loops reached;
- max loops;
- max runtime;
- required tests;
- packaging command;
- release artifact path;
- notify condition;
- final executive summary template.

User interaction:

1. User sends command.
2. Alexandria builds plan.
3. UI shows "High authority run requires approval."
4. User reviews:
   - repo;
   - branch;
   - write permissions;
   - packaging command;
   - loop limits;
   - notification target.
5. User clicks Launch.
6. Harnesses screen shows:
   - primary agent status;
   - helper agent status;
   - current loop;
   - current finding count;
   - changed files;
   - tests run;
   - build status;
   - blocked approvals;
   - latest transcript segment.
7. Helper agent can read incoming context and propose packets.
8. Helper cannot override safety or grant itself more access.
9. When complete, Alexandria sends executive summary and stores run artifacts.
10. Before push/release, Alexandria asks for explicit approval.

Acceptance:

- no infinite loop without visible loop cap;
- user sees every authority grant before launch;
- helper agent is subordinate to policy;
- "zero bugs" means zero current P0/P1 findings from the configured scanners/reviews, not universal security proof;
- MSI packaging is verified by file existence, signature/checksum if configured, and build logs.

### Flow 5: Manage Memory Access

States:

- **Active**: stored and visible in Library.
- **Agent-readable**: can be used in packets for selected agents/workspaces.
- **Stored private**: retained but never sent to agents.
- **Draft**: proposed memory waiting for user review.
- **Stale**: retained but downranked and warning-tagged.
- **Archived**: retained for history, hidden from default search.
- **Forgotten**: content deleted; optional tombstone keeps deletion audit.
- **Rejected**: proposed or imported item denied as memory.

Per-memory actions:

- Open
- Edit title
- Edit tags
- Assign workspace
- Change state
- Change access
- Show proof
- Show source
- Show graph
- Pin
- Mark stale
- Archive
- Forget
- Copy citation
- Add relationship
- Split memory
- Merge memories
- Convert to runbook
- Convert to workspace rule
- Use in packet

Bulk actions:

- Select all visible
- Assign workspace
- Add/remove tag
- Set access
- Archive
- Mark stale
- Export
- Forget selected

Forget behavior:

1. User clicks Forget.
2. Confirmation explains:
   - content will be removed;
   - derived vectors/index entries will be removed;
   - future packets cannot use it;
   - a tombstone may remain for audit without content.
3. User chooses:
   - forget content and keep tombstone;
   - forget content and remove audit where legally/locally allowed;
   - cancel.
4. Operation appears in Audit.

Acceptance:

- "hidden from agents" is not the same as deleted;
- "forgotten" actually removes model-usable text and embeddings;
- users can verify access state from Library and Packet proof.

## Chat Surface

### Composer

Required elements:

- multiline text input;
- Send button;
- Attach button;
- workspace selector;
- packet policy selector;
- target selector: answer locally, compile packet, launch harness, prepare ChatGPT, create memory;
- tools menu;
- command history;
- draft restore;
- token/context estimate if a packet is attached.

Composer interactions:

- Enter inserts newline or sends depending on setting.
- Ctrl+Enter sends.
- Up arrow on empty composer opens previous message.
- Drag file into composer creates an attachment draft.
- Pasting a URL prompts source classification.
- Typing `@workspace` filters workspaces.
- Typing `#tag` filters/attaches tags.
- Typing `/` opens command menu.

### Message Types

Chat must support:

- user message;
- Alexandria answer;
- context packet card;
- planned run card;
- running agent card;
- blocked approval card;
- handoff card;
- memory draft card;
- insight card;
- error card;
- source import card;
- audit event card.

Every card needs:

- timestamp;
- source/workspace;
- status;
- open inspector action;
- copy action;
- relevant retry or edit action.

### Chat History

Chat history is a first-class feature.

Required:

- list of conversations;
- search across messages;
- search within current conversation;
- filter by workspace;
- filter by target model/harness;
- filter by packet id;
- filter by date;
- rename conversation;
- pin conversation;
- archive conversation;
- export conversation;
- link conversation to workspace;
- show which memories were created from the conversation;
- show which packets were used in the conversation.

Memory policy:

- chat text is not automatically durable memory;
- Alexandria may propose memory drafts from chat;
- user must approve durable memory writes unless a workspace has an explicit ingestion rule.

## Library Surface

### Library Main View

Default view should be a dense table/list, not a decorative board.

Columns:

- checkbox;
- title;
- text preview;
- workspace;
- kind;
- source;
- authority;
- access;
- state;
- tags;
- created/observed date;
- last used in packet;
- conflict/stale indicator.

Controls:

- search box;
- saved filters;
- sort dropdown;
- group by workspace/source/kind/state/access;
- view toggle: table, cards, graph, timeline;
- bulk actions;
- import button;
- new memory button;
- advanced query builder.

Search modes:

- keyword;
- semantic;
- hybrid;
- exact phrase;
- source path;
- tag;
- date range;
- state/access;
- "used in packet";
- "not used recently";
- "has conflicts";
- "has no source";
- "drafts only";

### Memory Detail Inspector

The inspector must show:

- canonical text;
- summary;
- workspace;
- source family;
- exact source URI/path;
- provenance chain;
- authority/confidence;
- access policy;
- state;
- tags;
- relationships;
- packet usage history;
- edit history;
- feedback history;
- derived embeddings/index status;
- conflict/stale warnings;
- raw JSON for advanced users.

Actions:

- edit;
- save as draft;
- approve;
- reject;
- make agent-readable;
- make private;
- mark stale;
- archive;
- forget;
- open source;
- copy as citation;
- add to packet;
- create insight from memory;
- create workspace rule from memory.

### Draft Memory Review

Draft memory queue should show:

- proposed memory text;
- source excerpt;
- who proposed it;
- why it was proposed;
- target workspace;
- suggested tags;
- suggested access state;
- duplicate candidates;
- conflict candidates.

Actions:

- approve as active;
- approve as private;
- edit then approve;
- reject;
- reject and create rule;
- merge with existing;
- mark source as ignored.

Acceptance:

- no model-authored memory becomes trusted silently;
- duplicates and conflicts are visible before approval.

## Workspaces

### Workspace Definition

A workspace is a scope over:

- memories;
- sources;
- repositories;
- chats;
- packets;
- agents;
- harnesses;
- rules;
- access grants;
- insights;
- run history.

Example workspaces:

- `Ivy`
- `Alexandria`
- `SignalMVP`
- `MoME-MoCE`
- `Personal private`

### Workspace List

Each workspace row/card should show:

- name;
- description;
- source count;
- memory count;
- draft count;
- private memory count;
- stale memory count;
- last activity;
- connected harnesses;
- default packet policy;
- access mode.

Actions:

- open;
- create;
- rename;
- archive;
- duplicate;
- export;
- manage sources;
- manage access;
- connect harness;
- compile packet;
- view insights.

### Create Workspace Flow

1. User clicks New workspace.
2. Dialog asks:
   - name;
   - description;
   - local folder/repo optional;
   - default access mode;
   - default packet policy;
   - whether to scan/import sources now;
   - whether memories start private or agent-readable.
3. User clicks Create.
4. Workspace opens to Overview.
5. If source was attached, import job is visible.

Default:

- new memories should start private or draft unless the user chooses agent-readable.

### Workspace Overview

Sections:

- recent memories;
- open draft memories;
- latest packets;
- active agent runs;
- connected sources;
- insights needing review;
- stale/conflict warnings;
- workspace rules;
- access summary.

Workspace tabs:

- Overview
- Memories
- Sources
- Packets
- Agents
- Insights
- Rules
- Audit
- Settings

## Packets

Packets are the core product. They are how Alexandria becomes useful to other AI systems.

### Packet Builder

Inputs:

- task/query;
- target model/tool;
- workspace scope;
- source scope;
- memory states allowed;
- access grants;
- max tokens/chars;
- policy/strategy;
- freshness requirements;
- include/exclude tags;
- output format;
- mode: answer, code, audit, handoff, runbook, PR review, security review, release.

Output preview:

- model-visible packet;
- selected evidence list;
- rejected evidence list;
- route proof;
- token/char budget;
- warnings;
- target adapter formatting.

Actions:

- compile;
- recompile;
- edit query;
- pin memory;
- remove selected memory;
- include rejected memory with reason and required access change;
- export markdown;
- export JSON;
- send to chat;
- send to harness;
- prepare ChatGPT draft;
- save as packet template.

### Packet History

List columns:

- packet id;
- query/task;
- workspace;
- target;
- policy;
- selected memory count;
- rejected candidate count;
- token/char size;
- answerability;
- warnings;
- created time;
- used by run/chat.

Actions:

- open;
- replay;
- compare;
- export;
- mark bad;
- attach feedback;
- delete packet artifact if allowed.

### Packet Proof Inspector

Must show:

- route id;
- strategy;
- activated experts;
- selected evidence;
- rejected evidence;
- authority chain;
- stale/conflict checks;
- safety/taint checks;
- budget decisions;
- abstention reason if any;
- exact text sent to model.

UX requirement:

- proof detail can be technical, but the first view must be readable:
  - "Included because..."
  - "Rejected because..."
  - "Risk..."
  - "Missing..."

Acceptance:

- a user can audit a bad answer by tracing it to packet selection;
- a user can correct packet behavior through feedback and memory edits.

## Insights

Insights are observations Alexandria proposes from memory and agent activity.

Examples:

- "Codex security reviews repeatedly fail when PR context is omitted."
- "This runbook appears stale because newer runs use a different command."
- "Two workspaces disagree on the Qwen launch flags."
- "This memory is frequently selected but has low authority."
- "A private memory almost matched this packet but was excluded."

Insight states:

- new;
- saved;
- dismissed;
- converted to memory;
- converted to rule;
- stale;
- wrong.

Insight cards must show:

- claim;
- why Alexandria thinks this;
- evidence memories;
- affected workspaces;
- confidence;
- suggested action;
- buttons:
  - Save
  - Dismiss
  - Show proof
  - Create rule
  - Create memory
  - Mark wrong

Important:

- insights are not durable truth until approved or converted.

## Harnesses

### Harness Definition

A harness is a controlled runtime endpoint:

- local PC;
- remote PC;
- server;
- VM;
- container;
- existing Codex environment;
- OpenCode runtime;
- Qwen llama.cpp runtime;
- scripted worker;
- browser automation surface.

Harness record:

- name;
- machine id;
- host;
- transport;
- available agents;
- available models;
- available tools;
- workspace roots;
- security policy;
- online status;
- last heartbeat;
- capabilities;
- approval requirements;
- logs path;
- artifact path.

### Harness Setup Flow

1. User opens Harnesses.
2. User clicks Add harness.
3. Choose:
   - this machine;
   - remote Windows PC;
   - remote Linux server;
   - existing Codex/OpenCode environment;
   - manual adapter.
4. Alexandria shows setup instructions for that environment.
5. User installs or starts a small harness service.
6. Harness appears as Pending.
7. User verifies pairing code or token.
8. Alexandria runs capability check:
   - shell available or not;
   - git available;
   - Node/Python available;
   - models available;
   - llama.cpp available;
   - browser available;
   - write permissions;
   - artifact folder;
   - notification channel.
9. User names harness and assigns workspaces.
10. Harness becomes Available.

### Harness Dashboard

Columns/cards:

- status;
- active runs;
- queued runs;
- machine load;
- model availability;
- last heartbeat;
- workspace grants;
- pending approvals;
- recent failures.

Actions:

- open harness;
- start/stop;
- edit capabilities;
- rotate token;
- assign workspace;
- launch run;
- view logs;
- collect diagnostics;
- disable.

### Run Dashboard

For every running agent:

- run id;
- task;
- workspace;
- harness;
- model;
- agent type;
- permissions;
- loop count;
- status;
- current step;
- transcript tail;
- artifacts;
- changed files;
- tests run;
- blocked asks;
- packet id;
- helper agents;
- notify policy;
- stop button.

Controls:

- pause;
- resume;
- stop;
- send message;
- attach more context;
- request status;
- open transcript;
- open artifacts;
- revoke write access;
- escalate to user;
- mark result useful/wrong.

Acceptance:

- long-running work is never invisible;
- user can stop or inspect every run;
- helper agents cannot make hidden changes to policy or access.

## Sources

Sources are how Alexandria gets evidence.

Supported source types:

- local folder;
- git repository;
- PR/branch metadata;
- file upload;
- chat transcript;
- Codex/OpenCode transcript;
- Signal event log;
- Recall board export;
- run artifact folder;
- SQLite database;
- JSONL;
- markdown docs;
- PDF/doc/spreadsheet if import tooling exists.

Source states:

- connected;
- indexing;
- indexed;
- paused;
- failed;
- ignored;
- removed.

Source controls:

- connect;
- disconnect;
- rescan;
- pause indexing;
- view extracted memories;
- view rejected items;
- set default workspace;
- set default access;
- set import rules;
- clear indexed data;
- remove source.

Import rules:

- never import secrets;
- start as drafts;
- start as private;
- auto-approve runbook files;
- auto-tag by folder;
- ignore generated files;
- ignore build outputs;
- retain source excerpts or only citations.

## Memory Governance

### Access Matrix

Access must be explicit along four axes:

1. Storage:
   - stored;
   - archived;
   - forgotten.

2. Visibility:
   - visible in Library;
   - hidden from default views;
   - private.

3. Agent readability:
   - no agents;
   - selected workspace agents;
   - selected harnesses;
   - selected model/provider;
   - all local agents;
   - external providers allowed.

4. Actionability:
   - read only;
   - can guide suggestions;
   - can create tasks;
   - can authorize actions only with approval;
   - never actionable.

### Required Access UI

Every memory detail must show:

- "Stored: yes/no"
- "Visible in Library: yes/no"
- "Allowed in packets: yes/no"
- "Allowed for external AI: yes/no"
- "Allowed for this workspace: yes/no"
- "Actionable: yes/no"

Every packet must show:

- memory access scope used;
- private records skipped;
- external-provider filter if target is ChatGPT or cloud model.

### Sensitive Memory Handling

Sensitive labels:

- secret;
- credential;
- private personal;
- private project;
- proprietary;
- unsafe instruction;
- absolute local path;
- user-only;
- external-AI-blocked.

Sensitive memory behavior:

- excluded from external packets by default;
- warning if user tries to include;
- redacted preview if needed;
- proof shows exclusion without revealing content where appropriate.

## Agent Tooling

Chat agent should expose tools through explicit modes:

Read tools:

- search memories;
- list memories;
- open memory;
- get proof;
- graph query;
- read source summary;
- read run transcript;
- read packet history.

Write tools:

- create draft memory;
- update tags;
- assign workspace;
- create packet;
- save feedback;
- create insight;
- create run plan.

Dangerous tools:

- forget memory;
- launch harness run;
- grant access;
- change source import rules;
- execute remote action.

Dangerous tools require:

- visible plan;
- explicit click approval;
- audit record;
- undo or recovery path where possible.

## Visualizations

Alexandria needs visualization, but only where it clarifies work.

### Graph View

Graph nodes:

- memories;
- sources;
- packets;
- runs;
- workspaces;
- insights;
- people/agents if useful.

Edges:

- derived from;
- supports;
- contradicts;
- used in packet;
- created by run;
- belongs to workspace;
- supersedes;
- blocks;
- related.

Graph controls:

- zoom;
- pan;
- fit to selection;
- filter by workspace/state/access/kind;
- expand neighbors;
- collapse cluster;
- open node inspector;
- create relationship;
- hide low-authority nodes.

### Timeline View

Timeline lanes:

- chat;
- memories created;
- packets compiled;
- agent runs;
- source imports;
- approvals;
- forget operations;
- insights.

Useful for reconstructing:

- "what happened during this PR review";
- "why did this memory exist";
- "which packet caused this agent behavior";
- "when did this stale assumption enter the system".

### Packet Diff View

Compare two packets:

- added memories;
- removed memories;
- changed ordering;
- changed policy;
- changed target adapter;
- warnings added/removed;
- output quality feedback.

### Workspace Health View

Show:

- memory count by state;
- draft backlog;
- stale memory count;
- private/agent-readable split;
- source indexing health;
- packet quality feedback;
- common search misses;
- unproven insights.

This is not a gamified dashboard. It is maintenance instrumentation.

## Notifications

Notification channels:

- in-app;
- desktop;
- phone Signal bridge if configured;
- email only if configured later.

Notify on:

- blocked approval;
- agent run complete;
- run failed;
- high-risk action requested;
- release artifact ready;
- harness offline;
- source indexing failed;
- memory forget completed;
- external handoff ready.

Notification must include:

- workspace;
- run/packet id;
- short summary;
- required action;
- open link.

Avoid notifications for:

- generic recommendations;
- decorative "you might like" suggestions;
- low-signal insight spam.

## Settings

Required settings groups:

- Local Alexandria service;
- Storage locations;
- Memory defaults;
- Packet defaults;
- Harnesses;
- Models and providers;
- ChatGPT handoff;
- Browser automation;
- Notifications;
- Privacy and access;
- Import/export;
- Backups;
- Developer/debug.

Important toggles:

- require approval before durable memory writes;
- new memories default private;
- allow external AI packets;
- redact absolute local paths;
- keep packet history;
- keep chat history;
- keep route proofs;
- create forget tombstones;
- enable helper librarian;
- enable background insights;
- enable remote harness launches.

Developer/debug:

- show raw packet JSON;
- show route proof JSON;
- show service health;
- show MCP hook list;
- export diagnostics;
- run self-test.

## Error, Empty, And Edge States

The prototype must include these states:

- Alexandria service offline;
- memory search returns zero results;
- packet compiler abstains;
- target harness offline;
- ChatGPT handoff cannot inject into browser;
- source indexing failed;
- memory forget failed;
- permission denied;
- packet too large;
- selected memories conflict;
- selected memory stale;
- external target blocked by sensitive memory policy;
- agent run exceeded loop cap;
- agent asks for forbidden action;
- source file moved or deleted;
- proof unavailable;
- duplicate memory detected;
- no workspaces exist;
- no harnesses exist.

Each state needs:

- human-readable cause;
- technical detail drawer;
- next action;
- retry if safe;
- audit record if state affects data.

## Interaction Inventory

This section is deliberately detailed. A prototype is not usable until these basic clicks exist.

### Global

- click sidebar item to navigate;
- click workspace selector to switch scope;
- click global search to search across memories/chats/packets/runs;
- press Ctrl+K to open command palette;
- click service status to open diagnostics;
- click notification bell to open notification center;
- click account/settings to open settings;
- click back/forward browser buttons without losing state;
- refresh page without losing current route.

### Chat

- type message;
- send message;
- cancel streaming response;
- retry response;
- edit and resend user message;
- copy answer;
- open context used;
- open packet proof;
- attach file/source;
- choose workspace;
- choose packet policy;
- choose target action;
- prepare ChatGPT draft;
- launch planned run;
- save memory draft from message;
- search current chat;
- rename chat;
- pin chat;
- archive chat.

### Library

- search memories;
- clear search;
- change search mode;
- sort results;
- filter by workspace;
- filter by state;
- filter by access;
- filter by source;
- select one memory;
- select multiple memories;
- open memory detail;
- edit memory;
- approve draft;
- reject draft;
- mark private;
- make agent-readable;
- archive;
- forget;
- show proof;
- open source;
- add relationship;
- switch table/card/graph/timeline view.

### Workspaces

- create workspace;
- open workspace;
- rename workspace;
- archive workspace;
- connect source;
- assign memory;
- edit default access;
- edit default packet policy;
- connect harness;
- compile workspace packet;
- view workspace audit;
- view workspace health.

### Packets

- create packet;
- edit packet query;
- choose target;
- preview packet;
- inspect selected evidence;
- inspect rejected evidence;
- inspect proof;
- remove evidence;
- recompile;
- export markdown;
- export JSON;
- send to chat;
- send to harness;
- prepare ChatGPT;
- compare packets;
- rate packet quality.

### Harnesses

- add harness;
- pair harness;
- run capability check;
- assign workspace;
- launch run;
- approve run plan;
- pause run;
- stop run;
- send message to run;
- attach context to run;
- open transcript;
- open artifacts;
- view logs;
- collect diagnostics;
- disable harness.

### Insights

- open insight;
- show evidence;
- save;
- dismiss;
- mark wrong;
- convert to memory;
- convert to rule;
- hide source of noisy insights;
- filter by workspace/state.

### Sources

- add source;
- scan source;
- pause source;
- rescan source;
- view extracted memories;
- view rejected memories;
- set import rule;
- remove source;
- clear indexed data.

## Prototype Scope

The first usable prototype should be narrower than the full product but complete inside that slice.

### Must Have

- live service health display;
- Chat screen with real search/packet calls;
- Library list over real memories;
- Memory detail inspector;
- Workspaces CRUD, even if simple;
- memory access state controls;
- Packet builder and proof inspector;
- Packet history;
- ChatGPT handoff draft, with fallback copy mode;
- Harness registry UI, even if first harness is local/manual;
- Run plan card and run history;
- Insights list with proof and dismiss/save;
- Audit timeline;
- Settings for defaults and service path;
- brutal self-test checklist built into docs or debug panel.

### Should Have

- graph view;
- timeline view;
- packet diff;
- draft memory review;
- source import rules;
- notification center;
- command palette;
- keyboard shortcuts;
- mobile approval sheets.

### Later

- fully autonomous remote harness installation;
- multi-user auth;
- cloud sync;
- collaborative workspaces;
- paid model/provider billing;
- learned ranking;
- rich visual board editor.

## Existing Mock Frontend Honest Assessment

The existing mock frontend is useful as a visual direction, but it is not yet a usable Alexandria prototype.

Present:

- sidebar navigation;
- Chat, Insights, Learn, Workspaces surfaces;
- mock context drawer;
- mock orchestration card;
- mock memory actions;
- local visual identity assets;
- responsive screenshots.

Missing for real usability:

- real service health integration;
- real memory list/search;
- real packet compile call;
- route proof inspector;
- access governance;
- memory state transitions;
- workspace creation persistence;
- source management;
- harness registry;
- run lifecycle controls;
- ChatGPT handoff;
- audit log;
- chat history;
- packet history;
- error/empty states;
- sensitive memory handling;
- actual forms and confirmations;
- keyboard accessibility beyond basic buttons;
- proof that every button works.

Verdict:

- keep the quiet, library-like tone;
- discard decorative idle elements if they displace utility;
- promote Library and Packets to first-class nav;
- replace toast-only actions with real state changes or disabled "not implemented" affordances;
- make proof, access, and source visibility central.

## Brutal Prototype Test Plan

The prototype passes only if a user can complete these end-to-end tasks without developer intervention.

### Test 1: Service Health

Task: open Alexandria.

Pass:

- app shows service online/offline;
- memory count appears;
- hook availability appears in diagnostics;
- offline state gives restart instructions.

Fail:

- app looks normal while backend is unreachable.

### Test 2: Search Memory

Task: search for a known memory.

Pass:

- results appear;
- user can open result;
- source/provenance visible;
- access state visible;
- search can be cleared.

Fail:

- result is just a mock card;
- source is hidden;
- no zero-result state.

### Test 3: Compile Packet

Task: compile a packet for a workspace question.

Pass:

- packet preview appears;
- selected/rejected evidence visible;
- exact model-visible text visible;
- proof visible;
- packet saved to history.

Fail:

- answer appears without packet inspectability.

### Test 4: Hide Memory From Agents

Task: mark a memory as stored private, then compile a packet.

Pass:

- memory remains searchable in Library if visible;
- packet excludes it;
- proof says private memory was excluded without leaking content unnecessarily.

Fail:

- memory still enters packet;
- private means deleted;
- UI does not show access state.

### Test 5: Forget Memory

Task: forget a memory.

Pass:

- confirmation explains consequences;
- memory text disappears from search and packets;
- index/vector data removed;
- tombstone/audit record exists if enabled.

Fail:

- forget is only a tag change.

### Test 6: Create Workspace

Task: create a workspace and assign memories.

Pass:

- workspace persists after refresh;
- assigned memories appear under workspace;
- workspace default access applies to new imports;
- workspace can compile scoped packet.

Fail:

- workspace is only a visual label.

### Test 7: ChatGPT Handoff

Task: prepare ChatGPT conversation with relevant context.

Pass:

- Alexandria previews prompt and packet;
- opens ChatGPT draft or provides copy fallback;
- does not auto-send;
- handoff saved in packet history.

Fail:

- context is sent invisibly;
- hidden memories leak to external target.

### Test 8: Harness Run Plan

Task: ask for Qwen/OpenCode PR SWOT on machine A.

Pass:

- app creates a planned run;
- user can edit target, context, permissions;
- launch requires approval;
- final result links packet, proof, transcript, and artifact.

Fail:

- run starts before the user sees permissions.

### Test 9: Parallel Agent Loop

Task: launch bounded P0/P1 security loop with helper.

Pass:

- loop cap visible;
- write permission visible;
- helper role visible;
- tests/artifacts visible;
- stop button works;
- release/push requires approval.

Fail:

- infinite loop, hidden helper, or unsupervised release.

### Test 10: Insight Review

Task: review an insight Alexandria noticed.

Pass:

- evidence visible;
- user can save, dismiss, mark wrong, convert to memory/rule;
- action changes insight state.

Fail:

- insight is a static suggestion with no proof.

### Test 11: Chat History

Task: find an old chat and see which packet it used.

Pass:

- chat search works;
- packet linkage visible;
- memories created from chat visible;
- archived chats can be found.

Fail:

- chats disappear after refresh.

### Test 12: Accessibility And Keyboard

Task: perform search, open memory, inspect proof, and close inspector using keyboard.

Pass:

- focus states visible;
- tab order logical;
- modals trap focus;
- Escape closes overlays;
- screen reader labels meaningful.

Fail:

- icon-only buttons lack labels;
- focus disappears.

## Success Metrics

Functional:

- 100 percent of visible primary buttons perform real actions, open a real dialog, or are explicitly disabled with a reason.
- Every packet has proof.
- Every memory has source or is marked source-missing.
- Every agent run has a visible permission grant.
- Every external handoff has a preview.

Quality:

- user can find a memory in under 10 seconds if they know a keyword;
- user can determine why a memory entered a packet in under 20 seconds;
- user can hide a memory from agents in under 3 clicks from memory detail;
- user can stop a running harness job in one click plus confirmation if needed;
- user can recover from backend offline state without reading source code.

Trust:

- no silent durable memory writes by default;
- no silent external AI sends;
- no hidden remote execution;
- no ambiguous delete/forget behavior;
- no source-free claims presented as fact.

## Recommended Build Order

1. Service shell:
   - app layout;
   - health diagnostics;
   - persisted routing;
   - settings basics.

2. Library:
   - list/search real memories;
   - memory inspector;
   - state/access controls;
   - forget flow.

3. Packets:
   - packet compile;
   - proof inspector;
   - packet history;
   - feedback.

4. Chat:
   - chat turns;
   - context-used cards;
   - chat history;
   - memory draft proposals.

5. Workspaces:
   - CRUD;
   - memory assignment;
   - workspace packet scope;
   - workspace defaults.

6. Sources:
   - manual imports;
   - source list;
   - extracted/rejected memory review.

7. Harnesses:
   - local harness registry;
   - planned run card;
   - run history;
   - transcript/artifact links.

8. Handoffs:
   - ChatGPT draft/copy workflow;
   - Codex/OpenCode/Qwen packet adapters.

9. Insights:
   - insight list;
   - evidence;
   - save/dismiss/convert.

10. Visualizations:
    - graph;
    - timeline;
    - packet diff;
    - workspace health.

## Non-Negotiables

- Do not ship mock-only buttons.
- Do not use memory in model context without an access policy.
- Do not treat hidden as forgotten.
- Do not treat inferred insight as durable truth.
- Do not launch a high-authority agent without a visible plan.
- Do not send to ChatGPT automatically.
- Do not hide route proof from advanced users.
- Do not make the homepage a marketing page.
- Do not make the UI cute at the expense of density and auditability.
- Do not let personalization override library rules.

## One-Sentence Product Definition

Alexandria is a local context library where a user can search, govern, inspect, package, and route their memories into AI agents and harnesses without losing provenance, access control, or supervisory authority.
