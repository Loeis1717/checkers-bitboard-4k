# Tiny Checkers — Golfed Env Driver Report

Date: 2026-12-08 (WIB). Worker: Checkers Driver. USD 0. No submission made.
No API contacted. All work local (mock env on 127.0.0.1).

## Deliverables (in `engine/`)

| File | Bytes | Role |
|---|---|---|
| `driver_golfed.py` | **596** | The driver (concatenate after `checkers_golf_v2.py` into `main.py`) |
| `mock_env.py` | 12,756 | Mock env (local HTTP server implementing the verified protocol) |
| `test_driver.py` | 8,223 | Full verification suite (unit + mock e2e + targeted + resign) |
| `main_test.py` | 4,191 | Engine + driver concatenated (test build only) |
| `mock_log.jsonl` | — | Request log from the last test run (regenerated per run) |
| `DRIVER_REPORT.md` | — | This report |

## Headline numbers

- **Driver: 596 bytes** (target ≤550 — missed by 46 bytes; see §5).
- Engine `checkers_golf_v2.py`: 3,595 bytes.
- Concatenated `main.py`: **4,191 bytes vs the 4,096 cap — over by 95 bytes.**
  The fit budget for the driver against the current engine is 501 bytes.
  Closing the gap requires trimming the engine (out of scope for this task)
  and/or a further driver golf pass; §5 lists the concrete options and the
  trade-offs I declined.
- Verification: **ALL CHECKS PASSED** (full suite, `test_driver.py`, exit 0).

## 1. Driver design (what the 596 bytes do)

Stdlib only (`os`, `json`, `urllib.request`). Deterministic, no model calls,
no clock-based decisions. One POST helper, one square→algebraic function,
one inlined multi-jump path reconstruction, one game loop.

- `Q(p, d='{}')` — POSTs one JSON object to `MAKEFUN_ENV_URL + p`, returns
  the parsed JSON answer (`json.load` on the response object; positional
  `data` argument).
- `S(s)` — engine square → algebraic (`'%c%d' % (98+(s&3)*2-r%2, 8-r)`),
  verified identical to the sketch's `S()` on all 32 squares.
- Game loop — `while(k:=(g:=Q('/game'))['status'][0])!='d':`
  `done` → exit; `over` → `continue` (re-call `/game` for the next game);
  `your_move` → parse, search, move/resign.
- Position → bitboards — `for i in range(32)` over the 32-letter prefix:
  `'bBwW.'.index(t[i])` maps `b/B/w/W` to `P[0..3]` and `.` to a trash slot
  `P[4]` (so no `if` guard is needed); bit `1 << (28-i+i%4*2)`, i.e. engine
  square `s = 28-4*(p//4)+(p%4)`. Side to move from `t[33]`:
  `(t[33]<'c')*2-1` gives `+1` for black, `-1` for white.
- Engine call — `M = E().r(P, e)[0]` (fresh `E()` per move; `r()` is
  self-contained, so no state is lost; ~0.17 s/move average in the e2e run,
  well inside the 10 s/move limit).
- Path reconstruction (inlined, no separate `A()`) — starts at `z = S(f)`,
  then `while V|C-w:` walks the engine's `J` table: from the current square
  it takes the first jump whose jumped square is still in the captured set
  (`V>>y&1`) **and** whose landing square is empty in the current board
  (`~X>>l&1`, where `X = sum(P[:4])^1<<f^a^b^V` is the occupancy with the
  moving piece and already-captured pieces removed). The `else:` branch
  appends the destination `S(w)` and stops — this is what makes plain steps
  (`V == 0`) produce `from+to` (the sketch's `A()` returned only the
  from-square for steps — a bug, fixed here). The combined bit test
  `V>>y&~X>>l&1` was verified equivalent to the two separate tests on
  10,000 random bit patterns; the occupancy recomputation was verified
  against direct simulation on 2,000 random positions.
- Move/resign — `Q('/move', G+',"move":"%s"}'%z)` / `Q('/resign', G+'}')`
  with `G = '{"game":%d' % g['game']` (payload prefix shared by both calls).

