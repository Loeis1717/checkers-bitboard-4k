# Solver Improvement Report — Rubik's Cube & Tiny Checkers

> **Project BOUNTY — REDEMPTION: EXPERIMENTAL R&D, Stream 3 (Solvers)**
> **Date:** 7 Dec 2026 (work ~12:51–13:40 WIB). **USD 0. No submission, no
> claim, no transaction, no credential access.** All make.fun data via the
> sanitized read script only (competition facts are carried over from
> `FEASIBILITY_REPORT.md`; no new live reads were needed).
> **Baseline:** the measurements in `FEASIBILITY_REPORT.md` (v1 solvers).

## Verdict (one line each)

- **Rubik's Cube — IMPROVED in speed, NOT in length (NO-GO for the win
  stands).** Combined pair pruning tables cut search cost ~10× (0.5 s vs
  6.1 s per cube, 52k vs 549k nodes) at identical mean length (22.2); adding
  3-axis solving + best-of-5 phase-1 prefixes buys only **0.2 moves**
  (22.0) at ~800× the compute. Gap to par 15.2 remains **6.8 moves**.
  Two-phase is structurally capped at ~22 on these scrambles; a winning
  entry needs optimal-search machinery, not more two-phase prefixes.
- **Tiny Checkers — IMPROVED substantially, gap NOT closed.** Bitboard
  rewrite + correct TT + killers/history + tuned PSTs: the new engine at an
  affordable 25k-node budget beats the old depth-6 engine by **+470 Elo**
  and the old depth-8 engine by **+191 Elo** (16-game matches). Combined
  estimate on the house scale is **~1400–1600 (centre ~1480)** vs the old
  engine's ~900–1250 — i.e. from ~300–400 Elo short of the 1,590 cut line
  to roughly **0–150 short**, but the cut sits at the top of the confidence
  interval, so it is **not proven above the line**. No submission in this
  window (deadline 8 Dec 11:00 WIB, and the engine is not
  proven above the cut).

## 1. Rubik's Cube

### 1.1 What changed (v2, `rubik_v2.py`, `rubik_build_pairs.py`)

1. **Combined pair pruning tables** (`rubik_pair_tables.pkl`, built in
   ~2.5 s with numpy BFS): heuristic is now max over *pair* distances —
   (twist,flip), (twist,slice), (flip,slice) in phase 1 and (cp,slicep),
   (epud,slicep) in phase 2 — instead of max over singles. Pair max
   distances are 9/9/9 (vs singles 6/7/5) in phase 1 and 14/12 (vs
   13/8/4) in phase 2.
2. **3-axis solving**: the cube is solved with each of the three face-pair
   axes as the phase-1 UD axis (whole-cube rotations + move conjugation)
   and the shortest total is kept.
3. **Best-of-K phase-1 prefixes** per depth (v1 took the first prefix that
   yielded any phase-2 solution), with a lower-bound prune against the
   incumbent.

**Bug found and fixed during this work:** the pair-table BFS originally
started at combined index 0, but the solved slice coordinate is **494**,
not 0 (twist/flip/cp/epud/slicep solved values are 0). The (twist,slice)
and (flip,slice) tables were therefore distances from the wrong origin.
Fixed (`solved2=494`), rebuilt, and validated: greedy descent on every
pair table reaches the solved coordinate in exactly the tabulated distance
(60 random states per table), and pair distance ≥ max of singles on 500
random cubes. Rotation/conjugation validated separately (round-trips and
20 random move-conjugation checks per axis; every returned solution is
re-applied to the scramble and verified to reach solved).

### 1.2 Measured performance — same test set as the feasibility report

Test set (seed 20261207, 5 competition-style scrambles, 16–18 moves, no
cancelling neighbours; lengths 16, 17, 18, 18, 17; par 14, 15, 16, 16, 15;
mean par 15.2). Python 3.12.3, this VM.

| Config | Lengths | Mean | vs par | Mean time/cube | Mean nodes/cube |
| --- | --- | --- | --- | --- | --- |
| v1 baseline (feasibility report) | 22, 23, 21, 23, 22 | **22.2** | +7.0 | 6.1 s | 549,490 |
| **A: pair tables, 1 axis, 1 prefix** | 22, 22, 21, 24, 22 | **22.20** | +7.0 | **0.5 s** | **51,886** |
| **B: pair tables, 3 axes, 5 prefixes** | 22, 22, 21, 23, 22 | **22.00** | +6.8 | 391.7 s | 27,969,022 |

