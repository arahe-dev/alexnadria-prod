# Alexandria Interaction Map

Date: 2026-05-19

Companion document: `docs/ALEXANDRIA_USABLE_PROTOTYPE_SPEC_2026-05-19.md`

Status: implementation contract for the first usable Alexandria prototype.

## Purpose

This document maps every visible control required for the Alexandria v0 prototype.

Rule: if a button, icon, menu item, row action, card action, keyboard shortcut, destructive confirmation, or mobile sheet action is not listed here, it should not ship in the prototype.

This is not proof that the design is perfect. It is the minimum control contract needed before building a prototype that can be tested honestly.

## Coverage Boundary

Mapped surfaces:

- global shell;
- command palette;
- global search;
- notification center;
- diagnostics;
- Chat;
- chat history;
- Library;
- memory inspector;
- memory access control;
- memory forget flow;
- draft memory review;
- Workspaces;
- Packets;
- proof inspector;
- packet history;
- ChatGPT handoff;
- Harnesses;
- harness setup;
- agent run plans;
- running run controls;
- visualizations and graph/data views;
- Sources;
- Insights;
- Audit;
- Settings;
- mobile sheets;
- error and empty states.

Not mapped as v0:

- collaborative multi-user permissions;
- cloud sync billing;
- plugin marketplace;
- learned ranking training UI;
- rich board editor drawing tools;
- automatic ChatGPT send;
- unsupervised release publishing.

## Control ID Scheme

Use stable IDs in issue trackers, tests, and implementation.

| Prefix | Surface |
|---|---|
| `GLOB` | Global shell and layout |
| `NAV` | Primary navigation |
| `CMD` | Command palette |
| `GSRCH` | Global search |
| `NTF` | Notifications |
| `DIAG` | Diagnostics |
| `CHAT` | Chat surface |
| `CHIST` | Chat history |
| `MSG` | Chat message actions |
| `LIB` | Library list/search |
| `MEM` | Memory inspector |
| `MEDIT` | Memory edit forms |
| `MACL` | Memory access control |
| `FORG` | Forget flow |
| `DRAFT` | Draft memory review |
| `WS` | Workspaces |
| `PKT` | Packets |
| `PROOF` | Proof inspector |
| `HDOFF` | External handoffs |
| `HAR` | Harnesses |
| `RUN` | Agent runs |
| `VIS` | Visualizations, graph, timeline, data views |
| `SRC` | Sources |
| `INS` | Insights |
| `AUD` | Audit |
| `SET` | Settings |
| `MOB` | Mobile-only controls |
| `ERR` | Error/empty state actions |

## Shared Behavior Profiles

Every row below references these profiles unless it explicitly overrides them.

| Profile | Behavior |
|---|---|
| `NAVIGATE` | Change route, preserve current workspace and filters, update browser history. |
| `OPEN_DRAWER` | Open right inspector on desktop; open full-height sheet on mobile. |
| `OPEN_MODAL` | Open centered modal on desktop; bottom sheet on mobile. Trap focus. Escape closes if no destructive operation is pending. |
| `SUBMIT_FORM` | Validate, show inline field errors, send request, show loading state, persist result, write audit event if data changed. |
| `DESTRUCTIVE` | Require confirmation, show exact target count/name, require typed confirmation for bulk or irreversible actions, write audit event. |
| `ASYNC_JOB` | Start job, show queued/running/done/failed state, expose logs/artifacts where relevant. |
| `COPY` | Copy to clipboard, show success/failure toast, no audit unless sensitive data was copied and setting requires it. |
| `EXPORT` | Generate file or text artifact, show output location, write audit event if packet/memory data leaves app. |
| `RETRY` | Retry the failed operation with same inputs; preserve error details in diagnostics. |
| `DISMISS` | Hide local UI item; if persisted, write state change and audit event. |
| `TOGGLE` | Immediate local state update, persist to backend, rollback on failure. |
| `SELECT_ROW` | Single click selects row and opens summary in inspector if inspector is pinned; double click opens full detail. |
| `BULK` | Enabled only when one or more rows are selected. |

## Universal State Rules

All interactive controls must define:

- default state;
- hover state;
- focus state;
- disabled state with reason;
- loading state if async;
- success result;
- error result;
- keyboard behavior;
- mobile behavior;
- accessibility label.

Universal disabled reasons:

- service offline;
- workspace not selected;
- permission missing;
- no selection;
- target unavailable;
- packet too large;
- source indexing;
- operation already running;
- external provider blocked by access policy.

Universal audit rule:

- read-only navigation is not audited;
- memory writes are audited;
- packet compiles are audited;
- packet exports and external handoffs are audited;
- harness launches and run controls are audited;
- access changes are audited;
- forget operations are audited;
- settings changes are audited.

## Backend Route Legend

Current known Alexandria hooks:

| Hook | Use |
|---|---|
| `GET /health` | service status |
| `GET /hooks` | capabilities |
| `GET /memories?limit=&offset=` | list memories |
| `GET /search?q=&limit=&include_text=` | search memories |
| `GET /proof/{route_id}` | route proof |
| `GET /graph?project=` | graph data |
| `POST /ingest` | ingest memory items |
| `POST /packet` | compile packet |
| `POST /feedback` | feedback on packet/route |
| `POST /graph/update` | graph update |
| `POST /forget` | forget memories |

Prototype backend routes may wrap these hooks:

| Prototype route | Purpose |
|---|---|
| `GET /api/app/bootstrap` | initial app state |
| `GET /api/workspaces` | workspace list |
| `POST /api/workspaces` | create workspace |
| `PATCH /api/workspaces/{id}` | update workspace |
| `GET /api/chats` | chat list |
| `POST /api/chats` | create chat |
| `POST /api/chats/{id}/messages` | create chat turn |
| `GET /api/packets` | packet history |
| `GET /api/packets/{id}` | packet detail |
| `POST /api/packets/{id}/feedback` | packet feedback wrapper |
| `GET /api/harnesses` | harness list |
| `POST /api/harnesses` | add harness |
| `POST /api/runs` | launch planned run |
| `PATCH /api/runs/{id}` | pause/resume/stop/update run |
| `GET /api/sources` | source list |
| `POST /api/sources` | add source |
| `POST /api/audit` | append audit event |

If a prototype route does not exist yet, implementation must either create it or disable the mapped control with "Not wired yet".

## Global Shell

| ID | Control | Location | Action | Backend | Profile | Audit | Keyboard | Mobile | Test |
|---|---|---|---|---|---|---|---|---|---|
| `GLOB-001` | App logo | Sidebar top | Navigate to Chat home for current workspace. | none | `NAVIGATE` | none | Alt+H | Top app bar logo | Click returns to Chat. |
| `GLOB-002` | Active workspace selector | Sidebar bottom/top | Open workspace switcher. | `GET /api/workspaces` | `OPEN_MODAL` | none | Ctrl+Shift+W | Full-screen sheet | Can switch workspace without losing current page. |
| `GLOB-003` | Service status pill | Status bar | Open diagnostics drawer. | `GET /health`, `GET /hooks` | `OPEN_DRAWER` | none | Ctrl+Shift+D | Sheet | Offline state is visible. |
| `GLOB-004` | Packet policy selector | Status bar | Open policy menu. | `GET /api/app/bootstrap` | `OPEN_MODAL` | on change `settings.packet_policy_changed` | none | Sheet | Changed policy affects next packet. |
| `GLOB-005` | Target harness selector | Status bar | Open harness selector. | `GET /api/harnesses` | `OPEN_MODAL` | none | none | Sheet | Offline harnesses disabled with reason. |
| `GLOB-006` | Notification bell | Top right | Open notification center. | `GET /api/notifications` | `OPEN_DRAWER` | none | Ctrl+Shift+N | Sheet | Shows pending approvals first. |
| `GLOB-007` | Settings icon | Top right | Navigate to Settings. | none | `NAVIGATE` | none | Ctrl+, | More menu item | Settings page opens. |
| `GLOB-008` | Help icon | Top right or menu | Open help/reference drawer. | local docs | `OPEN_DRAWER` | none | F1 | Sheet | Shows keyboard shortcuts and concepts. |
| `GLOB-009` | Right drawer close | Inspector header | Close inspector. | none | `DISMISS` | none | Escape | Sheet close | Focus returns to invoking control. |
| `GLOB-010` | Drawer pin toggle | Inspector header | Keep inspector open while changing selection. | local pref | `TOGGLE` | none | none | Sheet has no pin | Selection changes update pinned inspector. |
| `GLOB-011` | Browser back | Browser chrome | Return to previous app route/state. | none | browser | none | Alt+Left | OS back gesture | Filters restored. |
| `GLOB-012` | Browser refresh | Browser chrome | Reload app and restore last route. | `GET /api/app/bootstrap` | reload | none | F5 | Pull refresh if app shell supports | No data loss for saved state. |

## Primary Navigation

| ID | Control | Action | Backend | Profile | Test |
|---|---|---|---|---|---|
| `NAV-001` | Chat | Open Chat. | `GET /api/chats`, optional current chat | `NAVIGATE` | Chat opens with current workspace. |
| `NAV-002` | Library | Open Library. | `GET /memories`, optional filters | `NAVIGATE` | Memory list loads real data. |
| `NAV-003` | Workspaces | Open Workspaces. | `GET /api/workspaces` | `NAVIGATE` | Workspace list loads. |
| `NAV-004` | Packets | Open Packets. | `GET /api/packets` | `NAVIGATE` | Packet history loads. |
| `NAV-005` | Harnesses | Open Harnesses. | `GET /api/harnesses` | `NAVIGATE` | Harness status visible. |
| `NAV-006` | Insights | Open Insights. | `GET /api/insights` | `NAVIGATE` | Insight list loads or empty state. |
| `NAV-007` | Sources | Open Sources. | `GET /api/sources` | `NAVIGATE` | Sources visible. |
| `NAV-008` | Audit | Open Audit. | `GET /api/audit` | `NAVIGATE` | Timeline visible. |
| `NAV-009` | Settings | Open Settings. | `GET /api/settings` | `NAVIGATE` | Settings visible. |

## Command Palette

| ID | Control | Location | Action | Backend | Profile | Audit | Test |
|---|---|---|---|---|---|---|---|
| `CMD-001` | Open command palette | Global Ctrl+K or search icon | Open command palette. | local index + recent entities | `OPEN_MODAL` | none | Ctrl+K opens. |
| `CMD-002` | Command search input | Palette | Filter commands, memories, packets, workspaces, runs. | optional `GET /search` after debounce | read | none | Search updates results. |
| `CMD-003` | Result row | Palette | Execute selected command or open entity. | route-specific | `NAVIGATE` or `OPEN_DRAWER` | command-specific | Enter executes highlighted row. |
| `CMD-004` | Scope selector | Palette | Change scope: current workspace, all workspaces, current page. | none | `TOGGLE` | none | Results change by scope. |
| `CMD-005` | Close | Palette | Close without action. | none | `DISMISS` | none | Escape closes. |
| `CMD-006` | Recent commands list | Palette | Run previous command. | local history | command-specific | command-specific | Recent item runs. |

Command palette must include at minimum:

- new chat;
- search memories;
- compile packet;
- summarize selected memories;
- visualize workspace graph;
- create workspace;
- add source;
- add harness;
- prepare ChatGPT handoff;
- open packet history;
- open audit;
- open diagnostics;
- stop active run;
- review draft memories.

## Global Search

