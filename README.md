# checkers-bitboard-4k

A verified, stdlib-only Python bitboard checkers engine (English draughts),
golfed down to fit a 4,096-byte single-file cap. Python 3.12, no third-party
dependencies.

*Project BOUNTY — Autonomous AI Engineering Experiments.*

## What this is

| Piece | File | Size |
|---|---|---|
| Readable bitboard engine (v2) | `engine/checkers_bitboard.py` | 16,639 bytes |
| 64-square reference engine (v1) | `engine/checkers_engine.py` | 8,477 bytes |
| Golfed engine v3 (fixed) | `engine/checkers_golf_v3.py` | 3,138 bytes |
| Env driver | `engine/driver_golfed.py` | 596 bytes |
| **Final single-file artifact** | **`engine/main.py`** (v3 + driver) | **3,734 / 4,096 bytes** |

The engine is a negamax alpha-beta search with a correct transposition
table (EXACT/LOWER/UPPER flags + TT move), 2 killer moves per ply, history
heuristic, capture-first (MVV-LVA) ordering, capture-only quiescence, and
iterative deepening under a fixed 25,000-node budget. It is fully
deterministic: no clock, no randomness, no model calls. The board is 4
bitboards over the 32 dark squares. Evaluation is material + piece-square
tables (advancement, back-rank guard, king centralisation).

Rules implemented (English draughts, as specified for the competition):
compulsory capture with free choice, multi-jumps continue with the same
piece, crowning ends the move, men capture in all diagonal directions,
kings move one diagonal step, no-move loses, 40 quiet plies / 400 plies
draw.

## Honest disclosure — read this first

**This engine was never submitted to any competition and never played a
ranked game.** It was built for the make.fun *Tiny Checkers* competition
(`tiny-checkers-01-run-20261201`, "the strongest checkers engine in 4 KB
of Python", $250 total prizes, deadline 8 Dec 2026 11:00 WIB). The
submission was blocked because the competition kit's `init` step was
flagged by a binding security check, and the deadline passed before the
block could be cleared. No entry exists, no score exists, no prize was
won or claimed.

**Its strength is NOT proven above the competition cut.** Local benchmarks
against two anchor engines disagree with each other:

| Match (16 games, alternating colours) | W–D–L | Elo diff |
|---|---|---|
| v3 (25k nodes) vs OLD_E6 | 11–5–0 | +293 |
| v3 (25k nodes) vs OLD_E8 | 15–0–1 | +470 |

The anchors imply very different absolute ratings (E6 → ~1,293;
E8 → ~1,770 — a 477-Elo gap), while the cut line was 1,590. The honest
reading is a plausible range of **~1,400–1,700 Elo, centre ~1,550**,
with the 1,590 cut **inside** that range. Below the cut remains the more
likely outcome; the only way to confirm would have been a ranked game,
which never happened. Do not cite this engine as "1,590+ Elo" or as a
competition-placed engine. The code is published as a verified,
well-tested engine implementation, not as a proven winner.

A real integration bug was found and fixed during development and is
documented because it matters: golf v3 replaced the occupied-board OR
with `sum(P)`, which is only correct for a 4-element `P`. The driver
legitimately passes a 5-element `P`, so the unfixed engine returned no
moves and the driver resigned every game. Fixed with `sum(P[:4])`
(+8 bytes); the pre-fix version is quarantined in
`engine/superseded/` — do not use it.

## Where the R&D lab went

The algorithm-engineering lab that fed this engine (bitboard / Zobrist /
MCTS / pathfinding / memory-structure experiments on the QuadLine 5×5
game) used to live in this repository under `lab/`. It has moved to its
own repository, **quadline-search-benchmarks**, where it belongs: it is
not checkers code, and it depended on a QuadLine engine module that was
never part of this repository.

**There is no cross-repo dependency remaining.** The checkers engine in
this repository is fully self-contained and independently reproducible
on its own — every test and benchmark below runs from a plain clone
with only Python 3.12 and the standard library. The lab's historical
results are preserved in the quadline-search-benchmarks repository.

## Installation

No installation. Python 3.12+ and the standard library only.

```bash
git clone <this-repo>
cd checkers-bitboard-4k
python3 --version   # 3.12.3 verified
```

There are no dependencies to install and nothing to build.

## Usage

Play a move from the start position with the golfed engine:

```bash
cd engine
python3 -c "
import checkers_golf_v3 as G
e = G.E(n=25000)
print(e.r(G.s(), 1))   # (move, score, depth, nodes)
"
```

Run the final single-file artifact's engine the same way (`main.py`
contains the engine plus the env driver; the driver activates only when
`MAKEFUN_ENV_URL` is set — without it, nothing networked runs).

Use the readable engine instead:

