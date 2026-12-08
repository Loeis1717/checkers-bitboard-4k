#!/usr/bin/env python3
"""Tiny Checkers engine v2 — bitboard rewrite of checkers_engine.py.

Same rules (English draughts per the make.fun text: compulsory capture,
multi-jumps, crowning ends the move, men capture in all diagonal directions,
kings move one diagonal step, no-move loses, 40 quiet plies / 400 plies
draw). Same move semantics, but:

* Board = 4 bitboards over the 32 dark squares (rm, rk, bm, bk as ints).
  Move gen / apply are pure integer ops — no 64-element list copies.
* Search: negamax alpha-beta with a *correct* transposition table
  (EXACT/LOWER/UPPER flags + TT move), 2 killer moves per ply, history
  heuristic, capture-first (MVV-LVA) ordering, capture-only quiescence,
  iterative deepening under a fixed node budget (deterministic: no clock).
* Eval: material + piece-square tables (advancement, back-rank guard,
  king centralisation), precomputed per square.

Move representation: (frm, to, cap_m, cap_k, crown, was_king) where cap_m /
cap_k are bitboards of captured enemy men / kings. A move is fully
described by this tuple; the game driver applies it with pure bit ops.

Validation: perft counts and move lists are cross-checked against the
64-square engine in checkers_engine.py (see checkers_bb_validate.py).
"""
import time

# --- 32-square board -------------------------------------------------------
# square s: row r = s>>2, within-row k = s&3; col c = 2k+1 (r even) or 2k (r odd)
SQ_RC = []
RC_SQ = {}
for _s in range(32):
    _r, _k = _s >> 2, _s & 3
    _c = 2 * _k + 1 if _r % 2 == 0 else 2 * _k
    SQ_RC.append((_r, _c))
    RC_SQ[(_r, _c)] = _s
# 180-degree rotation maps dark squares to dark squares and swaps the
# players' perspectives (a vertical flip would land on light squares).
MIRROR = [RC_SQ[(7 - r, 7 - c)] for (r, c) in SQ_RC]
ROW = [r for (r, c) in SQ_RC]


def _sq(r, c):
    return RC_SQ.get((r, c), -1)


# quiet-move targets and jump (landing, jumped) pairs per square
QUIET_RM = [[] for _ in range(32)]   # red man: forward = row - 1
QUIET_BM = [[] for _ in range(32)]   # black man: forward = row + 1
QUIET_K = [[] for _ in range(32)]    # king: all four diagonals, one step
JUMPS = [[] for _ in range(32)]      # (landing, jumped) for all 4 diagonals
for s in range(32):
    r, c = SQ_RC[s]
    for dr, dc in ((-1, -1), (-1, 1), (1, -1), (1, 1)):
        t = _sq(r + dr, c + dc)
        if t >= 0:
            QUIET_K[s].append(t)
            if dr == -1:
                QUIET_RM[s].append(t)
            else:
                QUIET_BM[s].append(t)
        land = _sq(r + 2 * dr, c + 2 * dc)
        mid = _sq(r + dr, c + dc)
        if land >= 0 and mid >= 0:
            JUMPS[s].append((land, mid))

# --- evaluation ------------------------------------------------------------
# PSTs from red's perspective; black uses the mirrored square, negated.
PST_RM = [0] * 32
PST_RK = [0] * 32
for s in range(32):
    r, c = SQ_RC[s]
    PST_RM[s] = 100 + (7 - r) * 4 + (6 if r == 7 else 0)  # adv + back-rank
    PST_RK[s] = 300 + int((3 - abs(3.5 - c) - abs(3.5 - r)) * 2)
PST_BM = [-PST_RM[MIRROR[s]] for s in range(32)]
PST_BK = [-PST_RK[MIRROR[s]] for s in range(32)]


def evaluate(rm, rk, bm, bk):
    s = 0
    bb = rm
    while bb:
        lsb = bb & -bb
        s += PST_RM[lsb.bit_length() - 1]
        bb ^= lsb
    bb = rk
    while bb:
        lsb = bb & -bb
        s += PST_RK[lsb.bit_length() - 1]
        bb ^= lsb
    bb = bm
    while bb:
        lsb = bb & -bb
        s += PST_BM[lsb.bit_length() - 1]
        bb ^= lsb
    bb = bk
    while bb:
        lsb = bb & -bb
        s += PST_BK[lsb.bit_length() - 1]
        bb ^= lsb
    return s


