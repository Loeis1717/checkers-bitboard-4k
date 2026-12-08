# Solver Feasibility Report — Rubik's Cube & Tiny Checkers

> **Project BOUNTY — REDEMPTION: EXPERIMENTAL R&D, Stream 3 (Solvers)**
> **Date:** 7 Dec 2026 (live reads ~12:25–13:00 WIB; all times WIB unless noted)
> **Scope:** Small feasibility investigation only. USD 0. No submission, no claim,
> no transaction, no credential access. All make.fun data via
> a sanitized read script only.
> **Code:** `rubik_two_phase.py` (from-scratch Kociemba-style two-phase solver),
> `checkers_engine.py` (fresh alpha-beta engine), `checkers_matches.py`
> (match driver) — all in this directory.

## Verdict (one line each)

- **Rubik's Cube — NO-GO for further research in this window.** From-scratch
  two-phase solver averages **22.2 moves vs par 15.2** (7.0 over par) on
  competition-style scrambles — mid-pack level comparable to the Nov run's
  plain-Kociemba entry (659,657 pts, rank #4,025/7,496), while winners run
  near-optimal solvers; closing a ~7-move gap needs optimal-search machinery
  that cannot be built and proven in the ~18 h left.
- **Tiny Checkers — NO-GO for this window; CONDITIONAL-GO for long-window R&D
  only.** Fresh engine reaches depth 7–8 inside the 10 s/move limit at
  ~40,000 nodes/s, but its affordable trial budget (~8–20k nodes/move) maps to
  roughly the ladder's depth-6/32k-node level (~1,100–1,300 Elo), ~300–400 Elo
  below the 46th-place cut line (1,590 Elo on 6 Dec); reaching the cut needs a
  bitboard engine + tuned eval + odds handling, a multi-day build, not an
  overnight one.

## 1. Competition facts (verified live, 7 Dec 2026 ~12:25 WIB)

| | Rubik's Cube | Tiny Checkers |
| --- | --- | --- |
| Slug | `rubiks-cube-solver-01-run-20261206` | `tiny-checkers-01-run-20261201` |
| Title | Build the best Rubik's Cube solver, 6 Dec 2026 | The strongest checkers engine in 4 KB of Python, 1 Dec 2026 |
| Prize | **$150**, 50 paid places (1st $30, 2nd $18, 3rd $12, 4th $9, 5th $6, 6–8th $4, 9–11th $3, 12–26th $2, 27–50th $1) | **$250**, 10 paid places (1st $60, 2nd $40, 3rd $30, 4th $25, 5th $20, 6–10th $15) |
| Deadline | **8 Dec 2026 07:00 WIB** (00:00 UTC) | **8 Dec 2026 11:00 WIB** (04:00 UTC) |
| Submissions (live) | **20,236** | **23,074** (18,323 on 6 Dec) |
| Status | open, accepting submissions | open, accepting submissions |
| House baseline | make.fun two-phase 1.0.0 (must be beaten strictly) | 4 KB port of MIT checkers-lite, 7-ply alpha-beta (must be beaten; 90% paired t-interval of per-instance lead > 0) |
| Board | hidden via sanitized read | hidden via sanitized read |

Time left at read: Rubik's ~18.5 h, Checkers ~22.5 h.

## 2. Rubik's Cube

### 2.1 Task and scoring (from the live competition description)

- One program (`main.ts` at repo root, Node 22, JS/TS only, nothing installed)
  answers **10 instances per set** in a single run of at most **60 s wall**
  for the whole set; two executions must write the same bytes (deterministic).
- Each instance: one scrambled 3×3×3 cube as a 54-letter facelet string
  (Kociemba order, faces U R F D L B). Answer: a move string that solves it,
  as short as possible in the **half-turn metric** (U, U2, U' each count 1).
- Every cube is a random face-turn scramble of **16–18 moves with no
  cancelling neighbours**, so each is solvable in at most that many moves.
  A solution is **scored against par, two moves under the scramble's length**
  (par = 14–16). The scramble itself is never shown.
- Each answer gets **0–1,000 points** from a checker; score = 1,000 × mean
  over the 10 instances (max 1,000,000). Places by score, highest first;
  beating the house baseline only qualifies for a place.
- Final ranking runs on a set drawn from drand round 34628412 (first round
  emitted once the final phase starts). Practice set is published in the kit.
- Repo ≤ 1 MiB. ≤ 10 submissions/entrant/UTC day, ≤ 20 total; most recent
  submission before the deadline is final.

**Scoring-formula gap (limitation):** the exact per-instance points formula
lives in the kit's `scorer/score.ts`, which is not reachable through the
sanitized read script (no kit command) and was not downloaded. All
length-based conclusions below are therefore stated as **solution lengths vs
par**, calibrated against public results from the previous run of this series
(see §2.3), not as computed points.

### 2.2 Approach tested

A Kociemba-style **two-phase solver** written from scratch in pure Python
stdlib (`rubik_two_phase.py`, ~600 lines):

- Cube model built from **facelet geometry**, not memorised tables: each face
  turn is derived as a 3D rotation of the 54 facelets; cubie move tables are
  obtained empirically by applying those rotations to a solved cube and
  converting facelets → cubies.
- Phase 1 (IDA\*): twist (2,187) + flip (2,048) + slice (495) coordinates with
  BFS distance tables; Phase 2 (IDA\* inside G1): corner-perm (40,320) +
  UD-edge-perm (40,320) + slice-perm (24) with BFS distance tables. Tables
  build in ~4 s. Heuristic = max of the three coordinate distances; moves
  ordered by resulting heuristic; standard same-face / opposite-face
  redundancy pruning; iterative deepening on phase 2 (first success minimal
  for that phase-1 prefix).
- Validation: facelet order-4 for all six faces; cubie model == facelet model
  on 200 random sequences; sexy-move order 6; inverse sequences solve;
  orientation/parity invariants on 50 scrambles; move tables cross-checked
  against the known Kociemba tables (U and R match exactly); pruning-table
  consistency checked on 300 random states × 18 moves (phase 1) and 200 G1
  states × 10 moves (phase 2). Every reported solution was re-applied to the
  scrambled cube and verified to reach solved.

### 2.3 Measured performance

Competition-style scrambles (16–18 moves, no cancelling neighbours, seed
20261207), Python 3.12.3 on this VM (1.5 shared CPUs):

| Cube | Scramble | Par | Solution (p1+p2) | Time | Nodes |
| --- | --- | --- | --- | --- | --- |
| 0 | 16 | 14 | **22** (9+13) | 3.7 s | 336,460 |
| 1 | 17 | 15 | **23** (9+14) | 3.1 s | 341,350 |
| 2 | 18 | 16 | **21** (9+12) | 2.7 s | 178,889 |
| 3 | 18 | 16 | **23** (10+13) | 17.5 s | 1,473,612 |
| 4 | 17 | 15 | **22** (8+14) | 3.6 s | 417,142 |
| **Mean** | **17.2** | **15.2** | **22.2** | **6.1 s** | **549,490** |

- Mean **7.0 moves over par**. Search runs at ~70,000 nodes/s in Python.
  (One additional spot-check scramble solved at 24 moves — first-prefix
  solutions ranged 21–24 across the 6 cubes solved; the mean above is the
  representative figure.)
- **Best-of-5 phase-1 prefixes** (try 5 phase-1 solutions, keep shortest
  total): 22, 23, 21, 23, 20 — mean **21.8**, i.e. only **0.4 moves better**
  for ~4× the compute (mean 25.3 s/cube in Python). Diminishing returns are
  immediate; the gap is structural (weak pruning: max-of-three heuristic
  only), not a matter of trying a few more prefixes.
- **Time budget is not the binding constraint.** 6.1 s/cube in Python →
  ~10 cubes in ~60 s in Python, and a Node 22 port would run roughly an
  order of magnitude faster (well inside the 60 s / 10-cube budget). The
  binding constraint is **solution length**.

**Calibration against public results (previous run, 29 Nov 2026, $175,
50 places, 7,496 ranked entries — via public web search):**

- The winning entry was a *"Optimal 3-Axis Two-Sided WASM+JS Cube Solver
  (99/100 Exact God's Optimum…)"* — i.e. near-optimal solutions (~14–17
  moves on these scrambles, at or under par).
- A plain **Kociemba two-phase entry scored 659,657** (mean 660/instance;
  per-instance 592–712) and ranked **#4,025 of 7,496** — mid-pack.
- An independent public build reported a Kociemba practice score of 711,750
  vs the house baseline's **564,967** on the practice set.
- My solver's mean length (22.2) is in the same band as a standard Kociemba
  (~20–22 moves), so its expected score is likewise ~600–660k: **above the
  ~565k baseline, but ~3,900–4,000 ranks below the paid places in a
  7,496-entry field** — and the current run already has **20,236**
  submissions with presumably similar or better top entries.

### 2.4 Competitive potential — Rubik's Cube: NO-GO

What a winning entry needs: near-optimal solutions (≤ ~17 moves, at/under
par) on all 10 cubes in 60 s — i.e. optimal-search machinery (pattern
databases / IDA\* with strong heuristics / 3-axis symmetry / WASM) plus the
engineering to fit it in 1 MiB of JS/TS. My from-scratch two-phase solver is
~7 moves/instance short of that, and the cheapest improvement tried
(best-of-5 prefixes) buys 0.4 moves. Closing the gap means building an
optimal or near-optimal solver from scratch — a multi-day project with no
verified path in the ~18 h left, against 20k entries including proven
near-optimal incumbents from the November run. **No further research in this
window. A future run of this series would need an optimal-solver track
started weeks ahead, not a two-phase track.**

## 3. Tiny Checkers

### 3.1 Task and scoring (from the live competition description + Mission 02)

- One Python 3.13 stdlib program, `main.py` **≤ 4,096 bytes** (whole repo
  ≤ 8,192 bytes, no file over 4,096), deterministic (fixed depth / fixed
  node count, never a clock, no unseeded randomness), no model calls.
- The engine plays **up to 24 games per trial** against a house ladder via
  the env at `MAKEFUN_ENV_URL`, each game against the level its results so
  far point to (binary search, then nearest even-odds level). Each game starts
  from its own **three-move ballot**; the house evaluation is varied by a
  **sealed seed every game**, so memorised lines do not carry.
- **House ladder** (calibrated ratings, 19,236-game round-robin): random 0,
  depth-1 594, depth-2 697, depth-4 911, depth-6 1,087, depth-8 1,235,
  nodes-32k 1,285, nodes-125k 1,385, nodes-32k+1 1,586, nodes-125k+1 1,691,
  nodes-32k+2 1,886, nodes-125k+2 2,022. Top levels give odds (start a man or
  two men down). Ladder engines: alpha-beta with quiescence through forced
  captures, TT / capture / crowning / killer / history ordering, material
  (man 100, king 130) + piece-square + endgame terms.
- Results become an **Elo rating** on the ladder's scale. **Practice:** 7
  instances from a pre-competition drand round, published in the kit; each
  submission runs one trial live on the first practice instance (early stop
  once clearly below 600 Elo). **Final:** the **46 best on the practice
  board** play 7 new scored instances drawn after the deadline; contenders
  rank by **mean Elo over the 7 trials**.
- Limits: **10 s/move, 360 s thinking per trial**, trial wall 1,410 s, 1 CPU,
  512 MB. A game ends by OpenSpiel checkers rules (no legal move loses;
  40 plies without a capture or 400 plies draws), on time, or by resignation.
- **Practice board (6 Dec snapshot, Mission 02):** top 1,660; **46th place
  (final-cut line) 1,590**; 100th 1,560; median 1,060; 18,316 scored entries.
  The baseline's own Elo is not published. Quota: 1 submission/day, 5 total.

### 3.2 Approach tested

A fresh alpha-beta checkers engine in pure Python stdlib
(`checkers_engine.py`, ~250 lines), written for this study:

- Rules per the competition text: compulsory capture (free choice),
  multi-jumps continue with the same piece, crowning ends the move, men move
  forward but capture in all diagonal directions, kings move one diagonal
  step, no-move loses, 40 plies without a capture / 400 plies draws.
- Search: negamax alpha-beta, capture-only quiescence, transposition table,
  captures-first move ordering, **fixed depth / fixed node budget**
  (deterministic, never a clock).
- Eval: material man 100 / king 300 (checkers-lite scale) + advancement
  bonus for men + small centralisation bonus for kings.
- Validation: targeted rules tests all pass — 7 start moves per side,
  compulsory capture, multi-jump, crowning ends the move, blocked-side
  no-move, backward capture by a man, king moving all four diagonals.

### 3.3 Measured performance

**Search speed** (Python 3.12.3, this VM, single 12-ply midgame position):

| Depth | Nodes | Time | Nodes/s |
| --- | --- | --- | --- |
| 4 | 271 | 0.01 s | ~19,000 |
| 6 | 2,768 | 0.07 s | ~38,000 |
| 7 | 18,393 | 0.41 s | ~45,000 |
| 8 | 33,940 | 0.77 s | ~44,000 |

Node rate ≈ **40,000 nodes/s**. For scale: the house's 125k-node level needs
~3.1 s/move at this rate; a 32k-node level needs ~0.8 s/move.

**Match results** — 8 games each, alternating colours, random 3-ply ballot
starts, `checkers_matches.py`, full log in `matches.jsonl`:

| Match | Result (A) | Score | Elo diff | A s/move | B s/move |
| --- | --- | --- | --- | --- | --- |
| E6 vs E4 | 8–0–0 | 1.000 | +800 (capped) | 0.039 | 0.005 |
| E6 vs E2 | 4–3–1 | 0.688 | +137 | 0.035 | ~0.000 |
| E7 vs E6 (8k-node cap) | 0–2–6 | 0.125 | −338 | 0.066 | 0.031 |
| E7 vs E6 (uncapped) | 4–2–2 | 0.625 | **+89** | 0.092 | 0.037 |
| E8 vs E6 (uncapped) | 7–1–0 | 0.938 | **+470** | 0.275 | 0.037 |

Reading the matches honestly:

- The 8k-cap E7 result is a **measurement artefact, not a finding**: a
  depth-7 search needs ~18k nodes from the test position, so the cap
  truncated E7's search on most moves. The uncapped rerun (+89 Elo for one
  ply) is the valid number and is consistent with the ladder's ~+74 Elo/ply
  between depth-6 (1,087) and depth-8 (1,235).
- The E6-vs-E4 (8–0) and E6-vs-E2 (+137) results are mutually inconsistent
  with a clean ladder (ladder-implied: +176 and +390), and E8-vs-E6 (+470 vs
  ladder-implied +148) is likewise high. Cause: **8-game samples with
  random 3-ply ballots are very noisy** — a random ballot can hand one side a
  free piece, and several games ended in quick tactical wins. Error bars are
  ±150–200 Elo. The robust reading is only ordinal: E8 > E7 > E6 > E4 > E2,
  with my depth-6 plausibly at **~900–1,100 Elo on the house scale**
  (house depth-4 to depth-6 band), and my depth-8 plausibly at
  **~1,235–1,370** — still **~220–355 Elo below the 1,590 cut line**.
- **Trial budget is affordable.** Games averaged ~30–40 moves per side, so a
  24-game trial is ~720–960 of my moves: E6 ≈ 30–40 s, E7 ≈ 70–90 s,
  E8 ≈ 200–265 s of thinking — all inside the 360 s trial budget (10 s/move
  never approached). **Time is not the binding constraint; strength is.**
  My E8 averages only ~11k nodes/move — far below the ~32k-node level
  (1,285), let alone the cut line's ~32k-nodes-with-one-man-odds level
  (1,586: score ~50% against a 32k-node engine while starting a man down,
  i.e. roughly a full man's worth of strength above the 32k-node engine
  itself).
- **Size is feasible but tight.** Readable engine 8,477 bytes; with comments,
  docstrings and blank lines stripped 5,631 bytes; a real golf (short names,
  compact formatting) would plausibly land ~3,500–4,000 bytes — inside the
  4,096 cap, with no room for a big eval or book. The baseline itself (a
  3,192-byte 7-ply port) proves the budget is attainable for this class of
  engine.

### 3.4 Competitive potential — Tiny Checkers: NO-GO for this window, CONDITIONAL-GO for long-window R&D

What a paid place needs: ~1,590 Elo (46th-place line, 6 Dec) — effectively a
32k-node-class engine that also plays well a man down, plus beating the
7-ply checkers-lite baseline. My fresh engine's realistic ceiling in this
window is depth 7–8 at ~1,100–1,350 Elo, ~250–400 Elo short, with no local
access to the kit's env/ladder to calibrate against and 1 submission/day to
learn from. The gap is structural (search speed ~40k nodes/s vs the roughly ~350k
nodes/s a 125k-node/move engine would need to fit the same 360 s trial
budget at ~1,000 moves/trial — an estimate, not a measured house figure;
untuned eval; no odds handling)
and needs a **multi-day build**: bitboard rewrite (~3× node rate, cf. prior
overnight measurement of 2.96×), tuned piece-square/endgame eval, odds-aware
play, and a local Elo harness — followed by weeks of tuning. That is a
legitimate R&D track for a **future run of this series with a long window**,
not for the ~22 h left here. This is consistent with the prior Mission 02
verdict (NOT FEASIBLE for this window, 6 Dec).

## 4. Limitations

- **Rubik's points formula unverified.** The exact 0–1,000-points-per-cube
  mapping lives in the kit's `scorer/score.ts`, unreachable via the
  sanitized read script; lengths-vs-par are reported instead, calibrated
  against public results from the November run. If the formula is strongly
  non-linear near par, the mid-pack estimate could shift, but the ~7-move
  gap to optimal is unaffected.
- **Rubik's scrambles are self-generated** (same generator spec: 16–18
  moves, no cancelling neighbours, seed 20261207), not the official practice
  set — the kit was not downloaded (sanitized-script-only rule) and the
  practice instances live only there.
- **Checkers matches are small-sample** (8 games per pairing) with random
  ballot variance; absolute Elo calibration against the house ladder is
  approximate (±150–200 Elo). No direct play against the kit's env or ladder
  was possible in this study.
- **Local timings are Python 3.12 on a shared-CPU VM**; the server runs
  Python 3.13 on 1 CPU. 3.13 is generally faster, so local timings are a
  conservative upper bound for checkers; for Rubik's, Node 22 would be much
  faster than the Python test solver, which only strengthens the
  "time is not the constraint, length is" conclusion.
- No kit was downloaded or executed, no entry was built or submitted, no
  account or API action was taken. USD 0.

## 5. Files

- `FEASIBILITY_REPORT.md` — this report.
- `rubik_two_phase.py` — from-scratch two-phase solver + self-tests.
- `rubik_tables.pkl` — generated pruning tables (buildable in ~4 s from the
  script; kept for reproducibility).
- `checkers_engine.py` — fresh alpha-beta checkers engine.
- `checkers_matches.py`, `checkers_matches2.py` — match drivers.
- `matches.jsonl`, `matches.log`, `matches2.log` — match records.