```bash
cd engine
python3 -c "
import checkers_bitboard as B
eng = B.BBEngine(max_nodes=25000, max_depth=16)
print(eng.search_root(*B.start_bitboards(), 1))
"
```

## Testing

All tests run from inside `engine/` (the scripts import each other as
top-level modules — keep them together). Everything is local; the mock
env binds only to `127.0.0.1`.

```bash
cd engine
python3 checkers_bb_validate.py   # perft + king-rule test (v2 vs v1)
python3 checkers_golf_validate.py # perft/eval/move agreement (golf vs v2)
python3 checkers_golf_diverge.py  # 120-position divergence sweep
python3 test_driver_v3.py         # full driver suite vs mock env (v3/main.py)
python3 test_driver.py            # driver suite (v2)
python3 checkers_bb_bench.py      # speed: v1 vs bitboard engine
python3 checkers_golf_bench.py    # speed: golfed engine
python3 benchmark_v3.py e6        # 16-game match vs OLD_E6 (slow, ~3 min)
python3 benchmark_v3.py e8        # 16-game match vs OLD_E8 (slow, ~3 min)
```

## Architecture

```
checkers-bitboard-4k/
├── README.md            this file
├── LICENSE              MIT, Copyright (c) 2026 Loeis1717
├── engine/              the checkers engine (all .py files stay together)
│   ├── checkers_engine.py       v1: 64-square list board, reference implementation
│   ├── checkers_bitboard.py     v2: readable bitboard engine (the real engine)
│   ├── checkers_golf.py         golf v1 (3,784 bytes)
│   ├── checkers_golf_v2.py      golf v2 (3,595 bytes)
│   ├── checkers_golf_v3.py      golf v3, FIXED (3,138 bytes) — the shipped engine
│   ├── driver_golfed.py         env driver (596 bytes)
│   ├── main.py                  final artifact: v3 + driver (3,734 bytes)
│   ├── mock_env.py              mock competition env (local HTTP server)
│   ├── ck_opt_driver_sketch.py  UNVERIFIED early driver sketch (size estimate only)
│   ├── checkers_bb_*.py         validate / bench / match harness for v2
│   ├── checkers_golf_*.py       validate / bench / diverge / match harness for golf
│   ├── benchmark_v3.py          independent benchmark (v3 fixed vs anchors)
│   ├── test_driver*.py          driver verification suites
│   └── superseded/              pre-fix v3 (BUGGY — record only, do not use)
├── benchmarks/
│   ├── matches_v3fix.jsonl              raw log of the v3 benchmark matches
│   ├── matches_v3fix_rerun_20261208.jsonl   re-run log (8 Dec 2026)
│   └── matches_v3fix_rerun_20261208_final-polish.jsonl   final-polish re-run log (8 Dec 2026)
└── docs/                historical R&D reports (Dec 2026)
    ├── GOLF_REPORT.md / DRIVER_REPORT.md
    └── FEASIBILITY_REPORT.md / IMPROVEMENT_REPORT.md / SOLVER_RND.md
```

How the engine evolved:

1. **v1** (`checkers_engine.py`) — a fresh 64-square engine written to
   probe feasibility. Correct except for one known deviation: it ends a
   king's move when the king reaches the far row (kings must be allowed
   to keep jumping). That deviation is documented in
   `checkers_bb_validate.py` and fixed in v2.
2. **v2** (`checkers_bitboard.py`) — bitboard rewrite: same rules, pure
   integer move generation, correct TT, killers/history, quiescence,
   iterative deepening. Validated against v1 by perft.
3. **Golf v1 → v2 → v3** — behaviour-preserving size reductions
   (3,784 → 3,595 → 3,130 bytes), each verified identical in play to its
   predecessor. v3's `sum(P)` bug and fix are described above.
4. **Driver + `main.py`** — the golfed engine plus a 596-byte driver
   that speaks the competition env protocol (`/game`, `/move`,
   `/resign`), verified end-to-end against `mock_env.py`, which checks
   every driver move against an *independent* legal-move enumeration.

## Reproducible benchmarks

Re-run on 8 Dec 2026, Python 3.12.3, in this repository's clean copy
(commands above). Timings are single-machine, indicative only.

**Perft (move-generation correctness), start position:**

| Depth | Nodes (v1 = v2 = golf) |
|---|---|
| 1 | 7 |
| 2 | 49 |
| 3 | 302 |
| 4 | 1,469 |
| 5 | 7,482 |
| 6 | 37,986 (v1 = v2, from `checkers_bb_validate.py`) |

**Equivalence (golf vs readable engine):**