def start_bitboards():
    rm = rk = bm = bk = 0
    for s in range(32):
        r, _c = SQ_RC[s]
        if r < 3:
            bm |= 1 << s
        elif r > 4:
            rm |= 1 << s
    return rm, rk, bm, bk


# --- move generation -------------------------------------------------------
def _jump_dfs(cur, frm, rm, rk, bm, bk, side, cap_m, cap_k, was_king, out):
    """Recursive multi-jump generation. Bitboards describe the position
    with the jumping piece already on `cur` and captured pieces removed.
    Appends completed moves (frm, to, cap_m, cap_k, crown, was_king)."""
    occ = rm | rk | bm | bk
    em, ek = (bm, bk) if side > 0 else (rm, rk)
    moved = False
    for land, mid in JUMPS[cur]:
        if (occ >> land) & 1:
            continue
        midbit = 1 << mid
        if em & midbit:
            cm, ck = midbit, 0
        elif ek & midbit:
            cm, ck = 0, midbit
        else:
            continue
        # boards after this jump leg
        if side > 0:
            nrm, nrk = rm, rk
            if was_king:
                nrk = rk ^ (1 << cur) ^ (1 << land)
            else:
                nrm = rm ^ (1 << cur) ^ (1 << land)
            nbm, nbk = bm & ~midbit, bk & ~midbit
        else:
            nbm, nbk = bm, bk
            if was_king:
                nbk = bk ^ (1 << cur) ^ (1 << land)
            else:
                nbm = bm ^ (1 << cur) ^ (1 << land)
            nrm, nrk = rm & ~midbit, rk & ~midbit
        crown = (side > 0 and ROW[land] == 0) or (side < 0 and ROW[land] == 7)
        if crown and not was_king:
            # a MAN reaching the far row is crowned and the move ends there
            out.append((frm, land, cap_m | cm, cap_k | ck, True, was_king))
        else:
            # kings keep chaining (landing on the far row does not stop a
            # king — only crowning a man ends the move)
            _jump_dfs(land, frm, nrm, nrk, nbm, nbk, side,
                      cap_m | cm, cap_k | ck, was_king, out)
        moved = True
    if not moved and (cap_m | cap_k):
        out.append((frm, cur, cap_m, cap_k, False, was_king))


def gen_captures(rm, rk, bm, bk, side):
    out = []
    own_m, own_k = (rm, rk) if side > 0 else (bm, bk)
    pieces = own_m | own_k
    while pieces:
        lsb = pieces & -pieces
        s = lsb.bit_length() - 1
        pieces ^= lsb
        _jump_dfs(s, s, rm, rk, bm, bk, side, 0, 0,
                  bool(own_k & lsb), out)
    return out


def gen_quiets(rm, rk, bm, bk, side):
    out = []
    occ = rm | rk | bm | bk
    own_m, own_k = (rm, rk) if side > 0 else (bm, bk)
    qman = QUIET_RM if side > 0 else QUIET_BM
    last_row = 0 if side > 0 else 7
    bb = own_m
    while bb:
        lsb = bb & -bb
        s = lsb.bit_length() - 1
        bb ^= lsb
        for t in qman[s]:
            if not (occ >> t) & 1:
                out.append((s, t, 0, 0, ROW[t] == last_row, False))
    bb = own_k
    while bb:
        lsb = bb & -bb
        s = lsb.bit_length() - 1
        bb ^= lsb
        for t in QUIET_K[s]:
            if not (occ >> t) & 1:
                out.append((s, t, 0, 0, False, True))
    return out


def gen_moves(rm, rk, bm, bk, side):
    caps = gen_captures(rm, rk, bm, bk, side)
    return caps if caps else gen_quiets(rm, rk, bm, bk, side)


def apply_move(rm, rk, bm, bk, side, mv):
    """Return new bitboards after move mv (no validation)."""
    frm, to, cap_m, cap_k, crown, was_king = mv
    fbit, tbit = 1 << frm, 1 << to
    if side > 0:
        if was_king:
            rk ^= fbit | tbit
        elif crown:
            rm ^= fbit
            rk |= tbit
        else:
            rm ^= fbit | tbit
        bm &= ~cap_m
        bk &= ~cap_k
    else:
        if was_king:
            bk ^= fbit | tbit
        elif crown:
            bm ^= fbit
            bk |= tbit
        else:
            bm ^= fbit | tbit
        rm &= ~cap_m
        rk &= ~cap_k
    return rm, rk, bm, bk


# --- search ----------------------------------------------------------------
EXACT, LOWER, UPPER = 0, 1, 2
MATE = 100000


