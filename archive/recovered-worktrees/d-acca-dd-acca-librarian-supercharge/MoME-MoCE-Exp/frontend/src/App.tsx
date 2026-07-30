import { useMemo, useState } from "react";
import type { ReactElement, ReactNode } from "react";
import {
  insights,
  memoryRecords,
  workspaces,
  type InsightRecord,
  type MemoryRecord,
  type MemoryState,
  type WorkspaceShelf,
} from "./data/alexandriaUiMocks";
import { DEFAULT_COMMAND, useAlexandriaHooks } from "./hooks/useAlexandriaHooks";

type Section = "Chat" | "Workspaces" | "Memory" | "Insights";
type MemoryFilter = "all" | MemoryState;

const navItems: Array<{ label: Section; Icon: IconComponent }> = [
  { label: "Chat", Icon: ChatIcon },
  { label: "Workspaces", Icon: WorkspacesIcon },
  { label: "Memory", Icon: MemoryIcon },
  { label: "Insights", Icon: InsightsIcon },
];

const commandHints = [
  "Find context for the Alexandria frontend review",
  "Prepare a PR review packet for Signal / PR Review",
  "Show agent-readable memories about IVY hot-session reuse",
];

const memoryFilters: Array<{ label: string; value: MemoryFilter }> = [
  { label: "All", value: "all" },
  { label: "Agent-readable", value: "agent-readable" },
  { label: "Private", value: "private" },
  { label: "Draft", value: "draft" },
  { label: "Forgotten", value: "forgotten" },
];

export default function App() {
  const alexandria = useAlexandriaHooks();
  const [activeSection, setActiveSection] = useState<Section>("Chat");
  const [workspaceQuery, setWorkspaceQuery] = useState("");
  const [memoryQuery, setMemoryQuery] = useState("");
  const [insightQuery, setInsightQuery] = useState("");
  const [openedWorkspaceId, setOpenedWorkspaceId] = useState<string | null>(null);
  const [openedMemoryId, setOpenedMemoryId] = useState<string | null>(null);
  const [openedInsightId, setOpenedInsightId] = useState<string | null>(null);
  const [memoryFilter, setMemoryFilter] = useState<MemoryFilter>("all");
  const [composerTouched, setComposerTouched] = useState(false);

  const liveMemoryCount = alexandria.data.memoryOverview.total || workspaces[0].memoryCount;
  const serviceIsOnline = alexandria.data.connection === "online";
  const composerQuery = !composerTouched && alexandria.query === DEFAULT_COMMAND ? "" : alexandria.query;

  const filteredWorkspaces = useMemo(
    () =>
      filterByText(
        workspaces,
        workspaceQuery,
        (workspace) =>
          `${workspace.name} ${workspace.description} ${workspace.currentFocus} ${workspace.useWhen} ${workspace.tools.join(" ")}`,
      ),
    [workspaceQuery],
  );

  const filteredMemories = useMemo(() => {
    const byState = memoryFilter === "all" ? memoryRecords : memoryRecords.filter((record) => record.state === memoryFilter);
    return filterByText(
      byState,
      memoryQuery,
      (record) => `${record.title} ${record.excerpt} ${record.workspace} ${record.source} ${record.state} ${record.visibility}`,
    );
  }, [memoryFilter, memoryQuery]);

  const filteredInsights = useMemo(
    () =>
      filterByText(
        insights,
        insightQuery,
        (insight) => `${insight.claim} ${insight.workspace} ${insight.severity} ${insight.status} ${insight.nextStep}`,
      ),
    [insightQuery],
  );

  function setComposer(nextQuery: string) {
    setComposerTouched(true);
    alexandria.setQuery(nextQuery);
  }

  function draftCommand(prompt: string) {
    setComposer(prompt);
    setActiveSection("Chat");
  }

  return (
    <AppShell
      activeSection={activeSection}
      memoryCount={liveMemoryCount}
      serviceIsOnline={serviceIsOnline}
      onNavigate={setActiveSection}
    >
      {activeSection === "Chat" ? (
        <ChatHome
          query={composerQuery}
          setQuery={setComposer}
          onSubmit={(nextQuery) => {
            setComposerTouched(true);
            alexandria.runPacket(nextQuery);
          }}
          isRunning={alexandria.isRunning}
          onHint={setComposer}
        />
      ) : null}

      {activeSection === "Workspaces" ? (
        <WorkspacesScreen
          query={workspaceQuery}
          setQuery={setWorkspaceQuery}
          workspaces={filteredWorkspaces}
          openedWorkspaceId={openedWorkspaceId}
          onToggleWorkspace={(workspaceId) => setOpenedWorkspaceId((current) => (current === workspaceId ? null : workspaceId))}
        />
      ) : null}

      {activeSection === "Memory" ? (
        <MemoryScreen
          query={memoryQuery}
          setQuery={setMemoryQuery}
          records={filteredMemories}
          openedMemoryId={openedMemoryId}
          onToggleMemory={(memoryId) => setOpenedMemoryId((current) => (current === memoryId ? null : memoryId))}
          liveCount={liveMemoryCount}
          filter={memoryFilter}
          setFilter={setMemoryFilter}
        />
      ) : null}

      {activeSection === "Insights" ? (
        <InsightsScreen
          query={insightQuery}
          setQuery={setInsightQuery}
          insights={filteredInsights}
          openedInsightId={openedInsightId}
          onToggleInsight={(insightId) => setOpenedInsightId((current) => (current === insightId ? null : insightId))}
          onDraftCommand={draftCommand}
        />
      ) : null}
    </AppShell>
  );
}