| ID | Control | Location | Action | Backend | Profile | Audit | Test |
|---|---|---|---|---|---|---|---|
| `GSRCH-001` | Open global search | Sidebar/topbar | Open global search modal. | none | `OPEN_MODAL` | none | Modal opens. |
| `GSRCH-002` | Search query input | Modal | Search memories, chats, packets, runs, sources. | `GET /search`, `GET /api/chats`, `GET /api/packets`, `GET /api/runs` | read | none | Debounced search returns grouped results. |
| `GSRCH-003` | Search mode segmented control | Modal | Switch keyword, semantic, hybrid, exact. | search param | `TOGGLE` | none | Mode changes query result. |
| `GSRCH-004` | Workspace filter | Modal | Limit search scope. | search param | `TOGGLE` | none | Scope chip updates. |
| `GSRCH-005` | Result row | Modal | Open entity in inspector or route. | entity-specific | `OPEN_DRAWER` or `NAVIGATE` | none | Correct entity opens. |
| `GSRCH-006` | Open in Library | Modal footer | Open Library with current query/filter. | none | `NAVIGATE` | none | Library preserves query. |
| `GSRCH-007` | Clear query | Input trailing icon | Clear text and results. | none | local | none | Input clears. |
| `GSRCH-008` | Close | Modal | Close search. | none | `DISMISS` | none | Escape closes. |

## Notification Center

| ID | Control | Action | Backend | Profile | Audit | Test |
|---|---|---|---|---|---|---|
| `NTF-001` | Notification row | Open related run, packet, memory, or approval. | entity-specific | `OPEN_DRAWER` | none | Row opens correct target. |
| `NTF-002` | Mark read | Mark notification read. | `PATCH /api/notifications/{id}` | `TOGGLE` | none | Count decreases. |
| `NTF-003` | Mark all read | Mark all visible notifications read. | `PATCH /api/notifications` | `SUBMIT_FORM` | `notifications.mark_all_read` | All read. |
| `NTF-004` | Approval approve | Approve blocked action. | `POST /api/approvals/{id}/decision` | `SUBMIT_FORM` | `approval.approved` | Run resumes. |
| `NTF-005` | Approval deny | Deny blocked action. | `POST /api/approvals/{id}/decision` | `SUBMIT_FORM` | `approval.denied` | Run receives denial. |
| `NTF-006` | Notification settings | Open notification settings. | none | `NAVIGATE` | none | Settings opens. |
| `NTF-007` | Close center | Close drawer. | none | `DISMISS` | none | Drawer closes. |

## Diagnostics

| ID | Control | Action | Backend | Profile | Audit | Test |
|---|---|---|---|---|---|---|
| `DIAG-001` | Refresh status | Recheck service. | `GET /health`, `GET /hooks` | `RETRY` | none | Updates health. |
| `DIAG-002` | Copy diagnostics | Copy service status JSON summary. | local | `COPY` | optional `diagnostics.copied` | Clipboard contains redacted diagnostics. |
| `DIAG-003` | Open memory root | Open local folder if supported. | OS shell or file link | external | `diagnostics.open_root` | Opens root or shows path. |
| `DIAG-004` | Run self-test | Execute read-only app self-test. | `GET /health`, `GET /memories`, `POST /packet` with safe query | `ASYNC_JOB` | `diagnostics.self_test_run` | Test report appears. |
| `DIAG-005` | Export diagnostics | Save redacted diagnostics bundle. | `GET /api/diagnostics/export` | `EXPORT` | `diagnostics.exported` | File path shown. |
| `DIAG-006` | Close | Close diagnostics. | none | `DISMISS` | none | Drawer closes. |

## Chat Screen

### Chat Layout Controls

| ID | Control | Location | Action | Backend | Profile | Audit | Keyboard | Mobile | Test |
|---|---|---|---|---|---|---|---|---|---|
| `CHAT-001` | New chat | Chat header/sidebar | Create new conversation in current workspace. | `POST /api/chats` | `SUBMIT_FORM` | `chat.created` | Ctrl+N in Chat | FAB or header button | New empty chat opens. |
| `CHAT-002` | Conversation selector | Chat sidebar/header | Open chat history panel. | `GET /api/chats` | `OPEN_DRAWER` | none | Ctrl+Shift+H | Full-screen sheet | Existing chats listed. |
| `CHAT-003` | Chat title | Header | Rename current chat on click or menu action. | `PATCH /api/chats/{id}` | `SUBMIT_FORM` | `chat.renamed` | none | Edit in overflow menu | Title persists. |
| `CHAT-004` | Workspace chip | Header | Change workspace for chat or filter attached context. | `GET /api/workspaces`, `PATCH /api/chats/{id}` | `OPEN_MODAL` | `chat.workspace_changed` | none | Sheet | Chat scope changes after confirmation. |
| `CHAT-005` | Packet policy chip | Header | Select default policy for next message. | local/settings | `OPEN_MODAL` | `chat.policy_changed` | none | Sheet | Next packet uses policy. |
| `CHAT-006` | Context drawer button | Header | Show currently attached context and accessible memories. | `GET /api/chats/{id}/context` | `OPEN_DRAWER` | none | Ctrl+I | Sheet | Drawer lists context. |
| `CHAT-007` | Stop generating | Response toolbar | Cancel active model/tool response. | `PATCH /api/chats/{id}/turns/{turn_id}` | async cancel | `chat.turn_cancelled` | Escape when streaming | Header action | Streaming stops. |
| `CHAT-008` | Retry last response | Response toolbar | Retry last failed or completed assistant turn. | `POST /api/chats/{id}/turns/{turn_id}/retry` | `SUBMIT_FORM` | `chat.turn_retried` | none | Overflow action | New attempt appears linked. |
| `CHAT-009` | Clear chat view filter | Header/filter bar | Remove current search/filter inside chat. | none | local | none | none | Same | All messages visible. |

### Chat Composer

| ID | Control | Action | Backend | Profile | Audit | Keyboard | Mobile | Test |
|---|---|---|---|---|---|---|---|---|
| `CHAT-020` | Composer text area | Enter or edit user command. | local draft storage | edit | none | Ctrl+Enter sends; Enter newline by default setting | Expands up to max height | Draft persists on refresh. |
| `CHAT-021` | Send | Submit chat turn. | `POST /api/chats/{id}/messages` | `SUBMIT_FORM` | `chat.message_sent` | Ctrl+Enter | Send icon | Message appears and tool plan starts. |
| `CHAT-022` | Attach | Open attachment menu. | none | `OPEN_MODAL` | none | Ctrl+U | Bottom sheet | Menu opens. |
| `CHAT-023` | Attach file | Attachment menu | Add local file as source or one-off context. | `POST /api/attachments` or browser file API | `SUBMIT_FORM` | `chat.attachment_added` | none | File picker | Attachment chip appears. |
| `CHAT-024` | Attach source | Attachment menu | Select existing source. | `GET /api/sources` | `OPEN_MODAL` | `chat.source_attached` | none | Sheet | Source chip appears. |
| `CHAT-025` | Attach memory | Attachment menu | Search and attach explicit memories. | `GET /search` | `OPEN_MODAL` | `chat.memory_attached` | none | Sheet | Memory chip appears. |
| `CHAT-026` | Attach packet | Attachment menu | Attach prior packet. | `GET /api/packets` | `OPEN_MODAL` | `chat.packet_attached` | none | Sheet | Packet chip appears. |
| `CHAT-027` | Attach PR/branch | Attachment menu | Add PR URL/branch refs for harness task. | repo adapter | `SUBMIT_FORM` | `chat.code_ref_attached` | none | Sheet form | PR chip appears or validation error. |
| `CHAT-028` | Target selector | Composer toolbar | Choose Answer, Compile Packet, Launch Harness, ChatGPT Draft, Create Memory Draft. | local + target adapters | `OPEN_MODAL` | none | Ctrl+Shift+T | Sheet | Target chip changes. |
| `CHAT-029` | Tools menu | Composer toolbar | Open allowed tool categories. | `GET /api/tools` | `OPEN_MODAL` | none | none | Sheet | Tools grouped by read/write/dangerous. |
| `CHAT-030` | Read tool toggle | Tools menu | Allow agent to search/list/read memories, packets, proofs, sources, runs. | local turn config | `TOGGLE` | `chat.tool_scope_changed` | none | Same | Tool permission shown in plan. |
| `CHAT-031` | Summarize tool toggle | Tools menu | Allow agent to summarize selected memories, chats, runs, packets, sources, or data tables. | local turn config | `TOGGLE` | `chat.tool_scope_changed` | none | Same | Summary tool appears in plan. |
| `CHAT-032` | Visualize tool toggle | Tools menu | Allow agent to create read-only graph, timeline, packet diff, or workspace health views from accessible data. | local turn config | `TOGGLE` | `chat.tool_scope_changed` | none | Same | Visualization tool appears in plan. |
| `CHAT-033` | Write tool toggle | Tools menu | Allow draft memory, tag update, packet create, insight create, run plan create. | local turn config | `TOGGLE` | `chat.tool_scope_changed` | none | Same | Dangerous tools still disabled. |
| `CHAT-034` | Dangerous tool request | Tools menu | Request permission for forget, launch, grant access, execute remote action. | local turn config | `OPEN_MODAL` | `chat.dangerous_tool_requested` | none | Confirmation sheet | Requires explicit approval before use. |
| `CHAT-035` | Clear attachments | Attachment chip row | Remove all pending attachments. | local | `DISMISS` | none | none | Same | Chips removed. |
| `CHAT-036` | Remove attachment chip | Chip close | Remove one attachment. | local | `DISMISS` | none | Delete focused chip | Same | Chip removed. |
| `CHAT-037` | Expand composer | Composer corner | Expand to large drafting modal. | local | `OPEN_MODAL` | none | Ctrl+Shift+E | Full-screen editor | Text preserved. |
| `CHAT-038` | Command history | Composer toolbar | Open previous sent prompts. | `GET /api/chats/{id}/messages` | `OPEN_MODAL` | none | Up on empty input | Sheet | Selecting prompt inserts draft. |
| `CHAT-039` | Token estimate | Composer toolbar | Open estimate details for attached context. | local estimate + packet preview | `OPEN_DRAWER` | none | none | Sheet | Shows estimate or unknown. |

### Chat Message Actions

| ID | Control | Applies To | Action | Backend | Profile | Audit | Test |
|---|---|---|---|---|---|---|---|
| `MSG-001` | Copy | Any message | Copy message text. | local | `COPY` | optional | Clipboard contains message. |
| `MSG-002` | Edit and resend | User message | Copy text into composer and link as retry. | local | edit | none | Composer populated. |
| `MSG-003` | Branch from here | Any message | Create new chat from selected message context. | `POST /api/chats` | `SUBMIT_FORM` | `chat.branch_created` | New chat opens. |
| `MSG-004` | Save as draft memory | Any message | Create draft memory proposal. | `POST /api/memory/drafts` or `POST /ingest` with draft state | `SUBMIT_FORM` | `memory.draft_created` | Draft card appears. |
| `MSG-005` | Use as packet query | Any message | Open Packet Builder with text as query. | none | `NAVIGATE` | none | Builder opens. |
| `MSG-006` | Search related memories | Any message | Run search using message text. | `GET /search` | `OPEN_DRAWER` | none | Related results appear. |
| `MSG-007` | Rate useful | Assistant answer/packet | Send useful feedback. | `POST /feedback` | `SUBMIT_FORM` | `feedback.useful` | Feedback state saved. |
| `MSG-008` | Rate partial | Assistant answer/packet | Send partial feedback. | `POST /feedback` | `SUBMIT_FORM` | `feedback.partial` | Feedback state saved. |
| `MSG-009` | Rate wrong | Assistant answer/packet | Send wrong feedback and optional note. | `POST /feedback` | `OPEN_MODAL` | `feedback.wrong` | Note saved. |
| `MSG-010` | Rate stale | Assistant answer/packet | Mark answer/packet stale. | `POST /feedback` | `OPEN_MODAL` | `feedback.stale` | Stale feedback saved. |
| `MSG-011` | Rate unsafe | Assistant answer/packet | Mark unsafe, open safety note field. | `POST /feedback` | `OPEN_MODAL` | `feedback.unsafe` | Unsafe label visible. |
| `MSG-012` | Open raw event | Developer mode | Show raw JSON for message/turn. | `GET /api/chats/{id}/turns/{id}` | `OPEN_DRAWER` | none | Raw JSON visible. |

### Chat Cards

