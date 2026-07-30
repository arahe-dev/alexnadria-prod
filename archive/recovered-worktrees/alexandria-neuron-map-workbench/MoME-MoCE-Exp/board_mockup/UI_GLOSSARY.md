# Alexandria Board — UI Glossary

## What Each Panel Means

### Canvas (Center)
The spatial workspace. Cards = memories, tasks, decisions, etc. Edges = relationships between them.
- You drag cards around to organize
- Zoom = how much detail you see on each card
- Pan = moving around the desk

---

### Left Rail

**Boards**
- Different workspaces. "Project Context" = this board. You could have "Research Queue", "Agent Runs", etc.
- Think: different desks for different projects

**Views**
- Filters that highlight subsets. "All nodes" = everything. "Project Direction" = only cards in that cluster.
- Think: colored lenses over the same desk

**Inbox** ← *This needs rethinking, see below*
- Incoming raw captures that haven't been organized yet
- Stuff you pasted, dropped, or an agent auto-captured
- NOT email. It's "unprocessed memory" — like an inbox tray on a physical desk
- Currently mocked with 3 items: "DeepSeek review notes", "ChatGPT synthesis", "Codex handoff packet"

**Agent Proposals**
- Changes an AI agent wants to make to the board
- Not applied automatically — you review them first
- Example: "Link PolarKV plan to architecture" — agent found a connection, asks if it should draw an edge

---

### Right Inspector
Shows deep detail when you click ONE card.
- Provenance = where did this memory come from (agent, date, source)
- Tags = searchable categories
- Links = what other cards connect to this one, and how
- Actions = "Summarize this", "Create a task from this", "Propose a link"

---

### Bottom Drawer (Pull up from bottom)

**Pending Proposals**
- Agent suggestions waiting for your approval
- Each has: what the agent wants to do, confidence %, accept/edit/reject buttons
- "Why?" = ask the agent to explain its reasoning
- Like a PR review queue, but for your memory board

**Recent History**
- What you (or an agent) just did
- "You moved Design Packet" — undo / audit trail
- "Accepted patch-4c1d" — you approved an agent change

**Version Diff**
- What would change if you accept a proposal
- Side-by-side: before vs after
- Currently a placeholder — not built in mockup

---

## What Needs Rethinking

### "Inbox" is confusing
Problem: "Inbox" implies email/messages. This is not email.

Better names:
- **Unfiled** — stuff not on the board yet
- **Capture Tray** — raw captures waiting to be organized
- **Ingest Queue** — items waiting to become structured memories
- **Loose Notes** — paper slips not yet sorted

The concept is: stuff comes in (paste, drop, agent auto-save) → lands in tray → you drag it onto the board and classify it.

### Missing: Collapse / Expand
Need a way to collapse the left rail, inspector, and drawer to maximize canvas.
- Rail collapse: icon-only mode
- Inspector collapse: slide away button
- Drawer: already collapses to handle-only

---

## Mental Model

Think of it like a physical researcher’s desk:
- **Canvas** = the desk surface where you lay out index cards
- **Left rail** = filing cabinet drawers (boards) and trays (capture tray)
- **Inspector** = the magnifying glass / dossier you pull out when examining one card closely
- **Drawer** = the "pending actions" tray where your research assistant (agent) leaves suggestions
- **Toolbar** = the pencil, ruler, string, stapler you use to manipulate cards