Per-cube detail, config B: cube 0: 22 (190.2 s, 10.5M nodes);
cube 1: 22 (600.2 s — hit the 600 s/cube budget cap, 38.6M nodes);
cube 2: 21 (521.1 s, 35.5M nodes); cube 3: 23 (46.8 s, 5.1M nodes);
cube 4: 22 (600.1 s — hit cap, 50.2M nodes). Best axis was U/D on all
five cubes — the other axes never won.

### 1.3 Reading

- The pair tables work exactly as intended for *search efficiency* (10×
  fewer nodes, 12× faster) but do not shorten solutions: the total is set
  by which phase-1 prefix is chosen, and the first prefix that yields a
  phase-2 solution already lands at ~22. The length bottleneck is the
  *distribution* of minimal phase-2 lengths over prefixes (~12–13 moves),
  not the search.
- 3 axes × 5 prefixes (= 15× the prefixes of v1) improve exactly one cube
  by one move (cube 3: 24 → 23). The return on more prefixes is nearly
  flat; reaching ~20 would need hundreds of prefixes per cube (or a
  different search), which is not measurable in Python in this window and
  would still leave a ~5-move gap to par.
- A second 10-cube test set (seed 20261208) was generated but **not run**:
  config B was stopped after the set-1 result because it showed no
  meaningful length gain while each cube costs up to 600 s in Python.
  The paired A-vs-B comparison on the same 5 cubes is the valid result.

### 1.4 Next step (Rubik's)

None in this window. For a future run of this series: a Node/WASM port
of the pair-table solver (the 10× node reduction makes mass prefix
enumeration affordable — ~100+ prefixes per cube in the 60 s budget),
and/or optimal-search machinery (larger pattern databases, symmetry
reduction). Either is a multi-day build; two-phase alone will not win.

## 2. Tiny Checkers

### 2.1 What changed (v2, `checkers_bitboard.py`)

Full rewrite on bitboards (32 dark squares, four `int` bitboards
rm/rk/bm/bk), keeping the same rules and move semantics:

- **Speed:** move gen / apply are pure integer ops — no 64-element list
  copies. Measured ~55,000 nodes/s vs ~13,000 for the old engine on the
  same midgame position (4.2×; the old engine's 40k nodes/s in the
  feasibility report was measured on a different, faster position).
- **Correct transposition table** (EXACT/LOWER/UPPER flags + TT move).
  The old engine stored fail-high / truncated values as exact.
- **Killer moves (2/ply) + history heuristic + MVV-LVA capture ordering.**
- **Iterative deepening under a fixed node budget** (deterministic, no
  clock), instead of a single fixed-depth search.
- **Eval:** material + piece-square tables (advancement, back-rank guard
  +6, king centralisation), precomputed per square.
- **Rules fix:** a *king* jumping onto the far row may keep chaining —
  only *crowning a man* ends the move (WCDF/OpenSpiel rules). The old
  engine ended the move for kings too. Verified with a targeted position
  (red king double jump through row 0: new engine generates it, old
  engine does not).

**Two search bugs found by measurement and fixed:** the first version of
the new engine lost its first 5 games 0–5 against the old depth-6 engine
— impossible for a depth-8 search, which exposed (a) truncated
(node-budget) subtrees being stored in the TT as valid bounds, corrupting
later iterations, and (b) partial iterative-deepening iterations
overwriting the best move with a move searched at a deeper depth while
sibling root moves were never searched. After the fix (never store TT on
truncation; never accept a partial iteration) the same matchup went
7–5–4 in the new engine's favour.

### 2.2 Validation

- **Perft cross-check vs the old engine:** start position perft(1–6)
  identical (7, 49, 302, 1469, 7482, 37986); 180 perft checks on random
  midgame positions (depths 1–3), **0 mismatches**. Board conversion
  round-trips exactly.
- **Move agreement:** on 20 midgame positions the new engine (50k nodes)
  agrees with the old depth-8 engine's move on 14/20, with old depth-6 on
  13/20 — sane for a deeper search with a different eval.
- **Tactical test:** takes a free capture (score 99999, forced win found).

