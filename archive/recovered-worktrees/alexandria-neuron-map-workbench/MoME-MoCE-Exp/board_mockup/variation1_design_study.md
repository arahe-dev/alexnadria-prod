# Alexandria Design Study & Surface Brand Kit

## Product Identity

Alexandria is not a dashboard. It is not a SaaS admin panel. It is not a developer IDE.

Alexandria is a **memory observatory** — a spatial desk where human operators and AI agents collaboratively inspect, admit, route, and preserve context. It sits at the intersection of scholarship (provenance, evidence, authority) and precision engineering (admission gates, route proofs, evals).

The design must communicate: **trustworthy intelligence, spatial memory, scholarly precision, calm authority.**

---

## Core Metaphors

| Metaphor | How it manifests |
|---|---|
| **Ancient library / manuscript room** | Serif typography for authority; warm paper surfaces; subtle grain; card-as-slip architecture |
| **Observatory / control room** | Dark default; focused pools of light; data-forward; instrument-like precision |
| **Cartographer's desk** | Spatial canvas; nodes as landmarks; edges as routes; progressive disclosure as zoom |
| **Evidence locker / dossier** | Inspector panel as case file; provenance blocks; stamps (authority, staleness); chain of custody |

---

## Color System

### Dark Mode (Default)

The dark mode is not "dark gray web app." It is **inkwell + warm lamplight**.

| Token | Hex | Usage |
|---|---|---|
| `--ink` | `#0b0f19` | Primary canvas / deepest background. Near-black with subtle blue warmth. |
| `--ink-light` | `#131a2a` | Panels, rails, cards in dark contexts. |
| `--ink-elevated` | `#1a2236` | Hover states, secondary surfaces. |
| `--parchment` | `#e8e0d4` | Primary text. Warm off-white, not sterile #fff. |
| `--parchment-dim` | `#a89f91` | Secondary text, metadata. |
| `--parchment-faint` | `#6b6560` | Tertiary, disabled, borders. |
| `--alexandria-blue` | `#5b8ec7` | Primary accent. Muted scholarly blue. Not corporate bright. |
| `--alexandria-blue-glow` | `rgba(91,142,199,0.15)` | Selection halos, active states. |
| `--gold` | `#c9a45c` | High-authority indicators, stamps, important badges. Antiqued, not shiny. |
| `--gold-soft` | `rgba(201,164,92,0.12)` | Gold backgrounds. |
| `--seal-green` | `#6b9e7c` | Current / valid / admitted evidence. Like a wax seal. |
| `--seal-amber` | `#b8933f` | Stale / warning / pending review. |
| `--seal-crimson` | `#a64e5a` | Conflict / rejected / dangerous. |
| `--route-cyan` | `#6ba8b0` | Route proofs, agent traces, system paths. |

### Light Mode (Secondary)

Not just an inversion. Light mode is **reading room / manuscript table**.

| Token | Hex | Usage |
|---|---|---|
| `--paper` | `#f5f0e8` | Primary background. Warm cream. |
| `--paper-shadow` | `#eae4d9` | Panels, rails. |
| `--ink-dark` | `#1e2330` | Primary text. Deep navy-black. |
| `--ink-body` | `#3a4050` | Secondary text. |
| `--ink-muted` | `#7a7d8a` | Tertiary. |

---

## Typography

| Role | Font | Weight | Notes |
|---|---|---|---|
| **Display / Board titles** | Cormorant Garamond | 500–600 | Evokes manuscripts, library signage. Slightly larger tracking. |
| **UI / Labels / Buttons** | Inter | 400–500 | Clean, precise, scholarly sans. |
| **Data / IDs / Code** | JetBrains Mono | 400 | Route IDs, memory IDs, provenance fields. |
| **Body / Evidence text** | Inter | 400–450 | Slightly looser line-height (1.6) for reading. |

Scale:
- Board title: 18px Cormorant, weight 500, letter-spacing 0.01em
- Card title: 13px Inter, weight 500
- Card gist: 12px Inter, weight 400, `--parchment-dim`
- Inspector heading: 16px Cormorant, weight 500
- Inspector body: 12px Inter, 1.55 line-height
- Meta / chips: 10px Inter, weight 500, uppercase, 0.06em tracking
- Route / agent IDs: 11px JetBrains Mono

---

## Shape & Elevation

- **Cards**: `border-radius: 10px` — not too round, not sharp. Like a playing card or index slip.
- **Shadows**: Single-source, soft. `0 8px 24px rgba(0,0,0,0.35)` in dark. `0 4px 16px rgba(0,0,0,0.08)` in light. Shadows are **color-temperatured** — warm in light mode, cool in dark mode.
- **Borders**: `1px solid rgba(255,255,255,0.06)` in dark. Barely visible structural lines, not heavy chrome.
- **Selection**: 2px solid `--alexandria-blue` + outer glow `--alexandria-blue-glow` 0 0 0 4px. Like a lens focusing.
- **Clusters/Areas**: Dashed border `rgba(255,255,255,0.08)`, rounded 16px, no fill or `rgba(91,142,199,0.03)` fill. Like a penciled boundary on a map.