function AppShell({
  activeSection,
  memoryCount,
  serviceIsOnline,
  onNavigate,
  children,
}: {
  activeSection: Section;
  memoryCount: number;
  serviceIsOnline: boolean;
  onNavigate: (section: Section) => void;
  children: ReactNode;
}) {
  return (
    <div className="alx-app">
      <div className="ambient-map" aria-hidden="true" />
      <Sidebar activeSection={activeSection} onNavigate={onNavigate} />
      <StatusPill memoryCount={memoryCount} serviceIsOnline={serviceIsOnline} />
      <main className="alx-main" aria-label={`${activeSection} surface`}>
        {children}
      </main>
    </div>
  );
}

function Sidebar({ activeSection, onNavigate }: { activeSection: Section; onNavigate: (section: Section) => void }) {
  return (
    <aside className="sidebar" aria-label="Primary navigation">
      <div className="brand-lockup">
        <img src="/assets/alexandria/svg/alexandria-app-icon.svg" alt="" className="brand-mark" />
        <img src="/assets/alexandria/svg/alexandria-wordmark-dark.svg" alt="Alexandria" className="brand-word" />
      </div>

      <nav className="nav-list" aria-label="Sections">
        {navItems.map(({ label, Icon }) => (
          <button
            key={label}
            className={`nav-item ${activeSection === label ? "active" : ""}`}
            type="button"
            aria-current={activeSection === label ? "page" : undefined}
            onClick={() => onNavigate(label)}
          >
            <Icon />
            <span>{label}</span>
          </button>
        ))}
      </nav>

      <div className="sidebar-bottom compact">
        <button className="avatar-button" type="button" aria-label="Account menu" disabled title="Account menu is not wired in this local prototype.">
          A
        </button>
      </div>
    </aside>
  );
}

function StatusPill({ memoryCount, serviceIsOnline }: { memoryCount: number; serviceIsOnline: boolean }) {
  return (
    <button className="memory-status" type="button" disabled title="Local context index status.">
      <MemoryIcon />
      <span>{serviceIsOnline ? "Index" : "Offline"}</span>
      <strong>{memoryCount.toLocaleString()}</strong>
    </button>
  );
}

function ChatHome({
  query,
  setQuery,
  onSubmit,
  isRunning,
  onHint,
}: {
  query: string;
  setQuery: (query: string) => void;
  onSubmit: (query?: string) => void;
  isRunning: boolean;
  onHint: (query: string) => void;
}) {
  return (
    <section className="chat-home command-home" aria-labelledby="chat-title">
      <div className="command-copy">
        <p className="overline">Alexandria</p>
        <h1 id="chat-title">Ask, search, route.</h1>
        <p>Start with a command or use a recent intent.</p>
      </div>
      <Composer query={query} setQuery={setQuery} onSubmit={onSubmit} isRunning={isRunning} />
      <div className="command-hints" aria-label="Useful starting points">
        {commandHints.map((hint) => (
          <button key={hint} type="button" onClick={() => onHint(hint)}>
            {hint}
          </button>
        ))}
      </div>
      {isRunning ? <p className="route-line">Building packet...</p> : null}
    </section>
  );
}