| ID | Card Control | Action | Backend | Profile | Audit | Test |
|---|---|---|---|---|---|---|
| `CHAT-050` | Context used card | Open packet/proof used by answer. | `GET /api/packets/{id}`, `GET /proof/{route_id}` | `OPEN_DRAWER` | none | Shows selected/rejected evidence. |
| `CHAT-051` | Preview packet | Context card | Open packet preview. | `GET /api/packets/{id}` | `OPEN_DRAWER` | none | Exact model-visible text shown. |
| `CHAT-052` | Recompile packet | Context card | Recompile same query with current memory state. | `POST /packet` | `SUBMIT_FORM` | `packet.recompiled` | New packet version appears. |
| `CHAT-053` | Planned run approve | Planned run card | Launch run after showing permissions. | `POST /api/runs` | `SUBMIT_FORM` | `run.launched` | Run appears in Harnesses. |
| `CHAT-054` | Planned run edit | Planned run card | Open run plan editor. | none | `OPEN_MODAL` | none | Editable fields visible. |
| `CHAT-055` | Planned run cancel | Planned run card | Cancel draft plan. | `PATCH /api/run-plans/{id}` | `DISMISS` | `run_plan.cancelled` | Card marked cancelled. |
| `CHAT-056` | Running run open | Running run card | Open run detail. | `GET /api/runs/{id}` | `OPEN_DRAWER` | none | Transcript/status visible. |
| `CHAT-057` | Running run stop | Running run card | Stop run after confirm. | `PATCH /api/runs/{id}` | `DESTRUCTIVE` | `run.stop_requested` | Run stops or pending stop. |
| `CHAT-058` | Running run send context | Running run card | Attach extra packet/context to run. | `POST /api/runs/{id}/context` | `OPEN_MODAL` | `run.context_attached` | Context event appears. |
| `CHAT-059` | Approval approve | Approval card | Approve blocked action. | approval endpoint | `SUBMIT_FORM` | `approval.approved` | Run resumes. |
| `CHAT-060` | Approval deny | Approval card | Deny blocked action. | approval endpoint | `SUBMIT_FORM` | `approval.denied` | Run receives denial. |
| `CHAT-061` | Memory draft review | Draft card | Open draft memory review. | `GET /api/memory/drafts/{id}` | `OPEN_DRAWER` | none | Draft inspector opens. |
| `CHAT-062` | Memory draft approve | Draft card | Approve memory. | `POST /api/memory/drafts/{id}/approve` | `SUBMIT_FORM` | `memory.approved` | Memory becomes active/private as selected. |
| `CHAT-063` | Memory draft reject | Draft card | Reject draft. | `POST /api/memory/drafts/{id}/reject` | `SUBMIT_FORM` | `memory.draft_rejected` | Draft disappears or marked rejected. |
| `CHAT-064` | ChatGPT open draft | Handoff card | Open ChatGPT with prompt inserted if adapter available. | browser adapter | external | `handoff.opened` | Browser opens, message not sent. |
| `CHAT-065` | ChatGPT copy draft | Handoff card | Copy full prompt/context. | local | `COPY` | `handoff.copied` | Clipboard contains draft. |
| `CHAT-066` | ChatGPT inspect context | Handoff card | Show external packet filters. | `GET /api/packets/{id}` | `OPEN_DRAWER` | none | Private exclusions shown. |
| `CHAT-067` | Error retry | Error card | Retry failed operation. | operation-specific | `RETRY` | operation-specific | Retry preserves inputs. |
| `CHAT-068` | Error details | Error card | Open technical detail. | local error log | `OPEN_DRAWER` | none | Error JSON/log visible. |

## Chat History

| ID | Control | Action | Backend | Profile | Audit | Test |
|---|---|---|---|---|---|---|
| `CHIST-001` | History search input | Search chat titles/messages. | `GET /api/chats?q=` | read | none | Finds old chat. |
| `CHIST-002` | Search within current chat | Filter visible messages in current chat. | local or `GET /api/chats/{id}/messages?q=` | read | none | Highlights matches. |
| `CHIST-003` | Workspace filter | Filter chat list by workspace. | `GET /api/chats?workspace=` | `TOGGLE` | none | List filters. |
| `CHIST-004` | Target filter | Filter by ChatGPT/Codex/OpenCode/Qwen/harness. | `GET /api/chats?target=` | `TOGGLE` | none | List filters. |
| `CHIST-005` | Packet filter | Filter chats linked to packet id. | `GET /api/chats?packet_id=` | read | none | Linked chats shown. |
| `CHIST-006` | Date filter | Filter by date range. | `GET /api/chats?since=&until=` | `OPEN_MODAL` | none | List filters. |
| `CHIST-007` | Conversation row | Open chat. | `GET /api/chats/{id}` | `NAVIGATE` | none | Chat opens. |
| `CHIST-008` | Pin chat | Pin/unpin chat. | `PATCH /api/chats/{id}` | `TOGGLE` | `chat.pinned_changed` | Pinned section updates. |
| `CHIST-009` | Rename chat | Rename selected chat. | `PATCH /api/chats/{id}` | `SUBMIT_FORM` | `chat.renamed` | Name persists. |
| `CHIST-010` | Archive chat | Archive selected chat. | `PATCH /api/chats/{id}` | `OPEN_MODAL` | `chat.archived` | Chat hidden from default. |
| `CHIST-011` | Export chat | Export transcript and linked packet ids. | `GET /api/chats/{id}/export` | `EXPORT` | `chat.exported` | File or text output created. |
| `CHIST-012` | Show created memories | Open list of memories created from chat. | `GET /api/chats/{id}/memories` | `OPEN_DRAWER` | none | Memories listed. |
| `CHIST-013` | Show used packets | Open packet list used in chat. | `GET /api/chats/{id}/packets` | `OPEN_DRAWER` | none | Packets listed. |

## Library

### Library Toolbar

| ID | Control | Action | Backend | Profile | Audit | Keyboard | Mobile | Test |
|---|---|---|---|---|---|---|---|---|
| `LIB-001` | Search input | Search memories in current scope. | `GET /search` | read | none | Ctrl+F in Library | Top search | Results update. |
| `LIB-002` | Clear search | Clear query. | none | local | none | Escape in input | Same | All results return. |
| `LIB-003` | Search mode | Keyword/semantic/hybrid/exact. | `GET /search` params | `TOGGLE` | none | none | Segmented sheet | Result order changes. |
| `LIB-004` | Advanced filters | Open filter builder. | none | `OPEN_MODAL` | none | Ctrl+Shift+F | Sheet | Filters visible. |
| `LIB-005` | Workspace filter | Filter by workspace(s). | `GET /memories` or `GET /search` | `TOGGLE` | none | none | Sheet | Rows filter. |
| `LIB-006` | State filter | Active/draft/private/stale/archived/rejected. | query params | `TOGGLE` | none | none | Sheet | Rows filter. |
| `LIB-007` | Access filter | Agent-readable/private/external-blocked. | query params | `TOGGLE` | none | none | Sheet | Rows filter. |
| `LIB-008` | Source filter | Filter by source. | query params | `OPEN_MODAL` | none | none | Sheet | Rows filter. |
| `LIB-009` | Kind filter | fact/decision/runbook/task/artifact/etc. | query params | `TOGGLE` | none | none | Sheet | Rows filter. |
| `LIB-010` | Sort dropdown | Sort by relevance/date/authority/last used/source. | query params | `TOGGLE` | none | none | Sheet | Sort changes. |
| `LIB-011` | Group by dropdown | Group by workspace/source/kind/state/access. | local view | `TOGGLE` | none | none | Sheet | Group headers appear. |
| `LIB-012` | View toggle table | Show table view. | none | `TOGGLE` | none | none | Same | Table visible. |
| `LIB-013` | View toggle cards | Show card view. | none | `TOGGLE` | none | none | Same | Cards visible. |
| `LIB-014` | View toggle graph | Show graph view. | `GET /graph?project=` | `TOGGLE` | none | none | Same | Graph visible. |
| `LIB-015` | View toggle timeline | Show timeline view. | `GET /api/memories/timeline` | `TOGGLE` | none | none | Same | Timeline visible. |
| `LIB-016` | New memory | Open create memory form. | none | `OPEN_MODAL` | none | Ctrl+N in Library | FAB | Form opens. |
| `LIB-017` | Import memories | Open import/source flow. | none | `OPEN_MODAL` | none | none | Sheet | Import options visible. |
| `LIB-018` | Saved filters | Open saved filter menu. | `GET /api/saved-filters` | `OPEN_MODAL` | none | none | Sheet | Saved filters visible. |
| `LIB-019` | Save current filter | Save current query/filter. | `POST /api/saved-filters` | `SUBMIT_FORM` | `filter.saved` | none | Sheet | Filter appears. |

### Library Row And Bulk Actions

| ID | Control | Action | Backend | Profile | Audit | Test |
|---|---|---|---|---|---|---|
| `LIB-030` | Row checkbox | Select memory for bulk action. | none | local | none | Bulk bar appears. |
| `LIB-031` | Header checkbox | Select all visible rows. | none | local | none | All visible selected. |
| `LIB-032` | Memory row click | Select/open memory summary. | `GET /api/memories/{id}` or list item data | `SELECT_ROW` | none | Inspector opens if pinned. |
| `LIB-033` | Memory row double click | Open full memory detail. | `GET /api/memories/{id}` | `OPEN_DRAWER` | none | Detail opens. |
| `LIB-034` | Row source link | Open source inspector. | source endpoint | `OPEN_DRAWER` | none | Source opens. |
| `LIB-035` | Row workspace chip | Open workspace. | `GET /api/workspaces/{id}` | `NAVIGATE` | none | Workspace opens. |
| `LIB-036` | Row access badge | Open access editor for memory. | memory detail | `OPEN_DRAWER` | none | Access section focused. |
| `LIB-037` | Row state badge | Open state menu. | memory detail | `OPEN_MODAL` | none | State options visible. |
| `LIB-038` | Row overflow | Open row action menu. | none | `OPEN_MODAL` | none | Menu opens. |
| `LIB-039` | Row use in packet | Add memory to new packet builder. | none | `NAVIGATE` | none | Builder opens with memory pinned. |
| `LIB-040` | Row copy citation | Copy memory citation. | local | `COPY` | optional | Citation copied. |
| `LIB-041` | Row mark stale | Mark memory stale. | `PATCH /api/memories/{id}` | `SUBMIT_FORM` | `memory.marked_stale` | State changes. |
| `LIB-042` | Row archive | Archive memory. | `PATCH /api/memories/{id}` | `OPEN_MODAL` | `memory.archived` | Hidden from default. |
| `LIB-043` | Row forget | Start forget flow. | none until confirm | `DESTRUCTIVE` | final event in forget flow | Forget modal opens. |
| `LIB-044` | Bulk assign workspace | Assign selected memories. | `PATCH /api/memories/bulk` | `SUBMIT_FORM` | `memory.bulk_workspace_changed` | Workspace changed. |
| `LIB-045` | Bulk add tag | Add tag to selected. | `PATCH /api/memories/bulk` | `SUBMIT_FORM` | `memory.bulk_tag_added` | Tags visible. |
| `LIB-046` | Bulk set access | Change selected access. | `PATCH /api/memories/bulk/access` | `OPEN_MODAL` | `memory.bulk_access_changed` | Access changed. |
| `LIB-047` | Bulk mark stale | Mark selected stale. | `PATCH /api/memories/bulk` | `OPEN_MODAL` | `memory.bulk_marked_stale` | State changed. |
| `LIB-048` | Bulk archive | Archive selected. | `PATCH /api/memories/bulk` | `OPEN_MODAL` | `memory.bulk_archived` | Rows hidden. |
| `LIB-049` | Bulk export | Export selected memories. | `GET /api/memories/export?ids=` | `EXPORT` | `memory.bulk_exported` | Output created. |
| `LIB-050` | Bulk forget | Start bulk forget flow. | none until confirm | `DESTRUCTIVE` | final event in forget flow | Requires typed confirmation. |
| `LIB-051` | Clear selection | Deselect all rows. | none | local | none | Bulk bar disappears. |

## Memory Inspector