def _order_key(mv, tt_move, killers, history, side):
    frm, to, cap_m, cap_k, _crown, _wk = mv
    if tt_move is not None and frm == tt_move[0] and to == tt_move[1]:
        return -10 ** 7
    sc = 0
    if cap_m | cap_k:
        # MVV-LVA: captured value (king 300, man 100)
        vic = 0
        cm = cap_m
        while cm:
            cm &= cm - 1
            vic += 100
        ck = cap_k
        while ck:
            ck &= ck - 1
            vic += 300
        sc -= vic * 10
    elif killers and (frm, to) in killers:
        sc -= 10 ** 5
    else:
        sc -= history[0 if side > 0 else 1][frm][to]
    return sc


class BBEngine:
    def __init__(self, max_nodes=50000, max_depth=14):
        self.max_nodes = max_nodes
        self.max_depth = max_depth
        self.nodes = 0
        self.tt = {}
        self.killers = [[None, None] for _ in range(256)]
        self.history = [[[0] * 32 for _ in range(32)] for _ in range(2)]
        self.qnodes = 0

    # -- public ------------------------------------------------------------
    def search_root(self, rm, rk, bm, bk, side):
        """Iterative deepening under a fixed node budget. Returns
        (best_move, score, depth_reached, nodes)."""
        self.nodes = 0
        self.tt = {}
        self.killers = [[None, None] for _ in range(256)]
        self.history = [[[0] * 32 for _ in range(32)] for _ in range(2)]
        moves = gen_moves(rm, rk, bm, bk, side)
        if not moves:
            return None, -MATE, 0, 0
        best, best_sc = moves[0], -10 ** 9
        depth_reached = 0
        for depth in range(2, self.max_depth + 1, 2):
            if self.nodes >= self.max_nodes:
                break
            alpha = -10 ** 9
            cur_best, cur_sc = None, -10 ** 9
            ordered = sorted(moves, key=lambda m: _order_key(
                m, None, None, self.history, side))
            completed = True
            for mv in ordered:
                nrm, nrk, nbm, nbk = apply_move(rm, rk, bm, bk, side, mv)
                sc = -self._negamax(nrm, nrk, nbm, nbk, -side, depth - 1,
                                    -10 ** 9, -alpha, 1)
                if self.nodes >= self.max_nodes:
                    completed = False
                    break
                if sc > cur_sc:
                    cur_sc, cur_best = sc, mv
                if sc > alpha:
                    alpha = sc
            if not completed:
                # partial iteration: its best move is not trustworthy
                # (some root moves were never searched at this depth)
                break
            if cur_best is not None:
                best, best_sc = cur_best, cur_sc
                depth_reached = depth
            if best_sc >= MATE - 1000 or best_sc <= -MATE + 1000:
                break
        return best, best_sc, depth_reached, self.nodes

    # -- internals ---------------------------------------------------------
    def _tt_key(self, rm, rk, bm, bk, side):
        return (rm | (rk << 32) | (bm << 64) | (bk << 96)
                | (0 if side > 0 else (1 << 128)))

    def _negamax(self, rm, rk, bm, bk, side, depth, alpha, beta, ply):
        self.nodes += 1
        if self.nodes >= self.max_nodes:
            return evaluate(rm, rk, bm, bk) * side
        key = self._tt_key(rm, rk, bm, bk, side)
        tt_move = None
        hit = self.tt.get(key)
        if hit is not None:
            flag, val, d, mv = hit
            if d >= depth:
                if flag == EXACT:
                    return val
                if flag == LOWER and val >= beta:
                    return val
                if flag == UPPER and val <= alpha:
                    return val
            tt_move = mv
        if depth <= 0:
            v = self._quiesce(rm, rk, bm, bk, side, alpha, beta)
            return v
        moves = gen_moves(rm, rk, bm, bk, side)
        if not moves:
            return -MATE + ply
        orig_alpha = alpha
        killers = self.killers[ply] if ply < 256 else [None, None]
        moves.sort(key=lambda m: _order_key(m, tt_move, killers,
                                            self.history, side))
        best = -10 ** 9
        best_mv = None
        for mv in moves:
            nrm, nrk, nbm, nbk = apply_move(rm, rk, bm, bk, side, mv)
            sc = -self._negamax(nrm, nrk, nbm, nbk, -side, depth - 1,
                                -beta, -alpha, ply + 1)
            if sc > best:
                best, best_mv = sc, mv
            if best > alpha:
                alpha = best
            if alpha >= beta or self.nodes >= self.max_nodes:
                break
        # store in TT — but NOT if the node budget truncated this subtree:
        # a truncated value is not a valid bound and would corrupt later
        # searches (the TT persists across iterative-deepening iterations)
        if self.nodes >= self.max_nodes:
            return best
        if best <= orig_alpha:
            flag = UPPER
        elif best >= beta:
            flag = LOWER
        else:
            flag = EXACT
        self.tt[key] = (flag, best, depth, best_mv)
        # killer / history updates on cutoff
        if flag == LOWER and best_mv is not None and ply < 256:
            frm, to = best_mv[0], best_mv[1]
            if not (best_mv[2] | best_mv[3]):  # quiet move only
                k = self.killers[ply]
                if k[0] != (frm, to):
                    k[1] = k[0]
                    k[0] = (frm, to)
                self.history[0 if side > 0 else 1][frm][to] += depth * depth
        return best

    def _quiesce(self, rm, rk, bm, bk, side, alpha, beta):
        self.nodes += 1
        self.qnodes += 1
        if self.nodes >= self.max_nodes:
            return evaluate(rm, rk, bm, bk) * side
        stand = evaluate(rm, rk, bm, bk) * side
        if stand >= beta:
            return beta
        if stand > alpha:
            alpha = stand
        moves = gen_captures(rm, rk, bm, bk, side)
        moves.sort(key=lambda m: _order_key(m, None, None, self.history,
                                            side))
        for mv in moves:
            nrm, nrk, nbm, nbk = apply_move(rm, rk, bm, bk, side, mv)
            sc = -self._quiesce(nrm, nrk, nbm, nbk, -side, -beta, -alpha)
            if sc > alpha:
                alpha = sc
            if alpha >= beta or self.nodes >= self.max_nodes:
                break
        return alpha


