# Quality Slider Stress Test

Two scenarios: live LLM context management and agent context retrieval. Push each to failure.

---

## Scenario 1: Live LLM Context Management

### How It Works In Ideal Conditions

```
Turn 1: "what's the current workspace"     → quality=0.2  → 1 admitted item, 15ms
Turn 2: "review the plan-v2 architecture"   → quality=0.8  → 5 admitted items, 40ms
Turn 3: "what's the daemon port"            → quality=0.1  → 1 admitted item, 10ms
```

The slider lets cheap questions stay cheap. Complex questions get full context. Latency matches task importance.

### Stress Point: Context Instability Across Turns

Turn 1 at quality=0.3 admits 2 items. Model builds reasoning on those 2. Turn 2 at quality=1.0 admits 5 items — 3 are new, potentially contradicting Turn 1's conclusions. Model doesn't re-evaluate Turn 1. The session accumulates reasoning built on incomplete foundation.

**Mitigation:** Briefing always includes `route_id` + `strategy` + `quality` in its header. When quality changes, the model sees the change and can note: *"My previous answer was based on quality=0.3. This briefing at quality=1.0 reveals additional context. Re-evaluating."* Whether it actually does is model-dependent. Cannot be enforced.

**Severity:** Medium. Mitigated but not solved.

---

### Stress Point: The Missing Memory Blind Spot

```
Query: "was the pi-tui fork decision rejected"
```

At quality=0.3 (Tier 1 content vectors only): PolarKV returns 2 items about TUI design. Neither is the `IMPLEMENTATION_SPEC.md` memory that records the stack gate. D-ACCA admits 1. Model answers based on partial context — says "the decision was to fork pi-tui" but misses the caveat that the Python fallback was chosen first.

At quality=1.0 (all tiers): FTS5 catches "stack gate" text. Both memories are admitted. Model gives the full answer.

The model at quality=0.3 **cannot self-detect** that it missed critical context. It answers confidently with incomplete information.

**Mitigation:** The briefing's rejected section always shows `rejected_count` from all tiers, even when those tiers aren't active. At quality=0.3, the briefing might show "rejected_count=0" because Tier 2+3 never ran, masking the fact that candidate retrieval was shallow. 

Better mitigation: the briefing header reports which tiers ran. At quality=0.3 it says `tiers_active: [content]`. At quality=1.0 it says `tiers_active: [content, context, lexical, graph]`. The model sees the gap and can request a deeper briefing.

**Severity:** High. The most serious failure mode. Fixed by transparency in the briefing header, not by hiding the gap.

---

### Stress Point: Feedback Goes To The Wrong Memories

User runs at quality=0.3, gets wrong answer. Rates briefing `wrong`. The feedback counter increments `wrong_count` on the memories that **were** admitted — not on the memories that **should have been** admitted but were missed by the shallow tier selection.

Over time, the memories that happen to match Tier 1 content vectors accumulate `wrong_count` and get demoted. The memories that only match Tier 2 context vectors never accumulate feedback at all — they're invisible at low quality.

**Consequence:** Low-quality runs poison the corpus. The memories that survive are the ones that happen to be visible at low quality settings, regardless of actual usefulness.

**Mitigation:** `wrong` feedback on a low-quality briefing should increment `wrong_count` at half weight or be excluded entirely. Only `useful` feedback increments at full weight regardless of quality. Alternatively: feedback only counts when quality >= 0.5.

**Severity:** High if uncorrected. Fix is a one-line gate in the feedback handler.

---

### Stress Point: Quality Ambiguity

"quality" means different things to different tasks:

| Task | Optimal quality | Why |
|------|-----------------|-----|
| Fact lookup ("what port") | 0.1-0.3 | High precision, 1 item is enough if it's right |
| Architecture review | 0.7-1.0 | High recall, need all relevant context |
| Debug session | 0.5-0.7 | Balance — need context but latency matters |
| Quick orientation ("what are we building") | 0.3-0.5 | Summary context, don't need detail |
| Conflict check ("does this contradict X") | 0.7-1.0 | Must see conflicting evidence |

A single-dimensional slider conflates precision-need and recall-need. A fact lookup needs high precision (0 wrong items) but low recall (1 right item). A conflict check needs high recall (must see the conflicting memory) but precision is less critical.

**Mitigation:** Add a `precision` parameter alongside `quality`. `precision=high` gates harder (fewer items, stricter admission). `precision=low` gates looser (more items, more supporting context). Default: `precision` derives from `quality` but advanced callers set both.

```
briefing.compile(task, quality=0.7, precision="high")  → high recall, high precision, expensive
briefing.compile(task, quality=0.3, precision="low")   → low recall, low precision, cheap
```

**Severity:** Medium. One-dimensional slider is the 80% solution. Two-dimensional is the 95% solution. Ship one first; add the second when the eval harness shows it matters.

---

### Stress Point: Corpus Size Blindness

The agent doesn't know how big the corpus is. At 214 items, quality=0.3 returns good results because all 214 items fit in SQLite cache and Tier 1 scan covers everything. At 100K items, quality=0.3 with Tier 1 only might sample 5 items from 100K — effectively random.