| ID | Control | Location | Action | Backend | Profile | Audit | Test |
|---|---|---|---|---|---|---|---|
| `MEM-001` | Edit | Inspector header | Switch to edit mode. | none | local | none | Fields editable. |
| `MEM-002` | Save edits | Edit mode | Save text/title/tags/kind. | `PATCH /api/memories/{id}` | `SUBMIT_FORM` | `memory.updated` | Changes persist. |
| `MEM-003` | Cancel edits | Edit mode | Discard unsaved changes. | none | `DISMISS` | none | Original values restored. |
| `MEM-004` | Open source | Provenance section | Open source inspector or local path. | source adapter | `OPEN_DRAWER` | none | Source visible or missing-source error. |
| `MEM-005` | Copy source path | Provenance section | Copy source URI/path. | local | `COPY` | optional | Path copied. |
| `MEM-006` | Show proof | Header/provenance | Show route/proof where memory was selected. | `GET /proof/{route_id}` or usage endpoint | `OPEN_DRAWER` | none | Proof opens. |
| `MEM-007` | Show packet usage | Usage section | List packets containing memory. | `GET /api/memories/{id}/packets` | `OPEN_DRAWER` | none | Packet list opens. |
| `MEM-008` | Show edit history | History section | Show memory revisions. | `GET /api/memories/{id}/history` | `OPEN_DRAWER` | none | Revision list visible. |
| `MEM-009` | Show feedback | Feedback section | Show feedback related to memory usage. | `GET /api/memories/{id}/feedback` | `OPEN_DRAWER` | none | Feedback visible. |
| `MEM-010` | Show raw JSON | Developer section | Show raw memory object. | `GET /api/memories/{id}?raw=true` | `OPEN_DRAWER` | none | JSON visible. |
| `MEM-011` | Add relationship | Relationships section | Create relation to another memory. | `POST /api/memory-links` or `POST /graph/update` | `OPEN_MODAL` | `memory.link_created` | Edge appears. |
| `MEM-012` | Remove relationship | Relationship row | Remove link. | `DELETE /api/memory-links/{id}` or `POST /graph/update` | `DESTRUCTIVE` | `memory.link_removed` | Edge removed. |
| `MEM-013` | Split memory | Actions | Split one memory into two drafts. | `POST /api/memories/{id}/split` | `OPEN_MODAL` | `memory.split` | Drafts created. |
| `MEM-014` | Merge memories | Actions | Merge with selected memory. | `POST /api/memories/merge` | `OPEN_MODAL` | `memory.merged` | Merged memory created or original updated. |
| `MEM-015` | Convert to runbook | Actions | Create runbook-type memory from current. | `PATCH /api/memories/{id}` | `SUBMIT_FORM` | `memory.kind_changed` | Kind changes. |
| `MEM-016` | Convert to workspace rule | Actions | Create workspace rule based on memory. | `POST /api/workspaces/{id}/rules` | `OPEN_MODAL` | `workspace.rule_created` | Rule appears. |
| `MEM-017` | Use in chat | Actions | Attach memory to current/new chat. | chat context endpoint | `OPEN_MODAL` | `chat.memory_attached` | Chat opens with chip. |
| `MEM-018` | Use in packet | Actions | Open packet builder with memory pinned. | none | `NAVIGATE` | none | Builder opens. |
| `MEM-019` | Archive | Actions | Archive memory. | `PATCH /api/memories/{id}` | `OPEN_MODAL` | `memory.archived` | State archived. |
| `MEM-020` | Forget | Actions | Start forget flow. | none until confirm | `DESTRUCTIVE` | final forget event | Forget modal opens. |
| `MEM-021` | Close inspector | Header | Close inspector. | none | `DISMISS` | none | Closes and preserves list. |

## Memory Edit Form

| ID | Field/Control | Action | Validation | Backend | Audit | Test |
|---|---|---|---|---|---|---|
| `MEDIT-001` | Title field | Edit title. | Required or auto-derived; max length. | save via `MEM-002` | `memory.updated` | Empty shows error or auto title. |
| `MEDIT-002` | Body field | Edit canonical memory text. | Required unless tombstone; warn if secret detected. | save via `MEM-002` | `memory.updated` | Secret warning appears. |
| `MEDIT-003` | Summary field | Edit short summary. | Optional; max length. | save | `memory.updated` | Persists. |
| `MEDIT-004` | Kind dropdown | Select kind. | Must be known kind. | save | `memory.updated` | Kind persists. |
| `MEDIT-005` | Workspace picker | Assign workspace(s). | At least one unless global allowed. | save | `memory.workspace_changed` | Workspace changes. |
| `MEDIT-006` | Tag editor | Add/remove tags. | Normalized lowercase unless settings allow. | save | `memory.tags_changed` | Tags persist. |
| `MEDIT-007` | Authority dropdown | Set authority level. | Requires permission for high authority. | save | `memory.authority_changed` | High authority requires confirmation. |
| `MEDIT-008` | Confidence slider/input | Set confidence. | 0 to 1. | save | `memory.confidence_changed` | Persists. |
| `MEDIT-009` | Valid from/until | Set freshness window. | Valid date order. | save | `memory.freshness_changed` | Stale status updates. |
| `MEDIT-010` | Sensitive labels | Toggle taint labels. | External AI blocked if sensitive. | save | `memory.sensitivity_changed` | Packet exclusion changes. |
| `MEDIT-011` | Save | Persist edit form. | All fields valid. | `PATCH /api/memories/{id}` | specific | Persists after refresh. |
| `MEDIT-012` | Cancel | Discard edits. | none | none | none | No changes. |

## Memory Access Control

| ID | Control | Meaning | Action | Backend | Audit | Test |
|---|---|---|---|---|---|---|
| `MACL-001` | Stored toggle | Whether content exists in store. | Usually read-only except forget/restore if supported. | memory status | `memory.storage_changed` if changed | Cannot fake delete. |
| `MACL-002` | Visible in Library toggle | Show in default Library views. | Toggle visible/hidden. | `PATCH /api/memories/{id}/access` | `memory.visibility_changed` | Hidden removed from default but searchable with filter. |
| `MACL-003` | Agent-readable toggle | Allow local agents to use in packets. | Toggle. | access endpoint | `memory.agent_readable_changed` | Packet inclusion changes. |
| `MACL-004` | External AI allowed toggle | Allow ChatGPT/cloud packet use. | Toggle with sensitive warning. | access endpoint | `memory.external_ai_changed` | External packet filter obeys it. |
| `MACL-005` | Workspace grants | Select workspaces allowed. | Add/remove grant. | access endpoint | `memory.workspace_grant_changed` | Out-of-scope packets exclude it. |
| `MACL-006` | Harness grants | Select harnesses allowed. | Add/remove grant. | access endpoint | `memory.harness_grant_changed` | Harness packet obeys it. |
| `MACL-007` | Model/provider grants | Select providers/models. | Add/remove grant. | access endpoint | `memory.model_grant_changed` | ChatGPT blocked if not granted. |
| `MACL-008` | Actionable dropdown | Read-only, suggest, task-create, approval-required, never actionable. | Set actionability. | access endpoint | `memory.actionability_changed` | Agent run plan shows capability. |
| `MACL-009` | Apply access template | Apply prebuilt policy. | Select template and preview changes. | access endpoint | `memory.access_template_applied` | Diff visible before apply. |
| `MACL-010` | Save access | Persist access changes. | access endpoint | `SUBMIT_FORM` | specific access events | Changes persist. |
| `MACL-011` | Reset access | Revert unsaved access edits. | none | local | none | Reverts. |

Access templates:

- Private stored;
- Local agents only;
- Current workspace agents;
- External AI allowed;
- Runbook public to local harnesses;
- Never actionable;
- Approval required for action.

## Forget Flow

| ID | Control | Step | Action | Backend | Profile | Audit | Test |
|---|---|---|---|---|---|---|---|
| `FORG-001` | Forget button | Entry | Open forget confirmation. | none | `DESTRUCTIVE` | none yet | Modal opens with target. |
| `FORG-002` | Keep tombstone option | Confirmation | Choose content deletion with audit tombstone. | local until confirm | `TOGGLE` | none | Option selected. |
| `FORG-003` | Remove audit if allowed option | Confirmation | Choose hard forget where allowed. | local until confirm | `TOGGLE` | none | Disabled if policy blocks. |
| `FORG-004` | Also remove derived vectors/indexes checkbox | Confirmation | Ensure derived retrieval data deletion. | local until confirm | `TOGGLE` | none | Checked by default. |
| `FORG-005` | Typed confirmation input | Confirmation | Require memory title/count for destructive operation. | local | validate | none | Confirm disabled until match. |
| `FORG-006` | Confirm forget | Confirmation | Execute forget. | `POST /forget` | `DESTRUCTIVE` | `memory.forgotten` or `memory.bulk_forgotten` | Memory absent from search and packets. |
| `FORG-007` | Cancel forget | Confirmation | Close modal without change. | none | `DISMISS` | none | No change. |
| `FORG-008` | View tombstone | After success | Open tombstone/audit entry. | `GET /api/audit?target=` | `OPEN_DRAWER` | none | Tombstone has no content. |
| `FORG-009` | Retry forget | Error | Retry failed forget. | `POST /forget` | `RETRY` | `memory.forget_retry` | Same target, no duplicate. |

## Draft Memory Review

| ID | Control | Action | Backend | Profile | Audit | Test |
|---|---|---|---|---|---|---|
| `DRAFT-001` | Draft row | Open draft detail. | `GET /api/memory/drafts/{id}` | `OPEN_DRAWER` | none | Detail opens. |
| `DRAFT-002` | Approve active | Approve as active memory. | `POST /api/memory/drafts/{id}/approve` | `SUBMIT_FORM` | `memory.approved_active` | Active memory appears. |
| `DRAFT-003` | Approve private | Approve as stored private. | approve endpoint | `SUBMIT_FORM` | `memory.approved_private` | Private access set. |
| `DRAFT-004` | Edit then approve | Open edit form before approval. | draft endpoint | `OPEN_MODAL` | `memory.draft_edited` then approve | Edited text persists. |
| `DRAFT-005` | Reject | Reject draft. | `POST /api/memory/drafts/{id}/reject` | `SUBMIT_FORM` | `memory.draft_rejected` | Draft removed from queue. |
| `DRAFT-006` | Merge with existing | Merge draft into existing memory. | `POST /api/memories/merge` | `OPEN_MODAL` | `memory.draft_merged` | Existing memory updated. |
| `DRAFT-007` | Mark source ignored | Prevent similar drafts from source. | source import rule endpoint | `OPEN_MODAL` | `source.ignore_rule_created` | Future drafts suppressed. |
| `DRAFT-008` | Show duplicates | Show possible duplicate memories. | `GET /api/memory/drafts/{id}/duplicates` | `OPEN_DRAWER` | none | Duplicates visible. |
| `DRAFT-009` | Show conflicts | Show conflicting memories. | conflict endpoint | `OPEN_DRAWER` | none | Conflicts visible. |

## Workspaces

### Workspace List

| ID | Control | Action | Backend | Profile | Audit | Test |
|---|---|---|---|---|---|---|
| `WS-001` | New workspace | Open create workspace dialog. | none | `OPEN_MODAL` | none | Dialog opens. |
| `WS-002` | Workspace search | Filter workspaces. | `GET /api/workspaces?q=` | read | none | Results filter. |
| `WS-003` | Workspace row | Open workspace overview. | `GET /api/workspaces/{id}` | `NAVIGATE` | none | Overview opens. |
| `WS-004` | Row overflow | Open workspace actions. | none | `OPEN_MODAL` | none | Menu opens. |
| `WS-005` | Rename workspace | Rename. | `PATCH /api/workspaces/{id}` | `SUBMIT_FORM` | `workspace.renamed` | Name persists. |
| `WS-006` | Archive workspace | Archive after confirm. | `PATCH /api/workspaces/{id}` | `DESTRUCTIVE` | `workspace.archived` | Workspace hidden by default. |
| `WS-007` | Duplicate workspace | Create workspace with copied rules, not memories by default. | `POST /api/workspaces/{id}/duplicate` | `OPEN_MODAL` | `workspace.duplicated` | New workspace appears. |
| `WS-008` | Export workspace | Export workspace manifest and selected memory refs. | `GET /api/workspaces/{id}/export` | `EXPORT` | `workspace.exported` | Export created. |
| `WS-009` | Connect harness | Open harness assignment. | `GET /api/harnesses` | `OPEN_MODAL` | `workspace.harness_assigned` | Harness shown. |
| `WS-010` | Compile packet | Open Packet Builder scoped to workspace. | none | `NAVIGATE` | none | Builder opens with scope. |