# --- conversion to/from the 64-square engine -------------------------------
SQ64_TO_32 = {}
for s in range(32):
    r, c = SQ_RC[s]
    SQ64_TO_32[r * 8 + c] = s


def board64_to_bb(b):
    rm = rk = bm = bk = 0
    for sq64, p in enumerate(b):
        if p == 0:
            continue
        s = SQ64_TO_32[sq64]
        if p == 1:
            rm |= 1 << s
        elif p == 2:
            rk |= 1 << s
        elif p == -1:
            bm |= 1 << s
        else:
            bk |= 1 << s
    return rm, rk, bm, bk


def bb_to_board64(rm, rk, bm, bk):
    b = [0] * 64
    for s in range(32):
        r, c = SQ_RC[s]
        bit = 1 << s
        if rm & bit:
            b[r * 8 + c] = 1
        elif rk & bit:
            b[r * 8 + c] = 2
        elif bm & bit:
            b[r * 8 + c] = -1
        elif bk & bit:
            b[r * 8 + c] = -2
    return b


def move64_to_bb(mv64):
    """Convert an old-engine move (tuple of 64-squares) to bitboard form."""
    path32 = tuple(SQ64_TO_32[s] for s in mv64)
    cap_m = cap_k = 0
    # captured pieces are the midpoints of jump legs; determine type from
    # the board is the caller's job — here we only mark the squares; the
    # caller (match driver) resolves types from the pre-move bitboards.
    caps = []
    for a, z in zip(path32, path32[1:]):
        if abs(z - a) >= 7:
            ra, ca = SQ_RC[a]
            rz, cz = SQ_RC[z]
            caps.append(RC_SQ[((ra + rz) // 2, (ca + cz) // 2)])
    return path32, caps


# --- game driver on bitboards ----------------------------------------------
def play_game_bb(red, black, max_plies=400, rng=None, ballot_plies=3):
    """red/black: callables (rm, rk, bm, bk, side) -> move tuple (bitboard
    form). Returns +1 red win, -1 black win, 0 draw. First `ballot_plies`
    plies are random legal moves."""
    rm, rk, bm, bk = start_bitboards()
    side = 1
    quiet = 0
    for _ply in range(max_plies):
        moves = gen_moves(rm, rk, bm, bk, side)
        if not moves:
            return -side
        if ballot_plies and _ply < ballot_plies and rng is not None:
            mv = rng.choice(moves)
        else:
            mv = (red if side > 0 else black)(rm, rk, bm, bk, side)
            if mv is None:
                return -side
        was_capture = bool(mv[2] | mv[3])
        rm, rk, bm, bk = apply_move(rm, rk, bm, bk, side, mv)
        quiet = 0 if was_capture else quiet + 1
        if quiet >= 40:
            return 0
        side = -side
    return 0