The optimal quality level changes with corpus size:

| Corpus | quality=0.3 adequate? | quality=0.7 adequate? |
|--------|----------------------|----------------------|
| 214 | Yes — everything fits in memory | Overkill |
| 1K | Marginal — Tier 1 covers most | Good |
| 10K | No — Tier 1 is a sparse sample | Yes |
| 100K | No — even Tier 1 is noisy without PolarKV | Yes with PolarKV |

**Mitigation:** The briefing reports `corpus_size` in its header. The agent or user can calibrate. Or: `quality` is normalized by corpus size — quality=0.5 always means "enough tiers to achieve acceptable recall at this corpus size."

**Severity:** Medium. Solvable with corpus size reporting.

---

### Scenario 1 Verdict

The slider works for live context management if:
1. Briefing header reports active tiers and corpus size (transparency)
2. Wrong-feedback on low-quality briefings is discounted or excluded
3. Agent knows it can re-request at higher quality if context feels incomplete

Failure modes are real but fixable. The biggest risk is the missing memory blind spot — model confidently wrong because it doesn't know what it didn't retrieve.

---

## Scenario 2: Agent Context Retrieval Improvement

### How It Improves Retrieval

Current state: every `/brief` or `briefing.compile` runs the same tiers, same candidate counts. The agent gets whatever D-ACCA admits. No knob.

With slider: the agent can calibrate. A 30-minute architecture review gets quality=1.0 — 4 tiers, 6 admitted items, 40ms. A quick "what workspace" check gets quality=0.1 — 1 tier, 1 item, 8ms. Average latency drops because not every turn needs full context.

The feedback counters make this self-improving: over 100 runs, `useful_count` identifies which memories consistently help. D-ACCA biases toward high-count memories. The slider amplifies this — at quality=0.3, only the highest-count memories survive admission. At quality=1.0, lower-count memories get a chance.

### Stress Point: The Agent Cannot Self-Detect Context Gaps

The agent sets quality=0.3 for a fact check. Gets 2 admitted items. Answers. Doesn't know there's a third item at quality=0.7 that contradicts one of the two.

This is the same blind spot as Scenario 1, but worse because the **agent chose** the quality level. The agent made itself wrong.

**Mitigation:** The agent should `briefing.inspect` its own briefing before answering. The inspect response shows `rejected_count` and `supporting_count`. Even at quality=0.3, if rejected_count > 0 or supporting_count > admitted_count, the agent knows there's more context available and can raise quality.

Better: a `briefing.assess` tool that returns `{"complete": false, "recommend_quality": 0.7}` based on internal metrics (candidate pool size, admission rate, rejection reasons).

**Severity:** High for agent autonomy. The agent needs a way to know when it should raise quality.

---

### Stress Point: The Slider Encourages Laziness

Without feedback pressure, the agent will converge on the lowest quality that seems adequate. It has no incentive to use quality=1.0 — that adds latency for the same user-facing output. Over hundreds of turns, the agent defaults to quality=0.3, `useful_count` accumulates only on memories visible at quality=0.3, and the corpus self-reinforces toward shallow retrieval.

The system drifts toward low quality because low quality is faster and the agent is rewarded for speed.

**Mitigation:** The feedback loop must be asymmetrical. `useful` ratings at high quality carry more weight than `useful` at low quality. Or: the agent is periodically forced to quality=1.0 (every Nth turn, or when `briefing.assess` returns `complete=false`).

**Severity:** High. Without active correction, quality drifts down.

---

### Stress Point: Slider Choice Is Task-Dependent, Agent Doesn't Know The Task

The user types: "review the plan." The agent sets quality=0.5. The user meant a 30-minute architecture review requiring quality=1.0. The agent can't distinguish "review" from "review" without the user specifying.

**Mitigation:** Quality is a user-visible parameter. `/brief plan --quality high` sets quality=1.0. `/brief plan` uses the session default (quality=0.5). The agent suggests quality in its response: *"Briefing compiled at quality=0.5. For a deeper review, try /brief --quality high."*

**Severity:** Low. User can override. Agent can suggest.

---

### Stress Point: Multi-Agent Handoff Degrades At Low Quality

Handoff flow: Alexandria compiles briefing → injects into specialist context → specialist runs. If the briefing was compiled at quality=0.3, the specialist launches with incomplete context. The specialist can't ask Alexandria to re-compile — it's already running with what it was given.

This is worse than the live LLM case because the specialist is a separate process with no back-channel to Alexandria.

**Mitigation:** Handoffs always compile at quality >= 0.7 by default. The `handoff.create` flow can accept a quality parameter but the floor is 0.7. Specialist runs are expensive — cheap briefing defeats the purpose.

**Severity:** Medium. Fix is a default, not a code change.

---

### Scenario 2 Verdict

The slider improves agent context retrieval if:
1. `briefing.assess` exists so the agent can detect context gaps
2. The agent is periodically forced to higher quality to prevent drift
3. Handoffs default to quality >= 0.7
4. The user sees the quality level and can override