### Create Workspace Dialog

| ID | Field/Control | Action | Validation | Backend | Audit | Test |
|---|---|---|---|---|---|---|
| `WS-020` | Name field | Enter workspace name. | Required, unique or confirm duplicate. | submit | `workspace.created` | Required error if empty. |
| `WS-021` | Description field | Enter description. | Optional. | submit | `workspace.created` | Persists. |
| `WS-022` | Local folder/repo picker | Attach source root. | Must be accessible; optional. | source creation | `source.connected` | Source import job visible. |
| `WS-023` | Default access mode | Select private/draft/agent-readable. | Required. | workspace create | `workspace.created` | New imports use default. |
| `WS-024` | Default packet policy | Select policy. | Required. | workspace create | `workspace.created` | Packets default to policy. |
| `WS-025` | Scan now checkbox | Start indexing after creation. | Disabled without source. | source job | `source.scan_started` | Job appears. |
| `WS-026` | Create | Create workspace. | Valid form. | `POST /api/workspaces` | `workspace.created` | Workspace opens. |
| `WS-027` | Cancel | Close dialog. | none | none | none | No workspace created. |

### Workspace Detail

| ID | Control | Action | Backend | Profile | Audit | Test |
|---|---|---|---|---|---|---|
| `WS-040` | Overview tab | Show workspace overview. | `GET /api/workspaces/{id}/overview` | `NAVIGATE` | none | Overview visible. |
| `WS-041` | Memories tab | Show scoped Library. | `GET /memories?workspace=` | `NAVIGATE` | none | Memories visible. |
| `WS-042` | Sources tab | Show workspace sources. | `GET /api/sources?workspace=` | `NAVIGATE` | none | Sources visible. |
| `WS-043` | Packets tab | Show workspace packets. | `GET /api/packets?workspace=` | `NAVIGATE` | none | Packets visible. |
| `WS-044` | Agents tab | Show workspace harness/runs. | `GET /api/runs?workspace=` | `NAVIGATE` | none | Runs visible. |
| `WS-045` | Insights tab | Show workspace insights. | `GET /api/insights?workspace=` | `NAVIGATE` | none | Insights visible. |
| `WS-046` | Rules tab | Show workspace rules. | `GET /api/workspaces/{id}/rules` | `NAVIGATE` | none | Rules visible. |
| `WS-047` | Audit tab | Show workspace audit. | `GET /api/audit?workspace=` | `NAVIGATE` | none | Events visible. |
| `WS-048` | Settings tab | Show workspace settings. | `GET /api/workspaces/{id}/settings` | `NAVIGATE` | none | Settings visible. |
| `WS-049` | Assign memories | Open memory assignment picker. | `GET /search` | `OPEN_MODAL` | `workspace.memories_assigned` | Selected memories assigned. |
| `WS-050` | Manage access defaults | Open access defaults editor. | workspace settings | `OPEN_MODAL` | `workspace.access_defaults_changed` | New imports obey defaults. |
| `WS-051` | Create rule | Open rule editor. | none | `OPEN_MODAL` | `workspace.rule_created` | Rule appears. |
| `WS-052` | Delete rule | Remove workspace rule. | `DELETE /api/workspaces/{id}/rules/{rule_id}` | `DESTRUCTIVE` | `workspace.rule_deleted` | Rule removed. |

## Packets

### Packet Builder

| ID | Control | Action | Backend | Profile | Audit | Keyboard | Mobile | Test |
|---|---|---|---|---|---|---|---|---|
| `PKT-001` | New packet | Open empty builder. | none | `NAVIGATE` | none | Ctrl+N in Packets | FAB | Builder opens. |
| `PKT-002` | Query/task field | Enter packet objective. | local | edit | none | Ctrl+Enter compile | Multiline | Required for compile. |
| `PKT-003` | Target selector | Select Chat, ChatGPT, Codex, OpenCode, Qwen, Harness, Markdown, JSON. | local | `OPEN_MODAL` | none | none | Sheet | Adapter changes. |
| `PKT-004` | Workspace scope | Select workspace(s). | local + workspace list | `OPEN_MODAL` | none | none | Sheet | Scope chip updates. |
| `PKT-005` | Source scope | Select sources. | `GET /api/sources` | `OPEN_MODAL` | none | none | Sheet | Scope updates. |
| `PKT-006` | Memory state allowlist | Active/private if allowed/draft/stale/archived toggles. | local | `OPEN_MODAL` | none | none | Sheet | Private requires permission. |
| `PKT-007` | Access grant scope | Select grants for target. | access endpoint | `OPEN_MODAL` | none | none | Sheet | External blocked records excluded. |
| `PKT-008` | Max tokens/chars | Set budget. | local | edit | none | none | Numeric input | Compile obeys budget. |
| `PKT-009` | Policy selector | Choose d-acca/helper-lazy/MoME policy. | local | `OPEN_MODAL` | none | none | Sheet | Request uses policy. |
| `PKT-010` | Freshness requirement | Set current/latest/stale allowed. | local | `TOGGLE` | none | none | Sheet | Stale warnings change. |
| `PKT-011` | Include tags | Add include tags. | local | edit | none | none | Sheet | Compile filters. |
| `PKT-012` | Exclude tags | Add exclude tags. | local | edit | none | none | Sheet | Compile filters. |
| `PKT-013` | Output format | Markdown/JSON/agent adapter. | local | `TOGGLE` | none | none | Sheet | Preview format changes. |
| `PKT-014` | Compile | Compile packet. | `POST /packet` | `SUBMIT_FORM` | `packet.compiled` | Ctrl+Enter | Primary button | Packet preview appears. |
| `PKT-015` | Recompile | Recompile with same settings. | `POST /packet` | `SUBMIT_FORM` | `packet.recompiled` | none | Button | New version appears. |
| `PKT-016` | Reset builder | Clear builder after confirm if unsaved. | none | `OPEN_MODAL` | none | none | Same | Fields clear. |
| `PKT-017` | Save as template | Save packet settings as template. | `POST /api/packet-templates` | `SUBMIT_FORM` | `packet.template_saved` | none | Sheet | Template appears. |

### Packet Preview And Evidence

| ID | Control | Action | Backend | Profile | Audit | Test |
|---|---|---|---|---|---|---|
| `PKT-030` | Model-visible tab | Show exact packet text. | packet result | local | none | Text visible. |
| `PKT-031` | Selected evidence tab | Show included memories. | packet result | local | none | Evidence visible. |
| `PKT-032` | Rejected evidence tab | Show rejected candidates. | packet result/proof | local | none | Rejections visible. |
| `PKT-033` | Warnings tab | Show stale/conflict/sensitive/budget warnings. | packet result | local | none | Warnings visible. |
| `PKT-034` | Copy packet | Copy model-visible packet. | local | `COPY` | `packet.copied` if setting enabled | Clipboard contains text. |
| `PKT-035` | Export markdown | Export packet markdown. | `GET /api/packets/{id}/export?format=md` | `EXPORT` | `packet.exported` | File/text created. |
| `PKT-036` | Export JSON | Export packet JSON. | export endpoint | `EXPORT` | `packet.exported` | JSON valid. |
| `PKT-037` | Send to chat | Attach packet to chat. | chat context endpoint | `OPEN_MODAL` | `packet.sent_to_chat` | Chat opens with packet. |
| `PKT-038` | Send to harness | Create run plan with packet. | run plan endpoint | `OPEN_MODAL` | `packet.sent_to_harness_plan` | Planned run opens. |
| `PKT-039` | Prepare ChatGPT | Open handoff flow. | handoff adapter | `OPEN_MODAL` | `handoff.created` | Handoff preview opens. |
| `PKT-040` | Open proof | Open proof inspector. | `GET /proof/{route_id}` | `OPEN_DRAWER` | none | Proof visible. |
| `PKT-041` | Remove selected evidence | Exclude memory and recompile. | local + `POST /packet` | `SUBMIT_FORM` | `packet.evidence_removed` | New packet excludes memory. |
| `PKT-042` | Include rejected evidence | Request include rejected item. | access/policy change then `POST /packet` | `OPEN_MODAL` | `packet.rejected_evidence_inclusion_requested` | Requires reason/access change. |
| `PKT-043` | Pin evidence | Pin memory for future packet/template. | packet settings endpoint | `SUBMIT_FORM` | `packet.evidence_pinned` | Pin visible. |
| `PKT-044` | Open evidence memory | Open memory inspector. | memory detail | `OPEN_DRAWER` | none | Memory opens. |
| `PKT-045` | Rate packet useful | Feedback. | `POST /feedback` | `SUBMIT_FORM` | `feedback.useful` | State saved. |
| `PKT-046` | Rate packet wrong/partial/stale/unsafe | Feedback with note. | `POST /feedback` | `OPEN_MODAL` | specific feedback | Note saved. |

### Packet History

| ID | Control | Action | Backend | Profile | Audit | Test |
|---|---|---|---|---|---|---|
| `PKT-060` | Packet history search | Search packets. | `GET /api/packets?q=` | read | none | Results filter. |
| `PKT-061` | Packet row | Open packet detail. | `GET /api/packets/{id}` | `OPEN_DRAWER` | none | Detail opens. |
| `PKT-062` | Replay packet | Re-run same packet compile against current memory. | `POST /packet` | `SUBMIT_FORM` | `packet.replayed` | New packet version. |
| `PKT-063` | Compare packets | Select second packet and open diff. | `GET /api/packets/{id}` | `OPEN_MODAL` | none | Diff visible. |
| `PKT-064` | Delete packet artifact | Delete saved artifact if policy allows. | `DELETE /api/packets/{id}` | `DESTRUCTIVE` | `packet.deleted` | Packet removed or tombstoned. |
| `PKT-065` | Filter by workspace | Filter packet list. | `GET /api/packets?workspace=` | `TOGGLE` | none | List filters. |
| `PKT-066` | Filter by target | Filter by target adapter/model. | query param | `TOGGLE` | none | List filters. |
| `PKT-067` | Filter warnings | Show packets with warnings. | query param | `TOGGLE` | none | List filters. |

## Proof Inspector

| ID | Control | Action | Backend | Profile | Audit | Test |
|---|---|---|---|---|---|---|
| `PROOF-001` | Summary tab | Show readable included/rejected summary. | proof data | local | none | Included/rejected reasons visible. |
| `PROOF-002` | Route tab | Show route id, strategy, experts, router scores. | `GET /proof/{route_id}` | read | none | Route fields visible. |
| `PROOF-003` | Selected tab | Show selected evidence with authority/freshness/access. | proof data | local | none | Evidence rows visible. |
| `PROOF-004` | Rejected tab | Show rejected evidence and reasons. | proof data | local | none | Rejections visible. |
| `PROOF-005` | Conflicts tab | Show conflict pairs. | proof data | local | none | Conflicts visible or empty. |
| `PROOF-006` | Safety tab | Show taint/exposure policy. | proof data | local | none | Sensitive exclusions visible. |
| `PROOF-007` | Budget tab | Show token/char budget and overflow. | proof data | local | none | Budget visible. |
| `PROOF-008` | Raw JSON tab | Show raw proof JSON. | proof data | local | none | JSON visible. |
| `PROOF-009` | Copy proof summary | Copy readable proof summary. | local | `COPY` | optional | Copied. |
| `PROOF-010` | Export proof JSON | Export proof. | `GET /proof/{route_id}` | `EXPORT` | `proof.exported` | JSON exported. |
| `PROOF-011` | Open memory from proof | Open memory inspector. | memory endpoint | `OPEN_DRAWER` | none | Memory opens. |
| `PROOF-012` | Mark selection wrong | Send feedback that selected evidence was wrong. | `POST /feedback` | `OPEN_MODAL` | `feedback.wrong` | Feedback saved. |
| `PROOF-013` | Mark exclusion wrong | Send feedback that rejected evidence should be included. | `POST /feedback` | `OPEN_MODAL` | `feedback.partial` | Feedback saved. |