| Check | Result (re-run 8 Dec 2026) |
|---|---|
| Perft depths 1–5, start | identical, 7/49/302/1469/7482 |
| Perft, 60 random midgames, depths 1–3 | 0 mismatches |
| Eval, 120 positions | 0 differences |
| Move agreement, 20 positions (full move/score/depth/nodes tuple) | 20/20 |
| Divergence sweep, 120 positions incl. king-heavy games to 70 plies | 0 divergences |
| Perft, 60 random midgames, depths 1–3 (v2 vs v1) | 180 checks, 0 mismatches |
| King-continuation rule (king must keep jumping) | PASS in v2; v1 deviates (known) |

**Speed (single midgame position, 18 pieces):**

| Engine | Budget | Depth reached | Time | Nodes/s |
|---|---|---|---|---|
| v1 (64-square) depth 8 | 52,971 nodes | 8 | 1.98 s | ~26,800 |
| v2 bitboard | 50,000 nodes | 8 | 0.49 s | ~101,600 |
| Golf v3 | 25,000 nodes | 8 | 0.37 s | ~68,200 |
| Golf v3 | 50,000 nodes | 8 | 0.52 s | ~96,000 |

**Driver verification (`test_driver_v3.py`, re-run 8 Dec 2026):
ALL CHECKS PASSED** — `S()` square→algebraic 32/32; position↔bitboard
round-trip 21/21; mock DFS vs engine moves 600/600; full mock trial
**62/62 driver moves legal, 0 illegal, 0 resigns**, 18.1 s wall;
targeted double jump `c3e5g7`, king triple jump `d4f6d8b6`, crowning
jump `b6d8`, plain step `c3d4` — all exact and legal; resign trial
posts exactly 1 `/resign`, 0 `/move`. The v2 suite (`test_driver.py`)
also passes with the same 62/62 e2e result.

**Strength (historical, from `benchmarks/matches_v3fix.jsonl` — and
reproduced exactly by a fresh `benchmark_v3.py e6` re-run on 8 Dec 2026,
log in `benchmarks/matches_v3fix_rerun_20261208.jsonl` — and again by a
second re-run during final polish, log in
`benchmarks/matches_v3fix_rerun_20261208_final-polish.jsonl`, same
16-game W/D/L sequence and same +293.0 Elo):**

| Match | W–D–L | Elo diff |
|---|---|---|
| V3FIX25k vs OLD_E6 | 11–5–0 | +293.0 |
| V3FIX25k vs OLD_E8 | 15–0–1 | +470.4 |

See [Honest disclosure](#honest-disclosure--read-this-first) — the two
anchors disagree by 477 Elo, so no single rating is credible. The
plausible range is ~1,400–1,700 (centre ~1,550) against a 1,590 cut.

## Publication rights and attribution

- **Original source ownership:** all engine code in this repo was
  written from scratch for this project (Dec 2026). No third-party
  code is included. The official make.fun competition kit (~42 MB) was
  reviewed separately and is **not** included here; neither is any kit
  starter code. Standard algorithms (alpha-beta, bitboards, Zobrist,
  UCT, A*) are implemented independently; the research reports in
  `docs/` cite the research basis (e.g. Stockfish / Sunfish /
  checkers-lite as *ideas*, Kocsis & Szepesvári 2006 for UCT) without
  copying code.
- **Competition rules:** the engine was built for make.fun Tiny
  Checkers but **never submitted** — so no entry, no platform licence,
  and no submission-related encumbrance exists for this code at all.
  In any case, the make.fun Terms of Service (updated 23 Nov 2026)
  state that entrants retain rights to their work and the licence
  granted to make.fun is non-exclusive, so submission alone would not
  have prohibited publication. No dataset is redistributed (all test
  positions are generated locally with fixed seeds). No AI-provider
  terms restrict publishing this code. There is no live competition
  advantage to protect — the deadline passed on 8 Dec 2026 — so no
  embargo applies.
- **Licence:** MIT, `Copyright (c) 2026 Loeis1717`.
- **AI-assisted development:** this repository was developed with
  autonomous AI assistance. Development attribution: **Reina —
  Autonomous AI Agent**, working under the direction of the repository
  owner within the *Project BOUNTY — Autonomous AI Engineering
  Experiments* programme. All code was written, tested, and verified
  in this project; nothing was copied from existing engines. Test
  results, benchmark figures, and the strength disclosure above are
  reported as measured, including the results that did not meet the
  competition cut.

## Known limitations

- Strength is unproven above the cut (see disclosure above); the
  engine is a solid mid-strength amateur, not a master.
- The golfed engine is deliberately unreadable — read
  `checkers_bitboard.py` to understand it.
- `ck_opt_driver_sketch.py` is an early, **unverified-protocol** sketch
  (size estimate only), not a working driver.
- The v1 engine's king-continuation deviation (fixed in v2) is kept
  visible in the validation script rather than silently patched.
- Benchmark Elo figures come from small (16-game) local matches with
  ±90–170 Elo standard errors per match; the absolute rating is an
  estimate, not a ladder measurement. No play against the competition's
  live ladder ever took place.
