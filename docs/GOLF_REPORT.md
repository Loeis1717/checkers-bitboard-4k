# Checkers Golf v3 — Report

- Source: `checkers_golf_v2.py` (3,595 bytes) → `checkers_golf_v3.py` (**3,130 bytes**)
- **Saved: 465 bytes** (target ≥300; target size ≤3,295 — met)
- No imports (unchanged). Public interface unchanged: class `E` (`.r(P,e)` → `(move, score, depth, nodes)`, `E(n=25000)`), top-level `F, W, J, A, U, v, d, c, h, m, p, o` same names/signatures. No search/eval/move-gen/budget changes.

## Golf techniques (behaviour-preserving only)

- Arithmetic/index rewrites: `F` bounds via `r>>3==0==c>>3`, `(c+r%2-1)//2`; `A` via `6*(s>27)`; `U` via `s>>2&1`; promotion test `0<=l-(e<0)*28<4`; side indices `2*(e<0)` / `2*(e>0)`; `Y[e<0]`; `abs(y)>=99000`.
- `sum(P)` for the occupied-board OR in `d`/`h` (the four bitboards are disjoint by construction, so sum == OR on all valid positions).
- Captures in `d`: `g=p&z; h=q&z` + `if not g|h: continue`; `[*P]` list copy; `o+=move,` append idiom.
- `c`: shared base index `b=2*(e<0)`; `k&l>0` (bool) for the king flag.
- `h`: men/kings loops merged into one loop over `((P[b],e<0,0),(P[b+1],2,1))`.
- `m`: single-expression `return c(P,e)or h(P,e)`; `p`: promotion/king branches merged via `Q[i+w]`; `o`: `(f,s)==t[:2]`.
- `v`: `zip(P,(A,U,A,U),(1,1,-1,-1))` + inline mirror index `(1-g)//2*31+g*(bit_length-1)`.
- `E`: `I=-10**9` constant; `[[None]*2 for _ in' '*256]` / `[[[0]*32 for _ in' '*32]for _ in'  ']`; `-10**5` for `-100000`; `if B!=None`; TT condition `F<1 or F==1 and V>=b or F>1 and V<=a`; `Y=self.Y` bound in `f`; `q` computes `s=v(P)*e` once.
- Rejected as unsafe: `1and` / `2for` digit-letter adjacency (SyntaxWarning in 3.12); float `-1e9` for scores.

## Verification (v3 vs v2, all at 25k nodes unless noted)

| Check | Result |
|---|---|
| Perft start, depths 1–5 | 7 / 49 / 302 / 1469 / 7482 — identical |
| Perft, 60 random midgames, depths 1–3 | 0 mismatches |
| Eval, 120 positions | 0 differences |
| Move agreement, 20 positions (full `(move, score, depth, nodes)` tuple) | 20/20 |
| Divergence sweep, 120 positions | 0 divergences |
| Tables `W, J, A, U` + signatures/defaults | identical |
| Mirror match, 4 games (both colours, 25k nodes) | v3 2 – 2 v2, 0 draws; red won in 51 plies in all 4 games (perfect mirror) |

USD 0. Nothing submitted, no API contacted.