## ChatGPT Handoff

| ID | Control | Action | Backend | Profile | Audit | Test |
|---|---|---|---|---|---|---|
| `HDOFF-001` | Target conversation mode | New chat or existing chat. | browser adapter if available | `TOGGLE` | none | Mode visible. |
| `HDOFF-002` | Preview prompt | Show exact text to paste. | packet data | local | none | Prompt visible. |
| `HDOFF-003` | External memory filter | Show omitted private/sensitive records. | packet/proof | `OPEN_DRAWER` | none | Exclusions visible. |
| `HDOFF-004` | Open ChatGPT Draft | Open ChatGPT and insert text without sending. | browser automation adapter | external | `handoff.opened` | Text appears in composer, not sent. |
| `HDOFF-005` | Copy all | Copy prompt/context fallback. | local | `COPY` | `handoff.copied` | Clipboard contains full draft. |
| `HDOFF-006` | Save handoff | Save handoff artifact. | `POST /api/handoffs` | `SUBMIT_FORM` | `handoff.saved` | Appears in packet history. |
| `HDOFF-007` | Cancel handoff | Close handoff modal. | none | `DISMISS` | none | No external action. |
| `HDOFF-008` | Regenerate for external target | Recompile with external provider filters. | `POST /packet` | `SUBMIT_FORM` | `packet.recompiled_external` | Sensitive records excluded. |

## Harnesses

### Harness Registry

| ID | Control | Action | Backend | Profile | Audit | Test |
|---|---|---|---|---|---|---|
| `HAR-001` | Add harness | Open harness setup wizard. | none | `OPEN_MODAL` | none | Wizard opens. |
| `HAR-002` | Harness row | Open harness detail. | `GET /api/harnesses/{id}` | `OPEN_DRAWER` | none | Detail opens. |
| `HAR-003` | Refresh status | Recheck harness heartbeat/capabilities. | `POST /api/harnesses/{id}/refresh` | `ASYNC_JOB` | `harness.refreshed` | Status updates. |
| `HAR-004` | Launch run | Open run plan builder for harness. | none | `OPEN_MODAL` | none | Plan opens. |
| `HAR-005` | View logs | Open harness logs. | `GET /api/harnesses/{id}/logs` | `OPEN_DRAWER` | none | Logs visible. |
| `HAR-006` | Collect diagnostics | Run harness diagnostics. | `POST /api/harnesses/{id}/diagnostics` | `ASYNC_JOB` | `harness.diagnostics_run` | Report appears. |
| `HAR-007` | Disable harness | Disable after confirm. | `PATCH /api/harnesses/{id}` | `DESTRUCTIVE` | `harness.disabled` | Harness unavailable. |
| `HAR-008` | Rotate token | Rotate pairing/access token. | `POST /api/harnesses/{id}/rotate-token` | `DESTRUCTIVE` | `harness.token_rotated` | New pairing required. |
| `HAR-009` | Assign workspace | Grant harness to workspace. | `PATCH /api/harnesses/{id}/workspaces` | `OPEN_MODAL` | `harness.workspace_grant_changed` | Workspace shown. |

### Harness Setup Wizard

| ID | Step/Control | Action | Backend | Profile | Audit | Test |
|---|---|---|---|---|---|---|
| `HAR-020` | Type: this machine | Choose local harness. | local probe | `TOGGLE` | none | Type selected. |
| `HAR-021` | Type: remote Windows PC | Choose remote Windows harness. | none | `TOGGLE` | none | Instructions change. |
| `HAR-022` | Type: remote Linux server | Choose remote Linux harness. | none | `TOGGLE` | none | Instructions change. |
| `HAR-023` | Type: Codex/OpenCode existing | Choose existing agent environment. | none | `TOGGLE` | none | Adapter fields shown. |
| `HAR-024` | Name field | Name harness. | Required. | submit | `harness.created` | Name persists. |
| `HAR-025` | Host/endpoint field | Enter endpoint. | Required for remote. | submit/probe | `harness.created` | Validation error if unreachable. |
| `HAR-026` | Generate pairing token | Create one-time token. | `POST /api/harnesses/pairing-token` | `SUBMIT_FORM` | `harness.pairing_token_created` | Token shown once. |
| `HAR-027` | Copy install command | Copy setup command. | local | `COPY` | optional | Command copied. |
| `HAR-028` | Verify pairing | Check harness connection. | `POST /api/harnesses/verify` | `ASYNC_JOB` | `harness.pairing_verified` | Pending becomes verified. |
| `HAR-029` | Run capability check | Check git/shell/node/python/models/browser/artifacts. | `POST /api/harnesses/{id}/capabilities` | `ASYNC_JOB` | `harness.capability_check_run` | Capability matrix visible. |
| `HAR-030` | Workspace grants | Assign allowed workspaces. | `PATCH /api/harnesses/{id}/workspaces` | `SUBMIT_FORM` | `harness.workspace_grant_changed` | Grants persist. |
| `HAR-031` | Save harness | Save final harness record. | `POST /api/harnesses` | `SUBMIT_FORM` | `harness.created` | Harness in registry. |
| `HAR-032` | Cancel setup | Cancel wizard. | none | `DISMISS` | none | No harness created unless already saved as pending. |

## Agent Run Plans And Running Runs

### Planned Run Card/Form

| ID | Control | Action | Backend | Profile | Audit | Test |
|---|---|---|---|---|---|---|
| `RUN-001` | Task field | Edit run objective. | local | edit | none | Required. |
| `RUN-002` | Workspace selector | Choose workspace. | workspace list | `OPEN_MODAL` | none | Required. |
| `RUN-003` | Harness selector | Choose target machine. | `GET /api/harnesses` | `OPEN_MODAL` | none | Offline disabled. |
| `RUN-004` | Agent/model selector | Choose Codex/OpenCode/Qwen/model. | harness capabilities | `OPEN_MODAL` | none | Only available models selectable. |
| `RUN-005` | Repo/branch/PR fields | Set code target. | repo adapter | edit/validate | none | Invalid PR shows error. |
| `RUN-006` | Packet selector | Attach or compile context packet. | `POST /packet` or `GET /api/packets` | `OPEN_MODAL` | `run.packet_attached` | Packet id visible. |
| `RUN-007` | Read permission checkbox | Grant read access. | local plan | `TOGGLE` | none until launch | Shown in permission summary. |
| `RUN-008` | Write permission checkbox | Grant edit access. | local plan | `TOGGLE` | none until launch | Requires confirmation. |
| `RUN-009` | Shell permission checkbox | Grant shell command access. | local plan | `TOGGLE` | none until launch | Requires high-risk confirmation. |
| `RUN-010` | Network permission checkbox | Grant network if harness supports. | local plan | `TOGGLE` | none until launch | Disabled by default. |
| `RUN-011` | Release/package permission | Allow build/package artifact. | local plan | `TOGGLE` | none until launch | Release push still blocked. |
| `RUN-012` | Loop cap | Set max loops. | local plan | edit | none | Required for loop tasks. |
| `RUN-013` | Runtime timeout | Set max runtime. | local plan | edit | none | Required. |
| `RUN-014` | Approval gates | Set before edits/before release/on dangerous action. | local plan | `OPEN_MODAL` | none | Gates shown. |
| `RUN-015` | Notification policy | Set notify on blocked/done/failed/release ready. | local plan | `OPEN_MODAL` | none | Policy visible. |
| `RUN-016` | Preview plan | Show complete plan and permissions. | local | `OPEN_DRAWER` | none | Summary visible. |
| `RUN-017` | Launch | Launch run after confirmation. | `POST /api/runs` | `SUBMIT_FORM` | `run.launched` | Run appears. |
| `RUN-018` | Save as template | Save run plan template. | `POST /api/run-templates` | `SUBMIT_FORM` | `run.template_saved` | Template appears. |
| `RUN-019` | Cancel plan | Cancel draft run. | none or run plan endpoint | `DISMISS` | `run_plan.cancelled` if persisted | Plan removed. |

### Running Run Controls

| ID | Control | Action | Backend | Profile | Audit | Test |
|---|---|---|---|---|---|---|
| `RUN-040` | Open transcript | Show live transcript. | `GET /api/runs/{id}/transcript` | `OPEN_DRAWER` | none | Transcript visible. |
| `RUN-041` | Open artifacts | Show artifacts. | `GET /api/runs/{id}/artifacts` | `OPEN_DRAWER` | none | Artifacts visible. |
| `RUN-042` | Open changed files | Show changed files. | harness/git adapter | `OPEN_DRAWER` | none | File list visible. |
| `RUN-043` | Open tests | Show tests run/results. | run endpoint | `OPEN_DRAWER` | none | Test logs visible. |
| `RUN-044` | Pause | Pause run if supported. | `PATCH /api/runs/{id}` | `SUBMIT_FORM` | `run.paused` | Status paused. |
| `RUN-045` | Resume | Resume paused run. | `PATCH /api/runs/{id}` | `SUBMIT_FORM` | `run.resumed` | Status running. |
| `RUN-046` | Stop | Stop run after confirm. | `PATCH /api/runs/{id}` | `DESTRUCTIVE` | `run.stop_requested` | Status stopping/stopped. |
| `RUN-047` | Send message | Send human instruction to run. | `POST /api/runs/{id}/messages` | `SUBMIT_FORM` | `run.message_sent` | Transcript shows message. |
| `RUN-048` | Attach more context | Compile/attach additional packet. | `POST /api/runs/{id}/context` | `OPEN_MODAL` | `run.context_attached` | Context event appears. |
| `RUN-049` | Revoke write access | Revoke write permission mid-run. | `PATCH /api/runs/{id}/permissions` | `DESTRUCTIVE` | `run.write_revoked` | Plan updates. |
| `RUN-050` | Request status | Ask agent for status. | `POST /api/runs/{id}/status-request` | `SUBMIT_FORM` | `run.status_requested` | Status response appears. |
| `RUN-051` | Approve blocked action | Approve current blocked action. | approval endpoint | `SUBMIT_FORM` | `approval.approved` | Run resumes. |
| `RUN-052` | Deny blocked action | Deny current blocked action. | approval endpoint | `SUBMIT_FORM` | `approval.denied` | Run adapts/stops. |
| `RUN-053` | Mark result useful | Feedback on run. | `POST /api/runs/{id}/feedback` | `SUBMIT_FORM` | `run.feedback_useful` | Feedback saved. |
| `RUN-054` | Mark result wrong | Feedback with note. | feedback endpoint | `OPEN_MODAL` | `run.feedback_wrong` | Note saved. |
| `RUN-055` | Create memory from run | Draft memory from run summary/artifact. | draft memory endpoint | `OPEN_MODAL` | `memory.draft_created` | Draft appears. |
| `RUN-056` | Notify me | Set one-off notification. | notification endpoint | `SUBMIT_FORM` | `run.notification_set` | Notification policy updates. |

Special security loop requirement:

- `RUN-012` loop cap cannot be empty.
- `RUN-014` must include approval before release/push.
- `RUN-011` allows package build only, not publish.
- "Zero bugs" label must display scanner/review source and timestamp.

## Visualizations And Data Views

These controls cover graph, neuron/node, packet, timeline, and health visualizations. They are read-only unless a row explicitly writes graph relationships or workspace rules.

### Graph View