function Composer({
  query,
  setQuery,
  onSubmit,
  isRunning,
}: {
  query: string;
  setQuery: (query: string) => void;
  onSubmit: (query?: string) => void;
  isRunning: boolean;
}) {
  return (
    <form
      className="composer"
      onSubmit={(event) => {
        event.preventDefault();
        onSubmit(query);
      }}
    >
      <label className="sr-only" htmlFor="alx-query">
        Ask anything or search your memory
      </label>
      <textarea
        id="alx-query"
        value={query}
        onChange={(event) => setQuery(event.target.value)}
        placeholder="Ask anything or search your memory..."
        autoComplete="off"
        wrap="soft"
        rows={2}
      />
      <div className="composer-bottom">
        <button className="add-context" type="button" disabled title="File/context attachment is intentionally disabled until the source flow is wired.">
          <PlusIcon />
          <span>Add context</span>
        </button>
        <button className="send-button" type="submit" aria-label="Build packet" disabled={isRunning || !query.trim()}>
          {isRunning ? <SpinnerIcon /> : <ArrowUpIcon />}
        </button>
      </div>
    </form>
  );
}

function WorkspacesScreen({
  query,
  setQuery,
  workspaces,
  openedWorkspaceId,
  onToggleWorkspace,
}: {
  query: string;
  setQuery: (query: string) => void;
  workspaces: WorkspaceShelf[];
  openedWorkspaceId: string | null;
  onToggleWorkspace: (workspaceId: string) => void;
}) {
  return (
    <ScreenFrame title="Workspaces" subtitle="Project shelves for context, handoffs, rules, and agent runs.">
      <SurfacePanel>
        <div className="panel-toolbar">
          <SearchField value={query} onChange={setQuery} placeholder="Search workspaces..." />
          <button className="subtle-action" type="button" disabled title="Workspace creation is disabled until workspace persistence is wired.">
            <PlusIcon />
            Create
          </button>
        </div>
        <WorkspaceList workspaces={workspaces} openedWorkspaceId={openedWorkspaceId} onToggleWorkspace={onToggleWorkspace} />
      </SurfacePanel>
    </ScreenFrame>
  );
}

function WorkspaceList({
  workspaces,
  openedWorkspaceId,
  onToggleWorkspace,
}: {
  workspaces: WorkspaceShelf[];
  openedWorkspaceId: string | null;
  onToggleWorkspace: (workspaceId: string) => void;
}) {
  if (!workspaces.length) {
    return <EmptyState title="No shelves match" detail="Clear the search to return to the archive." />;
  }
  return (
    <div className="workspace-list">
      {workspaces.map((workspace) => (
        <WorkspaceRow
          key={workspace.id}
          workspace={workspace}
          open={workspace.id === openedWorkspaceId}
          onToggle={() => onToggleWorkspace(workspace.id)}
        />
      ))}
    </div>
  );
}

function WorkspaceRow({ workspace, open, onToggle }: { workspace: WorkspaceShelf; open: boolean; onToggle: () => void }) {
  return (
    <article className={`workspace-row ${open ? "selected" : ""}`}>
      <button className="workspace-main" type="button" onClick={onToggle} aria-expanded={open}>
        <span>
          <strong>{workspace.name}</strong>
          <em>{workspace.description}</em>
        </span>
        <span>
          <small>Current work</small>
          {workspace.currentFocus}
        </span>
        <span>
          <small>Last used</small>
          {workspace.lastUsed}
        </span>
        <span className={`state-text ${workspace.status || "quiet"}`}>{workspace.status === "needs-review" ? "Review" : "Ready"}</span>
      </button>
      {open ? (
        <div className="workspace-detail-row">
          <div>
            <small>Use when</small>
            <p>{workspace.useWhen}</p>
          </div>
          <div>
            <small>Connected tools</small>
            <p>{workspace.tools.join(", ")}</p>
          </div>
          <div>
            <small>Next useful action</small>
            <p>{workspace.nextAction}</p>
          </div>
          {workspace.risk ? (
            <div>
              <small>Watch</small>
              <p>{workspace.risk}</p>
            </div>
          ) : null}
        </div>
      ) : null}
    </article>
  );
}

