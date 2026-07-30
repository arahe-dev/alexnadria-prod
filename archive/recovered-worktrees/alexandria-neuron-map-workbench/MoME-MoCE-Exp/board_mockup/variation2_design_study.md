# Alexandria Board — Variation 2: Editorial Warmth

## Source of Truth: Official Brand Kit

**Colors from assets/alexandria/brand-kit:**
| Name | Hex | Role |
|---|---|---|
| Ink Black | `#121214` | Primary text, dark chrome, wordmark |
| Warm Ivory | `#F6F4EF` | Primary canvas, paper surface |
| Fingerprint Amber | `#C98A2E` | Accent, selection, provenance, authority |
| Mist Gray | `#D8D4CC` | Borders, dividers, secondary surfaces |
| Graphite | `#2A2A2F` | Dark panels, toolbars, elevated dark |

**Typography:**
- Display / Editorial: Source Serif 4 (replaces Cormorant — the wordmark is a custom serif, Source Serif 4 is the closest available)
- UI / Body: Inter
- Data / IDs: JetBrains Mono

**Shape language:**
- Pill buttons (from dashboard header example)
- Squircle app icon — super-rounded, friendly but authoritative
- Clean dividers, not heavy borders

## Design Direction

**Metaphor: Editor's light table.**
Not a dark observatory, not a SaaS dashboard. A warm-lit desk where an editor sorts, connects, and curates evidence. The warm ivory is the desk surface. Cards are paper slips. The amber is the warm lamp highlighting what matters.

**Mood:**
- Warm, not cold
- Editorial, not corporate
- Calm authority, not sterile minimalism
- Paper and light, not glass and neon

## Surface Architecture

### Canvas (the desk)
- Background: `#F6F4EF` warm ivory
- Subtle warm grain texture at 2% opacity
- No dark fill — the entire workspace is bright and open

### Cards (paper slips)
- Background: `#FFFFFF` pure white (not off-white — contrast against ivory desk)
- Border: `1px solid #EAE7E1` (slightly warmer than mist gray)
- Border-radius: 12px (pill-ish, like the brand buttons)
- Shadow: warm, soft `0 4px 20px rgba(18,18,20,0.06)` — barely there
- Top-edge: no artificial highlight — clean paper edge
- Hover: subtle lift `translateY(-1px)` + shadow deepens slightly
- Selection: 2px solid `#C98A2E` amber ring, no glow — warm and precise

### Chrome / Rails / Inspector
- Left rail: `#F6F4EF` (blends with canvas) with `#D8D4CC` right border
- Inspector: `#FFFFFF` white panel, `#D8D4CC` left border
- Top bar: `#FFFFFF` with `#EAE7E1` bottom border
- Dark accents (toolbar, drawer handle): `#2A2A2F` graphite

### Typography
- Board title: Source Serif 4, 17px, weight 500, ink black
- Card title: Inter, 13px, weight 500, ink black
- Card gist: Inter, 12px, weight 400, `#6E6B67` (warm gray)
- Inspector heading: Source Serif 4, 18px, weight 500
- Meta / chips: Inter, 10px, uppercase, `#8A8680`
- IDs / provenance: JetBrains Mono, 10px, `#8A8680`

### Color Usage
- **Ink Black** `#121214`: All primary text, dark toolbar, app chrome
- **Amber** `#C98A2E`: Selection rings, active rail items, confidence badges, authority stamps, route lines
- **Mist Gray** `#D8D4CC`: All borders, dividers, inactive states
- **Graphite** `#2A2A2F`: Floating toolbar background, dark drawer, dark mode toggle area
- **Warm Ivory** `#F6F4EF`: Canvas, rail background, empty states

### Status Colors (re-tinted from brand)
- Current/Admitted: `#4A7C59` (muted forest green, not bright green)
- Stale/Warning: `#B8860B` (dark goldenrod, warmer than amber)
- Conflict/Rejected: `#8B4513` (sienna, warmer than crimson)
- Route/System: `#5A7A8A` (slate, cooler accent for system edges)

### Connection Lines
- Default: `#D8D4CC` mist gray
- Strong/Authority: `#C98A2E` amber
- System/Route: `#5A7A8A` slate
- Warning: `#B8860B` dark goldenrod
- Rejected: `#8B4513` sienna

### Component Specifics

**Top Bar:**
- White background, warm bottom border
- Logo: "A" in Source Serif 4 with amber fingerprint dot, or use the actual SVG wordmark
- Board name in Source Serif 4, weight 500
- Pill-shaped active buttons (like dashboard header example)
- Zoom slider with amber accent

**Left Rail:**
- Warm ivory background, blends into canvas
- Active item: amber left bar + subtle warm highlight, not full background change
- Badges: amber circle for warnings, forest green for current

**Cards:**
- White on ivory — clean paper contrast
- Type badges: pill-shaped, colored by type
  - memory: `#121214` ink with white text
  - briefing: `#C98A2E` amber with white text
  - risk: `#8B4513` sienna
  - task: `#B8860B` dark goldenrod
  - summary: `#4A7C59` forest green
- Status dot: wax seal style, solid color

**Inspector:**
- White panel, clean left border
- Provenance block: `#F6F4EF` warm ivory background, `#D8D4CC` border
- Like a file folder on the desk
- Tags: pill outlines in mist gray, not filled

**Floating Toolbar:**
- `#2A2A2F` graphite background
- Blur backdrop
- Amber active state
- White/ivory icons

**Bottom Drawer:**
- Collapsed: graphite handle with warm text
- Open: white panels with warm borders
- Patch cards: white with left accent bar (amber = high confidence, goldenrod = medium, sienna = low)

## Animation
- Speed: 0.25s, ease-out
- Card lift: `translateY(-1px)` — paper being picked up, not floating
- Selection: amber border fades in
- Drawer: slides up smoothly
- Canvas pan: 60fps, chrome stays anchored

## Why This Direction
The actual brand kit is warm ivory + ink black + amber. It's editorial, magazine-like, almost like a premium design tool (Figma meets The New Yorker). The dark observatory I built before was my own invention — this direction follows the actual assets. The fingerprint amber is the key accent: it suggests identity, provenance, touch — perfect for a context admission system.