| ID | Control | Action | Backend | Profile | Audit | Test |
|---|---|---|---|---|---|---|
| `VIS-001` | Open graph view | Switch current Library/Workspace to graph view. | `GET /graph?project=` | `TOGGLE` | none | Graph loads with scoped memories. |
| `VIS-002` | Node/neuron click | Select memory/source/packet/run node. | graph payload or entity endpoint | `OPEN_DRAWER` | none | Inspector opens for selected node. |
| `VIS-003` | Node/neuron double click | Open full entity detail. | entity endpoint | `OPEN_DRAWER` or `NAVIGATE` | none | Detail opens. |
| `VIS-004` | Node hover | Show compact label, state, access, source. | graph payload | local | none | Tooltip appears and does not obscure node. |
| `VIS-005` | Expand neighbors | Load adjacent nodes. | `GET /graph?node=&depth=` | `ASYNC_JOB` | none | More nodes appear. |
| `VIS-006` | Collapse cluster | Collapse workspace/source/kind cluster. | local | `TOGGLE` | none | Cluster collapses. |
| `VIS-007` | Fit to selection | Zoom/pan graph to selected nodes. | local | local | none | Selection centered. |
| `VIS-008` | Zoom in | Increase graph zoom. | local | local | none | Zoom changes. |
| `VIS-009` | Zoom out | Decrease graph zoom. | local | local | none | Zoom changes. |
| `VIS-010` | Reset layout | Reset graph viewport/layout. | local | `OPEN_MODAL` if custom layout would be lost | none | Layout resets. |
| `VIS-011` | Filter graph | Open graph filters for workspace/state/access/kind/source. | graph query params | `OPEN_MODAL` | none | Graph filters. |
| `VIS-012` | Show hidden/private overlay | Toggle visibility of hidden/private node counts without exposing text. | graph query/access policy | `TOGGLE` | none | Private nodes summarized, not leaked. |
| `VIS-013` | Edge click | Open relationship detail. | `GET /api/memory-links/{id}` or graph payload | `OPEN_DRAWER` | none | Relationship detail opens. |
| `VIS-014` | Create edge | Create relationship between two selected nodes. | `POST /graph/update` | `OPEN_MODAL` | `memory.link_created` | Edge appears. |
| `VIS-015` | Delete edge | Remove relationship after confirm. | `POST /graph/update` | `DESTRUCTIVE` | `memory.link_removed` | Edge removed. |
| `VIS-016` | Change edge relation | Set supports/contradicts/derived_from/supersedes/blocks/related. | `POST /graph/update` | `OPEN_MODAL` | `memory.link_updated` | Relation changes. |
| `VIS-017` | Summarize selection | Create read-only summary of selected nodes. | chat/summarize endpoint with selected ids | `SUBMIT_FORM` | `visualization.selection_summarized` | Summary card appears. |
| `VIS-018` | Use selection in packet | Open Packet Builder with selected nodes pinned. | packet builder | `NAVIGATE` | none | Builder opens with pinned evidence. |
| `VIS-019` | Export graph image | Export current graph as image/SVG if implemented. | visualization export | `EXPORT` | `visualization.graph_exported` | Export created. |
| `VIS-020` | Export graph JSON | Export current graph data. | `GET /graph?project=` | `EXPORT` | `visualization.graph_json_exported` | JSON exported. |

### Timeline View

| ID | Control | Action | Backend | Profile | Audit | Test |
|---|---|---|---|---|---|---|
| `VIS-030` | Open timeline view | Switch to timeline. | `GET /api/timeline` | `TOGGLE` | none | Timeline loads. |
| `VIS-031` | Lane toggle | Show/hide chat, memories, packets, runs, sources, approvals, forgets. | local/query params | `TOGGLE` | none | Lane visibility changes. |
| `VIS-032` | Date range | Set timeline range. | query params | `OPEN_MODAL` | none | Timeline range changes. |
| `VIS-033` | Timeline event click | Open event detail. | entity/audit endpoint | `OPEN_DRAWER` | none | Detail opens. |
| `VIS-034` | Jump to source | Open source entity for event. | source endpoint | `OPEN_DRAWER` or `NAVIGATE` | none | Source opens. |
| `VIS-035` | Jump to packet/run/memory | Open target entity. | entity endpoint | `OPEN_DRAWER` or `NAVIGATE` | none | Target opens. |
| `VIS-036` | Export timeline | Export filtered timeline. | timeline export endpoint | `EXPORT` | `visualization.timeline_exported` | Export created. |

### Packet Diff View

| ID | Control | Action | Backend | Profile | Audit | Test |
|---|---|---|---|---|---|---|
| `VIS-050` | Open packet diff | Compare two packet versions. | `GET /api/packets/{id}` x2 | `OPEN_MODAL` | none | Diff opens. |
| `VIS-051` | Select left packet | Choose baseline packet. | packet history | `OPEN_MODAL` | none | Left side changes. |
| `VIS-052` | Select right packet | Choose comparison packet. | packet history | `OPEN_MODAL` | none | Right side changes. |
| `VIS-053` | Added evidence tab | Show added memories. | diff payload | local | none | Added list visible. |
| `VIS-054` | Removed evidence tab | Show removed memories. | diff payload | local | none | Removed list visible. |
| `VIS-055` | Reordered evidence tab | Show ordering changes. | diff payload | local | none | Reordered list visible. |
| `VIS-056` | Warning diff tab | Show warning changes. | diff payload | local | none | Warning diff visible. |
| `VIS-057` | Open memory from diff | Open memory inspector. | memory endpoint | `OPEN_DRAWER` | none | Memory opens. |
| `VIS-058` | Export diff | Export packet diff. | diff export endpoint | `EXPORT` | `visualization.packet_diff_exported` | Export created. |

### Workspace Health View

| ID | Control | Action | Backend | Profile | Audit | Test |
|---|---|---|---|---|---|---|
| `VIS-070` | Open workspace health | Show memory/source/packet/run health for workspace. | `GET /api/workspaces/{id}/health` | `OPEN_DRAWER` or tab | none | Health view opens. |
| `VIS-071` | Memory state chart segment | Filter Library by clicked state. | `GET /memories?workspace=&state=` | `NAVIGATE` | none | Library opens filtered. |
| `VIS-072` | Access split chart segment | Filter Library by access. | `GET /memories?workspace=&access=` | `NAVIGATE` | none | Library opens filtered. |
| `VIS-073` | Draft backlog row | Open draft review filtered by workspace. | draft endpoint | `NAVIGATE` | none | Drafts visible. |
| `VIS-074` | Stale memory row | Open stale memories. | memory query | `NAVIGATE` | none | Stale memories visible. |
| `VIS-075` | Packet warning row | Open packet history filtered by warning. | packet query | `NAVIGATE` | none | Packets visible. |
| `VIS-076` | Source failure row | Open source diagnostics. | source diagnostics | `OPEN_DRAWER` | none | Diagnostics visible. |
| `VIS-077` | Export health report | Export workspace health. | health export endpoint | `EXPORT` | `visualization.health_exported` | Report exported. |

## Sources

| ID | Control | Action | Backend | Profile | Audit | Test |
|---|---|---|---|---|---|---|
| `SRC-001` | Add source | Open add source dialog. | none | `OPEN_MODAL` | none | Dialog opens. |
| `SRC-002` | Source type selector | Choose folder/git/chat/transcript/Signal/Recall/run artifacts/DB/upload. | none | `TOGGLE` | none | Fields change. |
| `SRC-003` | Path/URL field | Enter source locator. | validate adapter | edit | none | Invalid shows error. |
| `SRC-004` | Default workspace | Assign source workspace. | workspace list | `OPEN_MODAL` | none | Workspace selected. |
| `SRC-005` | Default access | Select private/draft/agent-readable. | local | `OPEN_MODAL` | none | Access visible. |
| `SRC-006` | Import rules | Open rules editor. | none | `OPEN_MODAL` | none | Rule editor opens. |
| `SRC-007` | Connect source | Save source. | `POST /api/sources` | `SUBMIT_FORM` | `source.connected` | Source appears. |
| `SRC-008` | Scan source | Start/resume indexing. | `POST /api/sources/{id}/scan` | `ASYNC_JOB` | `source.scan_started` | Job progress visible. |
| `SRC-009` | Pause source | Pause indexing. | `PATCH /api/sources/{id}` | `SUBMIT_FORM` | `source.paused` | Status paused. |
| `SRC-010` | Rescan source | Re-index source. | `POST /api/sources/{id}/scan` | `ASYNC_JOB` | `source.rescan_started` | Job starts. |
| `SRC-011` | View extracted memories | Open memory list filtered by source. | `GET /memories?source=` | `NAVIGATE` | none | Library opens filtered. |
| `SRC-012` | View rejected items | Show rejected import candidates. | `GET /api/sources/{id}/rejections` | `OPEN_DRAWER` | none | Rejections visible. |
| `SRC-013` | Edit import rules | Edit rules. | `PATCH /api/sources/{id}/rules` | `OPEN_MODAL` | `source.rules_changed` | Rules persist. |
| `SRC-014` | Clear indexed data | Remove derived index/memory candidates per policy. | `POST /api/sources/{id}/clear-index` | `DESTRUCTIVE` | `source.index_cleared` | Indexed docs removed. |
| `SRC-015` | Remove source | Disconnect source. | `DELETE /api/sources/{id}` | `DESTRUCTIVE` | `source.removed` | Source gone; memory handling choice applied. |
| `SRC-016` | Open source diagnostics | Show source errors/logs. | `GET /api/sources/{id}/diagnostics` | `OPEN_DRAWER` | none | Diagnostics visible. |

## Insights

| ID | Control | Action | Backend | Profile | Audit | Test |
|---|---|---|---|---|---|---|
| `INS-001` | Insight row/card | Open insight detail. | `GET /api/insights/{id}` | `OPEN_DRAWER` | none | Detail opens. |
| `INS-002` | Save insight | Mark saved. | `PATCH /api/insights/{id}` | `SUBMIT_FORM` | `insight.saved` | State saved. |
| `INS-003` | Dismiss insight | Dismiss. | `PATCH /api/insights/{id}` | `SUBMIT_FORM` | `insight.dismissed` | Hidden from default. |
| `INS-004` | Mark wrong | Mark wrong with optional note. | `PATCH /api/insights/{id}` | `OPEN_MODAL` | `insight.marked_wrong` | Feedback saved. |
| `INS-005` | Show proof | Open evidence/proof. | proof/evidence endpoint | `OPEN_DRAWER` | none | Evidence visible. |
| `INS-006` | Create memory | Convert insight to draft/approved memory. | draft endpoint | `OPEN_MODAL` | `memory.draft_created` | Draft/Memory appears. |
| `INS-007` | Create rule | Convert insight to workspace rule. | `POST /api/workspaces/{id}/rules` | `OPEN_MODAL` | `workspace.rule_created` | Rule appears. |
| `INS-008` | Filter insights | Filter by workspace/state/source. | `GET /api/insights` params | `TOGGLE` | none | List filters. |
| `INS-009` | Hide noisy source | Create insight suppression rule. | source/rule endpoint | `OPEN_MODAL` | `insight.source_suppressed` | Similar insights suppressed. |

## Audit

| ID | Control | Action | Backend | Profile | Audit | Test |
|---|---|---|---|---|---|---|
| `AUD-001` | Audit search | Search audit events. | `GET /api/audit?q=` | read | none | Results filter. |
| `AUD-002` | Date range | Filter audit by date. | query params | `OPEN_MODAL` | none | Timeline filters. |
| `AUD-003` | Workspace filter | Filter audit by workspace. | query params | `TOGGLE` | none | Timeline filters. |
| `AUD-004` | Event type filter | Filter by memory/packet/run/access/forget/source/settings. | query params | `TOGGLE` | none | Timeline filters. |
| `AUD-005` | Audit event row | Open event detail. | `GET /api/audit/{id}` | `OPEN_DRAWER` | none | Detail opens. |
| `AUD-006` | Open target | Open memory/packet/run/source referenced by event. | entity endpoint | `OPEN_DRAWER` or `NAVIGATE` | none | Target opens. |
| `AUD-007` | Copy event id | Copy audit id. | local | `COPY` | none | ID copied. |
| `AUD-008` | Export audit slice | Export filtered audit. | `GET /api/audit/export` | `EXPORT` | `audit.exported` | Export created. |

## Settings