function MemoryScreen({
  query,
  setQuery,
  records,
  openedMemoryId,
  onToggleMemory,
  liveCount,
  filter,
  setFilter,
}: {
  query: string;
  setQuery: (query: string) => void;
  records: MemoryRecord[];
  openedMemoryId: string | null;
  onToggleMemory: (memoryId: string) => void;
  liveCount: number;
  filter: MemoryFilter;
  setFilter: (filter: MemoryFilter) => void;
}) {
  return (
    <ScreenFrame title="Memory" subtitle="Search first. Then decide what agents may read, keep private, or forget.">
      <SurfacePanel>
        <div className="panel-toolbar memory-toolbar">
          <SearchField value={query} onChange={setQuery} placeholder="Search memory..." />
          <span className="readout">Local index: {liveCount.toLocaleString()}</span>
        </div>
        <div className="filter-row" aria-label="Memory filters">
          {memoryFilters.map((item) => (
            <button key={item.value} type="button" className={filter === item.value ? "active" : ""} onClick={() => setFilter(item.value)}>
              {item.label}
            </button>
          ))}
        </div>
        <div className="memory-list">
          {records.length ? (
            records.map((record) => (
              <MemoryRow
                key={record.id}
                record={record}
                open={record.id === openedMemoryId}
                onToggle={() => onToggleMemory(record.id)}
              />
            ))
          ) : (
            <EmptyState title="No records match" detail="Try a phrase, workspace, source, or access state." />
          )}
        </div>
      </SurfacePanel>
    </ScreenFrame>
  );
}

function MemoryRow({ record, open, onToggle }: { record: MemoryRecord; open: boolean; onToggle: () => void }) {
  return (
    <article className={`memory-row-card ${open ? "selected" : ""}`}>
      <button type="button" onClick={onToggle} aria-expanded={open}>
        <span>
          <strong>{record.title}</strong>
          <em>{record.excerpt}</em>
        </span>
        <span>
          <small>Workspace</small>
          {record.workspace}
        </span>
        <MemoryBadge state={record.state} />
      </button>
      {open ? (
        <div className="memory-detail-row">
          <div>
            <small>Visibility</small>
            <p>{record.visibility}</p>
          </div>
          <div>
            <small>Why kept</small>
            <p>{record.whyKept}</p>
          </div>
          <div>
            <small>Source</small>
            <p>{record.source}</p>
          </div>
          <div className="inline-actions">
            <button type="button" disabled title="Access edits need the metadata backend.">
              Manage access
            </button>
            <button type="button" disabled title="Forget is disabled in this prototype to avoid accidental data loss.">
              Forget
            </button>
          </div>
        </div>
      ) : null}
    </article>
  );
}

function InsightsScreen({
  query,
  setQuery,
  insights,
  openedInsightId,
  onToggleInsight,
  onDraftCommand,
}: {
  query: string;
  setQuery: (query: string) => void;
  insights: InsightRecord[];
  openedInsightId: string | null;
  onToggleInsight: (insightId: string) => void;
  onDraftCommand: (prompt: string) => void;
}) {
  return (
    <ScreenFrame title="Insights" subtitle="A review queue for decisions Alexandria can prepare.">
      <SurfacePanel>
        <div className="panel-toolbar">
          <SearchField value={query} onChange={setQuery} placeholder="Search review items..." />
          <span className="readout">{insights.length} visible</span>
        </div>
        <div className="insight-list">
          {insights.length ? (
            insights.map((insight) => (
              <InsightRow
                key={insight.id}
                insight={insight}
                open={insight.id === openedInsightId}
                onToggle={() => onToggleInsight(insight.id)}
                onDraftCommand={() => onDraftCommand(insight.suggestedPrompt)}
              />
            ))
          ) : (
            <EmptyState title="No review items match" detail="Clear the search to return to all operational findings." />
          )}
        </div>
      </SurfacePanel>
    </ScreenFrame>
  );
}