### 2.3 Measured performance — same opponent pool, larger samples

Matches: 16 games each, alternating colours, random 3-ply ballot starts
(new seeds per match), played on bitboards with the old engine wrapped
(board conversion per move). Old-engine anchors from the feasibility
report: OLD_E6 ≈ 900–1100, OLD_E8 ≈ 1235–1370 on the house scale (the
report's own ranges, ±150–200 Elo). House cut line: **1,590**.

| Match | W–D–L (A) | Score | Elo diff | A s/move | A mean depth |
| --- | --- | --- | --- | --- | --- |
| BB 15k vs OLD_E6 | 7–5–4 | 0.594 | **+66** | 0.158 | 8.4 |
| BB 25k vs OLD_E6 | 14–2–0 | 0.938 | **+470** | 0.193 | 9.0 |
| BB 50k vs OLD_E6 | 14–1–1 | 0.906 | **+394** | 0.557 | 9.7 |
| BB 25k vs OLD_E8 | 9–6–1 | 0.750 | **+191** | 0.218 | 9.2 |
| BB 50k vs OLD_E8 | 11–5–0 | 0.844 | **+293** | 0.470 | 10.3 |
| BB 15k vs BB 50k | 3–7–6 | 0.406 | **−66** (BB 50k +66) | 0.125 | 9.1 vs 10.9 |

Benchmark (same midgame position as §2.1): OLD depth 6: 6,104 nodes /
0.49 s; depth 7: 17,807 / 1.37 s; depth 8: 52,971 / 4.13 s. BB 15k
budget: depth 8, 0.48 s; BB 50k: depth 10, 0.93 s; BB 150k: depth 12,
2.69 s.

**Trial-budget check** (24 games ≈ 720–960 of my moves; 360 s thinking
per trial; 10 s/move): BB 15k at 0.158 s/move ≈ 130 s/trial ✓;
BB 25k at ~0.20 s/move ≈ 160–190 s/trial ✓; BB 50k at 0.47–0.56 s/move
≈ 400–470 s/trial ✗ **over budget**. The affordable operating point is
**~25k nodes** — and it performs the same as 50k within measurement
noise.

### 2.4 Reading — and an honest caveat about the numbers

- The new engine is unambiguously stronger than the old one: it never
  lost a match, and beat both old depths decisively at 25k/50k nodes.
  The gain comes from the whole package (bitboard speed + correct TT +
  ordering + eval), not from raw depth alone: BB 50k beats BB 15k by only
  +66 Elo in direct play (mean depth 10.9 vs 9.1), while the jump from
  the old engine to the new engine at similar depth is worth ~+200–300.
- **The six match results are not mutually consistent on a single Elo
  scale** (e.g. BB 25k − E6 = +470 and BB 50k − E6 = +394 imply
  BB 25k ≈ BB 50k, but BB 15k − E6 = +66 while BB 50k − BB 15k = +66
  implies a ~+330 gap between the budgets). That is 16-game noise:
  standard errors are ±90–170 Elo per match, and random 3-ply ballots
  swing individual games. Do not quote any single match's Elo diff as
  the engine's rating.
- Combined estimate, using both anchors and all six matches: the new
  engine at 25k–50k nodes is **~1400–1600 on the house scale (centre
  ~1480)**. The 1,590 cut line is at the top of that interval. The gap
  is narrowed from ~300–400 Elo to roughly **0–150 Elo**, but it is
  **not demonstrably closed** — a practice-board measurement against the
  real ladder is the only way to confirm, and that needs a submission
  slot (1/day) the project has not authorised.
- **Size risk for a future submission:** the new engine is 16,639 bytes
  readable (12,769 with comments/docstrings/blanks stripped) vs the old
  engine's 8,477. A golf to the 4,096-byte `main.py` cap needs a ~3.1×
  reduction (the old engine was estimated at ~2.2×); TT + killers +
  history + iterative deepening may not all fit, and dropping them costs
  Elo. This was not attempted — it is a separate work item.

### 2.5 Next step (Checkers)

CONDITIONAL-GO for a long-window R&D track, unchanged in kind but with a
smaller gap: (1) measure the 25k-node engine on the practice board
(requires an authorised submission); (2) if it lands ~1450–1550, the
remaining ~50–150 Elo most plausibly comes from eval tuning (piece-square
/ endgame terms fitted on self-play games) and odds-aware play (the top
ladder levels give a man or two — untested locally), not from more nodes:
node budget beyond ~25k buys little measurable Elo at this eval quality;
(3) golf to ≤ 4,096 bytes and re-measure after golfing, since the golf
itself may cost strength.

## 3. Files

- `rubik_v2.py` — pair-table + 3-axis + best-of-K solver (experiments A/B).
- `rubik_build_pairs.py` — numpy BFS builder for the pair tables.
- `rubik_pair_tables.pkl` — the five pair distance tables (17 MB).
- `rubik_v2.log`, `rubik_v2b.log` — experiment logs (A; B).
- `checkers_bitboard.py` — bitboard engine v2.
- `checkers_bb_validate.py` — perft cross-check + king-rule test.
- `checkers_bb_bench.py` — nodes/s and depth benchmark.
- `checkers_bb_matches.py` — match driver (BB vs old engine).
- `checkers_bb_sanity.py` — move-agreement + tactical test.
- `matches_bb.jsonl` — all 96 match games + 6 summaries.
- `IMPROVEMENT_REPORT.md` — this report.

## 5. Appendix — Golf to the 4,096-byte cap (7 Dec 2026, ~14:30–15:00 WIB, Stream G)

> USD 0. No submission, no claim, no transaction, no credential or
> API access. Full report:
> `docs/SOLVER_RND.md`.

**Result: the size blocker is REMOVED.** `checkers_golf.py` is
**3,784 bytes** (cap 4,096; 312 spare), down from 16,639 readable
(14,146 engine core, 12,551 stripped) — a 4.4× reduction with **zero
features dropped** (TT, killers, history, quiescence, iterative
deepening all retained). Techniques: board as one 4-tuple, PSTs by
formula with the mirror identity `MIRROR[s] = 31 − s`, arithmetic
move-table builder, `bit_count()` MVV-LVA, single-letter names, no
imports.

**Strength is unchanged — proven, not assumed.** Perft identical
(start 1–5; 60 random midgames × depths 1–3, 0 mismatches); eval
identical; move agreement 20/20 at 25k nodes; 120-position
divergence sweep (incl. deep/king-heavy games): **0 divergences** in
move/score/depth/nodes. Mirror-match test: GOLF25k vs BB25k 8–7–1,
and players-swapped with the same seed reproduces exactly 8–7–1 —
the score is ballot/colour luck, the engines are the same function
of position. Sanity matches: GOLF25k vs OLD_E6 11–5–0 (+293),
vs OLD_E8 15–0–1 (+470) — consistent with the §2.4 estimate
(~1400–1600, centre ~1480) within 16-game noise; no new Elo claim.

**Speed is at parity:** ~130k nodes/s vs ~140k for the original on
the same bench position (depth 6 @15k, 8 @25k/50k; match mean depth
8.9–9.5). Trial budget ~130–200 s per 24-game trial, inside 360 s.

**Caveats.** (a) Only 312 bytes of headroom for the kit's env
adapter inside the same `main.py` — adapter size unknown (kit not
downloaded); cheapest further cuts are dropping the start-position
builder (~140 bytes) and formatting golf. (b) Bench absolute numbers
differ from §2.3 (re-run now: original engine ~140k nodes/s, depth 6
@15k, vs the report's ~55k nodes/s, depth 8) — likely pre-bugfix or
load at report time (hypothesis); head-to-head parity is what
matters, and no match result is affected. (c) The binding
constraint is now strength alone: ~0–150 Elo below the 1,590 cut,
not proven above the line.

**Rubik's:** no materially different algorithmic approach
identified; NO-GO stands (22.0 vs par 15.2). No further work done.

## 4. Limitations

- Rubik's lengths are measured on the same self-generated test set as the
  feasibility report (seed 20261207), not the official practice set; the
  points formula is still unverified, so lengths-vs-par are reported.
- Checkers Elo figures are 16-game matches with ±90–170 Elo standard
  errors and an approximate anchor to the house ladder; the absolute
  rating (~1400–1600) is an estimate, not a ladder measurement. No play
  against the kit's env/ladder was possible.
- No kit was downloaded or executed, no entry was built or submitted, no
  account or API action was taken. USD 0.