| ID | Control | Action | Backend | Profile | Audit | Test |
|---|---|---|---|---|---|---|
| `SET-001` | Service URL field | Change local Alexandria endpoint. | `PATCH /api/settings` | `SUBMIT_FORM` | `settings.service_url_changed` | Health rechecks. |
| `SET-002` | Storage root field | Set storage path. | settings endpoint | `SUBMIT_FORM` | `settings.storage_root_changed` | Requires restart warning if needed. |
| `SET-003` | Require approval before durable memory writes | Toggle. | settings endpoint | `TOGGLE` | `settings.memory_write_approval_changed` | Drafts required when on. |
| `SET-004` | New memories default private | Toggle. | settings endpoint | `TOGGLE` | `settings.default_private_changed` | New memory access default changes. |
| `SET-005` | Allow external AI packets | Toggle. | settings endpoint | `TOGGLE` | `settings.external_ai_changed` | ChatGPT handoff disabled when off. |
| `SET-006` | Redact absolute paths | Toggle. | settings endpoint | `TOGGLE` | `settings.path_redaction_changed` | Packet preview redacts paths. |
| `SET-007` | Keep packet history | Toggle. | settings endpoint | `TOGGLE` | `settings.packet_history_changed` | Packet save behavior changes. |
| `SET-008` | Keep chat history | Toggle. | settings endpoint | `TOGGLE` | `settings.chat_history_changed` | Requires confirm if turning off. |
| `SET-009` | Keep route proofs | Toggle. | settings endpoint | `TOGGLE` | `settings.proof_history_changed` | Proof retention changes. |
| `SET-010` | Create forget tombstones | Toggle. | settings endpoint | `TOGGLE` | `settings.tombstones_changed` | Forget flow default changes. |
| `SET-011` | Enable helper librarian | Toggle. | settings endpoint | `TOGGLE` | `settings.librarian_changed` | Packet plan shows mode. |
| `SET-012` | Enable background insights | Toggle. | settings endpoint | `TOGGLE` | `settings.insights_changed` | Insight jobs start/stop. |
| `SET-013` | Enable remote harness launches | Toggle. | settings endpoint | `TOGGLE` | `settings.remote_harness_changed` | Remote launch controls enable/disable. |
| `SET-014` | ChatGPT handoff adapter | Configure browser/copy-only. | settings endpoint | `OPEN_MODAL` | `settings.chatgpt_handoff_changed` | Handoff behavior changes. |
| `SET-015` | Notification channels | Configure in-app/desktop/phone. | settings endpoint | `OPEN_MODAL` | `settings.notifications_changed` | Test notification available. |
| `SET-016` | Test notification | Send test. | notification endpoint | `SUBMIT_FORM` | `notification.test_sent` | Notification received or error. |
| `SET-017` | Export settings | Export redacted settings. | settings export | `EXPORT` | `settings.exported` | File/text created. |
| `SET-018` | Import settings | Import settings. | settings import | `OPEN_MODAL` | `settings.imported` | Diff shown before apply. |
| `SET-019` | Run app self-test | Run full self-test. | diagnostics endpoint | `ASYNC_JOB` | `diagnostics.self_test_run` | Report appears. |
| `SET-020` | Reset local UI preferences | Reset non-data UI prefs. | settings endpoint | `OPEN_MODAL` | `settings.ui_reset` | Layout resets. |

## Mobile-Specific Controls

| ID | Control | Action | Backend | Profile | Test |
|---|---|---|---|---|---|
| `MOB-001` | Bottom nav Chat | Open Chat. | same as `NAV-001` | `NAVIGATE` | Opens Chat. |
| `MOB-002` | Bottom nav Library | Open Library. | same as `NAV-002` | `NAVIGATE` | Opens Library. |
| `MOB-003` | Bottom nav Workspaces | Open Workspaces. | same as `NAV-003` | `NAVIGATE` | Opens Workspaces. |
| `MOB-004` | Bottom nav Packets | Open Packets. | same as `NAV-004` | `NAVIGATE` | Opens Packets. |
| `MOB-005` | Bottom nav Harnesses | Open Harnesses. | same as `NAV-005` | `NAVIGATE` | Opens Harnesses. |
| `MOB-006` | More menu | Open Insights/Sources/Audit/Settings. | none | `OPEN_MODAL` | Menu opens. |
| `MOB-007` | Sheet drag handle | Close or resize sheet. | none | local | Drag works without data loss. |
| `MOB-008` | Mobile approve | Approve blocked action from notification/sheet. | approval endpoint | `SUBMIT_FORM` | Approval works. |
| `MOB-009` | Mobile deny | Deny blocked action. | approval endpoint | `SUBMIT_FORM` | Denial works. |
| `MOB-010` | Mobile stop run | Stop run from run sheet. | run endpoint | `DESTRUCTIVE` | Stop requires confirmation. |
| `MOB-011` | Mobile search button | Open global search. | same as `GSRCH-001` | `OPEN_MODAL` | Search opens. |
| `MOB-012` | Mobile quick compose | Open chat composer. | chat endpoint on send | local | Composer opens. |

## Error And Empty States

| ID | State | Visible Action | Backend | Expected Result |
|---|---|---|---|---|
| `ERR-001` | Alexandria service offline | Retry health check | `GET /health` | Reconnect or show diagnostics. |
| `ERR-002` | Service offline | Open diagnostics | `GET /hooks` if possible | Diagnostics opens. |
| `ERR-003` | No memories | Add source | none | Source dialog opens. |
| `ERR-004` | No memories | Create memory | none | New memory form opens. |
| `ERR-005` | Search zero results | Clear filters | none | Results reset. |
| `ERR-006` | Search zero results | Search all workspaces | `GET /search` | Scope expands. |
| `ERR-007` | Packet abstains | Show proof | `GET /proof/{route_id}` | Abstention reason visible. |
| `ERR-008` | Packet too large | Lower budget/recompile | `POST /packet` | Smaller packet. |
| `ERR-009` | Private memory excluded | Open access controls | memory access endpoint | User can grant or leave excluded. |
| `ERR-010` | Harness offline | Refresh harness | harness refresh | Status updates. |
| `ERR-011` | Harness offline | Open setup instructions | local docs | Instructions visible. |
| `ERR-012` | ChatGPT injection unavailable | Copy draft | local | Clipboard fallback works. |
| `ERR-013` | Source indexing failed | View source diagnostics | diagnostics endpoint | Error details visible. |
| `ERR-014` | Forget failed | Retry forget | `POST /forget` | Retries same ids. |
| `ERR-015` | Permission denied | Request access change | access endpoint | Access modal opens. |
| `ERR-016` | Conflict detected | Open conflicts | proof/conflict endpoint | Conflict list visible. |
| `ERR-017` | Stale memory warning | Open stale memory | memory endpoint | Memory opens. |
| `ERR-018` | Run loop cap reached | Open run summary | run endpoint | Summary explains cap. |
| `ERR-019` | Agent requests forbidden action | Deny or edit plan | approval/run endpoint | Action not executed. |
| `ERR-020` | Source file missing | Locate source | source endpoint | Source repair flow opens. |
| `ERR-021` | Proof unavailable | Show packet only and diagnostic | proof endpoint | Clear error shown. |
| `ERR-022` | Duplicate memory detected | Open duplicates | duplicate endpoint | Merge/reject options visible. |

## Required Keyboard Shortcuts

| Shortcut | Action |
|---|---|
| Ctrl+K | Command palette |
| Ctrl+F | Search within current surface |
| Ctrl+Shift+F | Advanced filters on searchable surfaces |
| Ctrl+Enter | Send chat message or compile packet depending on focus |
| Escape | Close topmost modal/drawer or cancel streaming response in Chat |
| Alt+H | Go to Chat home |
| Ctrl+Shift+H | Open chat history |
| Ctrl+Shift+D | Open diagnostics |
| Ctrl+Shift+N | Open notifications |
| Ctrl+, | Settings |
| Up on empty composer | Previous prompt |
| Delete on focused removable chip | Remove chip |

Keyboard acceptance:

- every modal traps focus;
- every icon button has accessible label;
- Escape closes overlays without losing saved data;
- focus returns to invoking control;
- destructive confirm button is not focused by default.

## Required Audit Event Names

| Event | When |
|---|---|
| `chat.created` | new chat |
| `chat.message_sent` | user sends message |
| `chat.workspace_changed` | chat workspace changes |
| `memory.draft_created` | draft proposed |
| `memory.approved_active` | draft approved active |
| `memory.approved_private` | draft approved private |
| `memory.updated` | memory edited |
| `memory.visibility_changed` | Library visibility changes |
| `memory.agent_readable_changed` | agent access changes |
| `memory.external_ai_changed` | external access changes |
| `memory.forgotten` | memory content forgotten |
| `memory.bulk_forgotten` | bulk forget |
| `workspace.created` | workspace created |
| `workspace.access_defaults_changed` | workspace defaults changed |
| `source.connected` | source connected |
| `source.scan_started` | source scan started |
| `source.rules_changed` | source import rules changed |
| `packet.compiled` | packet compiled |
| `packet.recompiled` | packet recompiled |
| `packet.exported` | packet exported |
| `handoff.created` | external handoff created |
| `handoff.opened` | external draft opened |
| `harness.created` | harness created |
| `harness.disabled` | harness disabled |
| `run.launched` | agent run launched |
| `run.stop_requested` | run stop requested |
| `run.context_attached` | context attached to run |
| `approval.approved` | approval granted |
| `approval.denied` | approval denied |
| `insight.saved` | insight saved |
| `insight.dismissed` | insight dismissed |
| `settings.*` | any settings change |

## Minimal End-To-End Button Tests

These tests must be runnable manually before a prototype is called usable.

| Test | Required Controls |
|---|---|
| Open app and diagnose service | `GLOB-003`, `DIAG-001`, `DIAG-004` |
| Search and inspect memory | `NAV-002`, `LIB-001`, `LIB-032`, `MEM-004`, `MACL-003` |
| Hide memory from agents and verify packet exclusion | `MACL-003`, `PKT-014`, `PKT-032`, `PROOF-004` |
| Forget one memory | `MEM-020`, `FORG-005`, `FORG-006`, `AUD-005` |
| Create workspace and assign memory | `WS-001`, `WS-026`, `LIB-044`, `WS-041` |
| Compile packet and inspect proof | `PKT-002`, `PKT-014`, `PKT-040`, `PROOF-001` |
| Prepare ChatGPT draft without auto-send | `PKT-039`, `HDOFF-002`, `HDOFF-004` or `HDOFF-005` |
| Launch Qwen/OpenCode PR SWOT plan | `CHAT-028`, `RUN-003`, `RUN-004`, `RUN-006`, `RUN-017` |
| Launch bounded security helper loop | `RUN-008`, `RUN-011`, `RUN-012`, `RUN-014`, `RUN-017`, `RUN-046` |
| Visualize workspace memories as graph | `VIS-001`, `VIS-002`, `VIS-005`, `VIS-011`, `VIS-018` |
| Compare two context packets | `VIS-050`, `VIS-051`, `VIS-052`, `VIS-053`, `VIS-058` |
| Review insight | `INS-001`, `INS-005`, `INS-002` or `INS-003` |
| Search chat history and open packet used | `CHIST-001`, `CHIST-007`, `CHIST-013`, `PKT-061` |
| Mobile approval | `MOB-008`, `NTF-004`, `RUN-051` |

## Ship Blockers

The prototype is blocked if any of these are true:

- a visible button only shows a fake toast;
- a destructive action lacks confirmation;
- a memory can enter a packet without visible access policy;
- ChatGPT handoff sends automatically;
- run launch hides write/shell/network permissions;
- packet proof is missing or inaccessible;
- private memory appears in an external target packet;
- forget leaves searchable text or embeddings behind;
- chat history disappears after refresh when history is enabled;
- workspace creation does not persist;
- harness stop is unavailable for a running job;
- keyboard focus is lost in modal/drawer flows;
- mobile hides approval or access controls.

## One-Line Rule For Future Additions

Every new control must add a row to this document before it is implemented.