**Name-collision rule (found by testing, §4):** the driver must not assign
to any of the engine's module-level names (`F W J A U v d c h m p o E`).
The first version used `m`, `v`, `c` as driver locals and crashed on the
second move (`TypeError: 'tuple' object is not callable` — `m` shadowed the
engine's `m(P,e)`). The driver now uses `M`, `V`, `C` for those three
locals; all other driver names (`Q S k g t P G i f w a b z l y`) were
checked not to collide.

## 2. Protocol compliance

Implemented exactly per the verified protocol in the task brief:

- Base URL from `os.environ['MAKEFUN_ENV_URL']` (read as `os.getenv(...)`).
- Every route is a POST of one JSON object; every answer is one JSON object.
- `/game {}` starts the next game (first call / first after a game ends);
  `{"status":"done",...}` ends the trial.
- `/move {"game": n, "move": "<move>"}` with the move as run-together
  algebraic squares (`c3d4`, `c3e5`, `a3c5e7`).
- `/resign {"game": n}` when the engine returns no move.
- `position` is parsed as 32 letters + `" <side> <plies>"` (side at index 33).
- `colour` is not used for the side to move; the position string is
  authoritative (they agree whenever `status == "your_move"`).

Assumptions / dependencies on the brief (not re-verified against a live env,
because no live env was contacted):
- `position` always carries the `" <side> <plies>"` suffix (the driver reads
  `t[33]`; a bare 32-char position would raise `IndexError`).
- `/game` while a game is in progress returns the current game (it does not
  start a new one); `/game` may return `status == "over"` once after a game
  ends (the driver handles both behaviours).
- Python ≥ 3.10 (the engine already requires `int.bit_count()`; the driver
  additionally uses the walrus operator, 3.8+).

**Deliberate omission — `legal_moves` cross-check.** The brief suggests
preferring a `legal_moves` entry matching from-square + captured set as a
defensive cross-check. I did **not** include it: the cheapest correct form
costs ~90–100 bytes (and the driver is already 46 bytes over its target),
and the reconstruction is instead proven correct by the mock, which checks
every emitted move string against an independent legal-move enumeration
(62/62 legal in the e2e run, plus 4 targeted multi-jump/step cases).
If the parent wants the cross-check anyway, it should be added at the cost
of ~95 bytes and the 4,096 gap grows accordingly.

## 3. Verification — exact results

Suite: `test_driver.py` (exit 0, **ALL CHECKS PASSED**). Mock: `mock_env.py`
(local HTTP server; house plays the real engine at 2,000 nodes; driver moves
validated against an **independent** legal-move DFS written from row/file
geometry, not from the engine's move generator).

| Check | Result |
|---|---|
| `S()` on all 32 squares vs reference | 32/32 identical |
| `S()` spot checks a1 / h8 / c3 / e5 | `a1` / `h8` / `c3` / `e5` — all correct |
| Position-string ↔ bitboard round-trip | **21/21 exact** (start + 20 random positions, 0 mismatches) |
| Mock DFS vs engine `m(P,e)` | **600/600** random positions agree; **600/600** king-heavy positions agree (0 divergences) |
| E2E full trial, 2 games (driver black, then white) | driver rc 0, trial reached `done`, `over` served 2× (continue branch exercised) |
| E2E driver moves | **62 moves, 62 legal, 0 illegal**, 1 multi-jump; 66 `/game`, 62 `/move`, 0 `/resign`; 10.8 s wall; sample `c3b4, b4d6, a3b4, g3e5, e3c5, d2e3` |
| Targeted double jump | `c3e5g7` — exact, legal, rc 0 |
| Targeted king triple jump | `d4f6d8b6` — exact, legal, rc 0 |
| Targeted crowning jump | `b6d8` — exact, legal, rc 0 |
| Targeted plain step | `c3d4` — legal (one of `c3b4`/`c3d4`), rc 0 |
| Resign (position with no legal move) | exactly 1 `/resign`, 0 `/move`, trial reached `done`, rc 0 |

## 4. Bugs found and fixed during verification

1. **Driver shadowed engine globals (driver bug, critical).** First version
   used `m`, `v`, `c` as locals; after the first move, `E().r()` crashed
   (`m` was now a move tuple, not the engine's `m(P,e)`). Fixed by renaming
   to `M`, `V`, `C` (0 bytes). The targeted single-move trials initially
   passed their move checks but exited rc 1 — this is what exposed it; the
   suite now asserts rc 0 on every trial.
2. **Mock DFS king-crowning bug (mock bug, not driver).** The mock's jump
   DFS recomputed "is king" from the original king bitboard at the *current*
   square, so a king jumping through a crowning square (`l < 4` for black)
   was wrongly treated as a crowning man and its sequence was cut short
   (`d4f6d8` instead of `d4f6d8b6`). Fixed by carrying king status from the
   jump's starting square. The DFS now agrees with the engine on 1,200/1,200
   positions (600 random + 600 king-heavy).
3. **Mock `Game.__init__` ordering bug (mock bug, not driver).** `self.clock`
   was set after the white-game house opening move, so constructing game 2
   raised `AttributeError` and the driver got `RemoteDisconnected`. Fixed by
   initialising `clock` before the opening move.

## 5. Size — why 596, and how to close the 95-byte gap

Golfing applied: lambda `Q`, walrus loop header, `'%c%d'` formatting,
`98+(s&3)*2-r%2`, `range(32)` conversion, trash slot `P[4]` for `.`,
occupancy recomputed from the captured set (no `O` variable), combined bit
test `V>>y&~X>>l&1`, shared `G` payload prefix, fresh `E()` per move
(no `N=E()` line), `while V|C-w` step handling, `(t[33]<'c')*2-1` side test.
Each trick was verified by unit test or by the e2e run.

Remaining gap: driver 596 vs 550 target (46 over); concatenated 4,191 vs
4,096 cap (95 over). Options, in order of preference:

1. **Trim the engine** (separate workstream): the engine needs −95 bytes
   for the current driver to fit, or −49 bytes for a 550-byte driver to fit.
2. **Drop the landing-empty check** in the path reconstruction: saves
   ~19 bytes but risks emitting an illegal move when a multi-jump has two
   candidate jumps from one square and the first has an occupied landing.
   **Not recommended** — correctness first; and it alone does not reach 550.
3. **Add the `legal_moves` cross-check**: costs ~+95 bytes; only worth it
   if the parent values the extra defence over the byte budget.
4. Accept the 95-byte overage and rely on engine golfing (option 1).

## 6. Notes for the parent / owner

- Nothing was submitted, no account or API was touched, USD 0.
  No submission was made for this competition; the kit security review
  per entry is still mandatory before any build.
- The driver is ready to concatenate: `cat checkers_golf_v2.py
  driver_golfed.py > main.py` (4,191 bytes — over cap until §5 is resolved).
- Re-run verification any time with `python3 test_driver.py` in
  `engine/` (takes ~15 s; mock on 127.0.0.1:8471).