---

## Texture & Surface

- **Grain overlay**: A 3% opacity noise texture on the canvas background. Prevents flat digital sterility. Evolves with zoom level.
- **Paper edge on cards**: Subtle top-edge highlight `rgba(255,255,255,0.04)` in dark mode. Suggests physical thickness.
- **Inspector panel**: Slight inward shadow at top edge, like a recessed desk drawer.

---

## Animation Language

- **Speed**: Slow, weighty. 0.3s for state changes. No 0.1s snap. Things have mass.
- **Easing**: `cubic-bezier(0.25, 0.1, 0.25, 1.0)` — gentle deceleration. Not bouncy.
- **Card lift on hover**: translateY(-2px) + shadow expansion. Like picking up a slip.
- **Selection**: Glow fades in 0.25s. Not an instant border switch.
- **Drawer**: Eases up like a physical drawer, not a web accordion.
- **Canvas pan/zoom**: 60fps, no jank. But UI chrome (toolbar, inspector) should feel anchored while canvas moves.

---

## Component Specifics

### Top Bar
- Background: `--ink` with 0.5px bottom border `rgba(255,255,255,0.06)`.
- Logo: Abstracted column/pillar mark (suggesting library architecture), not a generic circle.
- Board name in Cormorant, weight 500, `--parchment`.
- Zoom/detail controls as instrument dials — minimal, no heavy borders.

### Left Rail
- Background: `--ink-light` with right border `rgba(255,255,255,0.04)`.
- Section headers: 9px Inter, uppercase, `--parchment-faint`, 0.08em tracking.
- Active item: left 3px `--alexandria-blue` accent bar + `--ink-elevated` background. Not a full background color change.
- Badges: Pill shape, `--gold` for warnings, `--seal-green` for inbox, `--seal-crimson` for proposals.

### Canvas
- Background: `--ink` with grain. Feels like a dark desk surface.
- Connection lines: `rgba(255,255,255,0.08)` default. `--route-cyan` for system/agent edges. `--gold` for high-authority links. `2px` stroke, slight blur on hover.
- Selection rectangle: Dashed `--alexandria-blue` at 0.6 opacity.

### Cards / Nodes
- Background: `--ink-light`.
- Top border: 1px `rgba(255,255,255,0.08)`.
- Type badge: Small pill, colored by type (memory = `--alexandria-blue`, briefing = `--gold`, risk = `--seal-crimson`, etc.).
- Status dot: Colored wax-seal style (no glow, solid).
- On hover: lift + warm shadow expansion.
- On select: blue ring glow. Card feels "held under the lamp."

### Inspector (Right)
- Background: `--ink-light`.
- Header: Node type pill + actions.
- Provenance block: `--ink-elevated` background, 1px border `rgba(255,255,255,0.05)`, rounded 8px. Like a file folder.
- Text area: `--ink` background, `rgba(255,255,255,0.06)` border. Like reading a document under a lamp.
- Tags: Pill borders, not filled. `1px solid rgba(255,255,255,0.1)`.

### Bottom Drawer
- Handle: subtle grip texture (3 dots or bar).
- Open state: `--ink-light` panel sliding up over canvas.
- Patch cards: `--ink-elevated` background. Left 3px border colored by confidence (green = high, amber = medium, red = low).

### Floating Toolbar
- Background: `rgba(19,26,42,0.85)` + `backdrop-filter: blur(20px)`.
- Border: `1px solid rgba(255,255,255,0.08)`.
- Active tool: `--alexandria-blue-glow` background, `--alexandria-blue` icon.
- Icons: Thin stroke, 1.5px weight. Not filled emoji. Use SVG or lightweight icon font.

---

## Iconography

Replace emoji with minimal line icons:
- Select: Crosshair/target
- Hand/Pan: Open hand
- Add: Plus
- Connect: Arrow between nodes
- Area: Dashed rectangle
- Summarize: Folded document
- Agent: Circuit/node pattern
- Pin: Pushpin
- Eye: Visibility

Style: 1.5px stroke, 20px viewBox, no fill, rounded caps.

---

## Mode Transitions

Dark mode is default. Light mode is a toggle in top bar (sun/moon icon).
Transition: 0.4s ease on all color properties. Not instant jarring switch.

---

## Rationale: Why This Direction

**Rejected: Generic Apple minimalism.**
Apple minimalism works for consumer products. Alexandria is a professional instrument for context admission. It needs to feel *weighted*, *trustworthy*, and *spatial*. The user should feel like they are operating something serious, not browsing a lifestyle app.

**Rejected: Developer-dark (neon on black).**
Neon green/pink on pure black screams "hacker terminal." Alexandria is scholarly, not cyberpunk. Colors are warm, muted, and antiqued.

**Rejected: Flat Material Design.**
Shadows have temperature and direction. Cards have physical presence. The canvas is a desk, not a webpage.

**Chosen: Scholarly Observatory.**
Evokes the name (Alexandria = library), the function (observing/routing context), and the user mindset (evaluating evidence, admitting context, preserving provenance). It is calm enough for long sessions, authoritative enough for trust, and spatial enough for the board metaphor.