function InsightRow({
  insight,
  open,
  onToggle,
  onDraftCommand,
}: {
  insight: InsightRecord;
  open: boolean;
  onToggle: () => void;
  onDraftCommand: () => void;
}) {
  return (
    <article className={`insight-row-card ${open ? "selected" : ""}`}>
      <div className="insight-main">
        <span className={`severity ${insight.severity.toLowerCase()}`}>{insight.severity}</span>
        <div>
          <h2>{insight.claim}</h2>
          <p>{insight.nextStep}</p>
          <em>
            {insight.workspace} · {insight.evidenceCount} evidence items · {insight.status}
          </em>
        </div>
        <div className="row-actions">
          <button type="button" onClick={onDraftCommand}>
            Draft command
          </button>
          <button type="button" onClick={onToggle}>
            {open ? "Hide details" : "Details"}
          </button>
        </div>
      </div>
      {open ? (
        <div className="insight-detail-row">
          <small>Why now</small>
          <p>{insight.whyNow}</p>
          <small>Prepared command</small>
          <p>{insight.suggestedPrompt}</p>
        </div>
      ) : null}
    </article>
  );
}

function ScreenFrame({
  title,
  subtitle,
  children,
}: {
  title: string;
  subtitle: string;
  children: ReactNode;
}) {
  return (
    <section className="screen-frame">
      <header className="screen-header">
        <h1>{title}</h1>
        <p>{subtitle}</p>
      </header>
      <div className="screen-grid">{children}</div>
    </section>
  );
}

function SurfacePanel({ children, className = "" }: { children: ReactNode; className?: string }) {
  return <section className={`surface-panel ${className}`}>{children}</section>;
}

function SearchField({ value, onChange, placeholder }: { value: string; onChange: (value: string) => void; placeholder: string }) {
  return (
    <label className="search-field">
      <SearchIcon />
      <span className="sr-only">{placeholder}</span>
      <input value={value} onChange={(event) => onChange(event.target.value)} placeholder={placeholder} />
    </label>
  );
}

function EmptyState({ title, detail }: { title: string; detail: string }) {
  return (
    <div className="empty-state">
      <h2>{title}</h2>
      <p>{detail}</p>
    </div>
  );
}

function MemoryBadge({ state }: { state: MemoryState }) {
  return <span className={`memory-badge ${state}`}>{state}</span>;
}

function filterByText<T>(items: T[], query: string, pick: (item: T) => string) {
  const normalized = query.trim().toLowerCase();
  if (!normalized) {
    return items;
  }
  return items.filter((item) => pick(item).toLowerCase().includes(normalized));
}

type IconComponent = () => ReactElement;

function ChatIcon() {
  return (
    <svg viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <path d="M5 7.1A4.1 4.1 0 0 1 9.1 3h5.8A4.1 4.1 0 0 1 19 7.1v3.5a4.1 4.1 0 0 1-4.1 4.1H10l-5 4v-4.2A4.1 4.1 0 0 1 3 10.6V7.1Z" />
    </svg>
  );
}

function WorkspacesIcon() {
  return (
    <svg viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <path d="M3.5 7.6A2.6 2.6 0 0 1 6.1 5H10l2 2h5.9a2.6 2.6 0 0 1 2.6 2.6v6.8a2.6 2.6 0 0 1-2.6 2.6H6.1a2.6 2.6 0 0 1-2.6-2.6V7.6Z" />
    </svg>
  );
}

function MemoryIcon() {
  return (
    <svg viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <circle cx="12" cy="12" r="2" />
      <circle cx="5.2" cy="8" r="1.3" />
      <circle cx="18.8" cy="8" r="1.3" />
      <circle cx="6.4" cy="17" r="1.3" />
      <circle cx="17.6" cy="17" r="1.3" />
      <path d="M7 8.7 10.4 11M13.6 11 17 8.7M10.5 13.1 7.8 16M13.5 13.1 16.2 16" />
    </svg>
  );
}

function InsightsIcon() {
  return (
    <svg viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <path d="M5 19v-7M12 19V5M19 19v-9" />
    </svg>
  );
}

function PlusIcon() {
  return (
    <svg viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <path d="M12 5v14M5 12h14" />
    </svg>
  );
}

function ArrowUpIcon() {
  return (
    <svg viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <path d="M12 19V5M5.8 11.2 12 5l6.2 6.2" />
    </svg>
  );
}

function SearchIcon() {
  return (
    <svg viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <path d="m20 20-4.4-4.4M17.4 10.8a6.6 6.6 0 1 1-13.2 0 6.6 6.6 0 0 1 13.2 0Z" />
    </svg>
  );
}

function SpinnerIcon() {
  return (
    <svg viewBox="0 0 24 24" fill="none" aria-hidden="true" className="spin">
      <path d="M12 3a9 9 0 1 1-8.5 6" />
    </svg>
  );
}
