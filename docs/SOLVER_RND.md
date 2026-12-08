# Solver R&D — Competitive Deployment, Stream G

> **Project BOUNTY — CEO Directive: Competitive Deployment, Stream G (Solvers)**
> **Date:** 7 Dec 2026 (~14:30–15:00 WIB). **USD 0. No submission, no
> claim, no transaction, no credential or API access.** Work directory:
> this repository's `engine/` directory.

## Verdicts

- **Tiny Checkers — SIZE BLOCKER REMOVED, strength unchanged.**
  The bitboard engine golfs to **3,784 bytes** (cap 4,096), a 4.4×
  reduction from 16,639, with **zero features dropped** (TT, killers,
  history, quiescence, iterative deepening all retained) and
  **provably identical play** to the ungolfed 25k-node engine. Strength
  therefore stays at the prior estimate, **~1400–1600 (centre ~1480)**
  vs the 1,590 cut — the size blocker is gone, the strength gap
  (0–150 Elo, cut at the top of the interval) is now the binding
  constraint. No submission on size grounds alone.
- **Rubik's Cube — NO-GO stands, no new approach.** See §3.

## 1. Checkers golf

### 1.1 Size

| Step | Bytes | Note |
| --- | --- | --- |
| Readable engine (`checkers_bitboard.py`) | 16,639 | incl. harness (conversion + game driver) |
| Engine core only (harness dropped) | 14,146 | conversion/driver not needed in `main.py` |
| Comments/docstrings/blanks stripped | 12,551 | |
| **Golfed (`checkers_golf.py`)** | **3,784** | **312 bytes spare under the 4,096 cap** |

Techniques (all semantics-preserving, no feature removed):
- Board as a single 4-tuple `(rm, rk, bm, bk)` instead of four
  arguments; one `apply`/`gen` signature throughout.
- PSTs computed by formula at import; black tables eliminated via the
  mirror identity `MIRROR[s] = 31 − s` (verified: 180° rotation of a
  dark square maps `s` to `31 − s`).
- Move tables built by arithmetic (`F(r,c)` square helper) instead of
  a row/col dict; quiet/jump tables share one builder loop.
- `int.bit_count()` replaces the popcount loops in MVV-LVA ordering.
- Single-letter identifiers, no imports at all (stdlib not needed),
  compact formatting.

### 1.2 Equivalence proof (the golf changed nothing)

- **Perft:** start position depths 1–5 identical
  (7, 49, 302, 1469, 7482); 60 random midgames × depths 1–3,
  **0 mismatches**. Eval identical on all 60 positions.
- **Move agreement:** 20/20 positions at 25k nodes (same move and
  score).
- **Divergence sweep:** 120 random positions incl. deep/king-heavy
  games (up to 70 plies) — **0 divergences** in move, score, depth
  reached, or nodes used.
- **Mirror-match test (decisive):** GOLF25k vs BB25k, 16 games,
  seed 555 → 8–7–1 (+163 Elo). Re-run with players swapped, same
  seed → the original as A reproduces **exactly** 8–7–1 with
  identical per-game move counts. The 8–7–1 is ballot/colour luck,
  not a strength difference: the engines are the same function of
  position.

### 1.3 Speed (same bench position as the prior report, seed 5)

| Budget | Golfed | Original (re-run now) |
| --- | --- | --- |
| 15k nodes | depth 6, 0.12 s, ~130k nodes/s | depth 6, 0.11 s, ~140k nodes/s |
| 25k nodes | depth 8, 0.19 s, ~130k nodes/s | — |
| 50k nodes | depth 8, 0.38 s, ~133k nodes/s | depth 8, 0.35 s, ~141k nodes/s |

Match mean depth at 25k: 8.9–9.5 (golfed) vs 9.0–9.6 (original).
Golfed is ~7% slower per node (tuple TT keys, list-copy `apply`) —
immaterial at a fixed node budget. **Trial budget: 0.18–0.22 s/move
→ ~130–200 s of thinking per 24-game trial, inside the 360 s
budget; 10 s/move never approached.**

### 1.4 Strength check (16-game matches, same method as prior report)

| Match | W–D–L | Score | Elo diff |
| --- | --- | --- | --- |
| GOLF25k vs OLD_E6 (seed 111) | 11–5–0 | 0.844 | **+293** |
| GOLF25k vs OLD_E8 (seed 222) | 15–0–1 | 0.938 | **+470** |

Do not over-read these: they are consistent with the prior
combined estimate (~1400–1600, centre ~1480) within 16-game noise
(±90–170 Elo per match), and the identity proof in §1.2 means the
golfed engine's strength **is** the original 25k engine's strength
by construction. The E8 figure (+470) rests on a near-capped
15–0–1 score with wide error bars; the E6 figure (+293) sits below
the original's +470 on different ballots. Net: **no strength change,
no new Elo claim.**

### 1.5 Caveats

- **Only 312 bytes of headroom.** The kit's env adapter (read env
  state, emit a move) must also live in the same 4,096-byte
  `main.py`; its size is unknown (kit not downloaded). If it needs
  more than 312 bytes, the cheapest further cuts are: drop the
  start-position builder (~140 bytes, if the env supplies the start
  position) and further formatting golf. Dropping killers/history
  would buy space but costs unknown Elo — unmeasured, not attempted.
- **Bench absolute numbers vs the prior report differ.** The
  improvement report (§2.3) cites ~55k nodes/s and depth 8 at 15k
  for the original engine; re-running the same bench script now
  gives ~140k nodes/s and depth 6 at 15k for the *original* engine
  too. Likely cause is the report's bench having run pre-bugfix or
  under machine load (hypothesis, not verified). The head-to-head
  comparison under identical conditions — the only number this
  stream relies on — shows parity, so no prior match result is
  affected.
- **Strength gap unchanged:** ~0–150 Elo below the 1,590 cut, cut at
  the top of the confidence interval, not proven above the line. The
  remaining gap, per the prior report, most plausibly comes from eval
  tuning / odds-aware play, not more nodes or more golf.

## 2. What remains for a Checkers submission

1. Env adapter fitting in the remaining 312 bytes (needs the kit
   interface; not attempted here).
2. Strength: eval tuning / odds-aware play to close the last
   ~0–150 Elo — separate R&D, needs a practice-board measurement
   (authorised submission) to confirm.
3. Owner authorisation (not granted; no submission was made).

## 3. Rubik's Cube — verdict

No materially different algorithmic approach was identified, so no
further work was done on it. The two-phase solver is capped by the
phase-2 length distribution (~12–13 moves over prefixes), not by
search speed: the prior 10× node reduction bought 0.2 moves
(22.2 → 22.0 vs par 15.2, gap 6.8). The only known routes to par
are optimal-search machinery (large pattern databases + symmetry
reduction, IDA*-style) or a compiled-language port enabling mass
prefix enumeration — both multi-day builds outside this stream's
window, and the prior report already reached the same conclusion.
**NO-GO stands. Do not revisit without a new approach; do not burn
tokens on further search-speed tuning.**

## 4. Files

- `engine/checkers_golf.py`
  — golfed engine, 3,784 bytes.
- `checkers_golf_validate.py` — perft/eval/move-agreement checks.
- `checkers_golf_bench.py` — nodes/s + depth benchmark.
- `checkers_golf_matches.py`, `checkers_golf_swap.py`,
  `checkers_golf_diverge.py` — match drivers, mirror test, sweep.
- `matches_golf.jsonl`, `golf_equiv.log`, `golf_swap.log`,
  `golf_e6.log`, `golf_e8.log` — match records.
- `IMPROVEMENT_REPORT.md` §5 — dated appendix with these findings.