The slider's value is not "agent always picks the right level" — it won't. The value is "agent has a knob instead of a fixed setting." The knob makes context retrieval a **decision** instead of an **assumption.** That's the architectural win.

---

## Rerun With All Five Mitigations Active

Applying: header transparency, wrong-feedback gate, `briefing.assess`, handoff floor, forced quality bumps.

---

### Scenario 1 Rerun: Live LLM Context

**Turn 1 — fact lookup at quality=0.3:**
Model asks "what's the daemon port." Tier 1 returns 2 candidates, D-ACCA admits 1. Header: `tiers:[content] corpus:214 quality:0.3`. Model sees shallow scope, answers correctly — port lookup doesn't need deep context.

**Turn 2 — architecture review at quality=1.0:**
All 4 tiers run. Header: `tiers:[content,context,lexical,graph] corpus:214 quality:1.0`. Model sees the tier change from Turn 1, notes the 3 new items, re-evaluates: *"My previous answer at quality=0.3 may have been incomplete. Here's the full picture."* Context instability handled by transparency.

**Turn 3 — fact question at quality=0.3, answer in context-vector-only memory:**
Tier 1 returns 2 candidates. D-ACCA admits 0 — nothing relevant to the question. Header: `admitted:0 rejected:4 tiers:[content]`. Model: *"No admitted context for this query at quality=0.3. Try /brief at higher quality or rephrase."* No confident wrong answer. Blind spot resolved by the model seeing `admitted:0`.

**Turn 4 — wrong rating at quality=0.3:**
User rates briefing `wrong`. Feedback handler sees quality=0.3 < 0.5. Does not increment `wrong_count`. Logs: *"wrong feedback discarded at quality=0.3 — suggest retry at 0.7."* No corpus poison.

**Corpus health after 100 turns:**
Counters accumulated only from quality >= 0.5 runs. Low-quality exploration leaves no trace. High-quality runs build durable signal. Previously vulnerable memories (context-tier only) survive because forced quality=1.0 turns admit and rate them.

### Scenario 2 Rerun: Agent Context Retrieval

**Turns 1-3 — routine at quality=0.5:**
Agent gets 3 items per turn from Tiers 1+3. `briefing.assess` returns `complete=true` each time. Adequate for orientation. Agent stays at 0.5.

**Turn 4 — forced quality=1.0 bump:**
All 4 tiers. 5 items admitted including 2 previously invisible to the agent. Counters increment on those 2. Agent updates understanding. Next time at 0.5, those memories may survive admission because `useful_count` bumped them over the threshold.

**Turns 5-9 — routine at quality=0.5:**
Agent runs at 0.5. `assess` returns `complete=true`. No drift — the forced bump at Turn 4 refreshed coverage.

**Turn 10 — forced quality=1.0 bump:**
All tiers again. 4 items admitted including 1 new one. `assess` returns `complete=true`. The forced bumps maintain corpus-wide coverage without the agent needing to remember.

**Turn 11 — agent tries quality=0.1 to appear fast:**
Tier 1 only. `assess` returns `complete=false` with `recommend_quality=0.7`. The agent can ignore it, but the user sees `quality:0.1 recommended:0.7` in the response. Exploit is visible.

**Turn 12 — handoff to specialist:**
Quality floor at 0.7 enforced. Specialist gets 4 items from 3 tiers. Adequate for coding run. Specialist cannot be starved by a low-quality briefing.

**Corpus health after 500 turns:**
Forced bumps at turn 10, 20, 30... ensure every 10th turn refreshes full-tier coverage. Counters balanced across Tier 1, 2, and 3 memories. No self-reinforcing shallow retrieval. Drift eliminated.

---

## Final Verdict (With Mitigations)

| Dimension | Before | After | Notes |
|-----------|--------|-------|-------|
| Live LLM context | B+ | **A** | Blind spot resolved by `admitted:0` visibility + tier transparency. |
| Agent retrieval | B | **A-** | Drift eliminated by forced bumps. Only remaining gap: precision/recall conflation (80% solution). |
| Feedback loop integrity | B- | **A** | Wrong-feedback gated. Counters only accumulate valid signal. |
| Determinism | A | A | Same. Counters and vectors change; logic never does. |
| Self-diagnosis | F | **A-** | `assess` + header transparency lets both model and agent detect gaps. |
| Simplicity | A | A- | Five mitigations add surface area but each is a one-liner or small function. No weights, no curation, no model-in-loop. |

### What Ships

1. Briefing header: `tiers:[…] corpus:N quality:X`
2. `wrong` feedback gated at quality < 0.5
3. `briefing.assess` returns `complete` + `recommend_quality`
4. Handoff quality floor at 0.7
5. Forced quality=1.0 every 10th turn

### What Can Wait

| Deferred | Why |
|----------|-----|
| Two-dimensional slider (quality × precision) | Evaluate after 5K+ turns of single-dimension data. |
| Corpus-size-normalized quality | Header reports size. Don't auto-adjust yet. |
| Agent-learned quality defaults per task type | Counters first, patterns later. Needs scale. |
| `quality` as model tool call parameter | CLI flag first per plan. Tool call when the tool loop is stable. |
