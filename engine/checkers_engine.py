#!/usr/bin/env python3
"""Tiny Checkers engine feasibility probe (written fresh for this study).

8x8 English draughts per the make.fun rules text: compulsory capture with
free choice, multi-jumps continue with the same piece, crowning ends the
move, men move forward / capture in all diagonal directions, kings move one
diagonal step, no-move loses, 40 plies without a capture or 400 plies draws.
Negamax alpha-beta + capture quiescence + transposition table + fixed node
budget (deterministic: never a clock). Stdlib only.
"""
import random
import time

EMPTY = 0
RM, RK = 1, 2      # red man / king  (red moves toward row 0)
BM, BK = -1, -2    # black man / king (black moves toward row 7)

DIRS = ((-1, -1), (-1, 1), (1, -1), (1, 1))

def start_board():
    b = [0] * 64
    for r in range(3):
        for c in range(8):
            if (r + c) % 2 == 1:
                b[r * 8 + c] = BM
    for r in range(5, 8):
        for c in range(8):
            if (r + c) % 2 == 1:
                b[r * 8 + c] = RM
    return b

def _jumps(b, sq, side, path, out):
    """Recursive multi-jump generation for the piece on sq. path = list of
    squares visited (start square first). Appends completed jump paths."""
    r, c = divmod(sq, 8)
    piece = b[sq]
    is_king = abs(piece) == 2
    fwd = -1 if side > 0 else 1
    moved = False
    for dr, dc in DIRS:
        # men capture in all four diagonal directions; only ordinary
        # (non-capturing) moves are forward-only (enforced in gen_moves)
        r1, c1 = r + dr, c + dc
        r2, c2 = r + 2 * dr, c + 2 * dc
        if not (0 <= r2 < 8 and 0 <= c2 < 8):
            continue
        mid = b[r1 * 8 + c1]
        if mid != 0 and (mid > 0) != (side > 0) and b[r2 * 8 + c2] == 0:
            # jump; crowning ends the move
            nb = list(b)
            nb[sq] = 0
            nb[r1 * 8 + c1] = 0
            crown = (r2 == 0 and side > 0) or (r2 == 7 and side < 0)
            nb[r2 * 8 + c2] = (RK if side > 0 else BK) if (is_king or crown) \
                else piece
            if crown:
                out.append(path + [r2 * 8 + c2])
            else:
                _jumps(nb, r2 * 8 + c2, side, path + [r2 * 8 + c2], out)
                moved = True
            moved = True
    if path and not moved and len(path) > 1:
        out.append(path)

def gen_moves(b, side):
    """Return list of moves; each move is a tuple of squares (start, ...end).
    Captures are compulsory: if any capture exists, only captures return."""
    caps = []
    for sq, p in enumerate(b):
        if p != 0 and (p > 0) == (side > 0):
            _jumps(b, sq, side, [sq], caps)
    if caps:
        return [tuple(m) for m in caps]
    moves = []
    for sq, p in enumerate(b):
        if p == 0 or (p > 0) != (side > 0):
            continue
        r, c = divmod(sq, 8)
        is_king = abs(p) == 2
        fwd = -1 if side > 0 else 1
        for dr, dc in DIRS:
            if not is_king and dr != fwd:
                continue
            r1, c1 = r + dr, c + dc
            if 0 <= r1 < 8 and 0 <= c1 < 8 and b[r1 * 8 + c1] == 0:
                moves.append((sq, r1 * 8 + c1))
    return moves

def do_move(b, mv, side):
    """Apply move (tuple of squares), return new board. Captures remove the
    jumped pieces (midpoint of each leg)."""
    nb = list(b)
    piece = nb[mv[0]]
    nb[mv[0]] = 0
    for a, z in zip(mv, mv[1:]):
        if abs(z - a) > 9:  # a jump leg
            mid = (a + z) // 2
            nb[mid] = 0
    end = mv[-1]
    r = end // 8
    if abs(piece) == 1 and ((side > 0 and r == 0) or (side < 0 and r == 7)):
        piece = RK if side > 0 else BK
    nb[end] = piece
    return nb

# --- evaluation ------------------------------------------------------------
# material man 100 / king 300 (checkers-lite scale), men get an advancement
# bonus, kings a small centralisation bonus.
ADV = [0, 1, 2, 3, 4, 5, 6, 7]  # per-row advancement for red (row 0 = home)
def evaluate(b):
    s = 0
    for sq, p in enumerate(b):
        if p == 0:
            continue
        r, c = divmod(sq, 8)
        if p == RM:
            v = 100 + (7 - r) * 4
        elif p == RK:
            v = 300 + (3 - abs(3.5 - c) - abs(3.5 - r)) * 2
        elif p == BM:
            v = -(100 + r * 4)
        else:
            v = -(300 + (3 - abs(3.5 - c) - abs(3.5 - r)) * 2)
        s += v
    return s

def _order_key(b, mv, side):
    # captures first, biggest victim first; then advancement
    if abs(mv[-1] - mv[0]) > 9:
        victim = 0
        for a, z in zip(mv, mv[1:]):
            if abs(z - a) > 9:
                victim += abs(b[(a + z) // 2])
        return -victim * 100
    return (mv[-1] // 8) if side > 0 else -(mv[-1] // 8)

class Engine:
    def __init__(self, max_nodes=25000):
        self.max_nodes = max_nodes
        self.nodes = 0
        self.tt = {}

    def search_root(self, b, side, depth):
        """Fixed-depth root search. Returns (best_move, score)."""
        self.nodes = 0
        self.tt = {}
        best, best_sc = None, -10 ** 9
        moves = gen_moves(b, side)
        if not moves:
            return None, -100000
        moves.sort(key=lambda m: _order_key(b, m, side))
        alpha = -10 ** 9
        for mv in moves:
            nb = do_move(b, mv, side)
            sc = -self._negamax(nb, -side, depth - 1, -10 ** 9, -alpha, 1)
            if self.nodes >= self.max_nodes:
                break
            if sc > best_sc:
                best_sc, best = sc, mv
            if sc > alpha:
                alpha = sc
        return best, best_sc

    def _negamax(self, b, side, depth, alpha, beta, ply):
        self.nodes += 1
        if self.nodes >= self.max_nodes:
            return evaluate(b) * side
        key = (tuple(b), side, depth)
        hit = self.tt.get(key)
        if hit is not None:
            return hit
        if depth <= 0:
            v = self._quiesce(b, side, alpha, beta)
            self.tt[key] = v
            return v
        moves = gen_moves(b, side)
        if not moves:
            return -100000 + ply
        moves.sort(key=lambda m: _order_key(b, m, side))
        best = -10 ** 9
        for mv in moves:
            nb = do_move(b, mv, side)
            sc = -self._negamax(nb, -side, depth - 1, -beta, -alpha, ply + 1)
            if sc > best:
                best = sc
            if best > alpha:
                alpha = best
            if alpha >= beta or self.nodes >= self.max_nodes:
                break
        self.tt[key] = best
        return best

    def _quiesce(self, b, side, alpha, beta):
        stand = evaluate(b) * side
        if stand >= beta:
            return beta
        if stand > alpha:
            alpha = stand
        moves = [m for m in gen_moves(b, side)
                 if abs(m[-1] - m[0]) > 9]
        moves.sort(key=lambda m: _order_key(b, m, side))
        for mv in moves:
            nb = do_move(b, mv, side)
            sc = -self._quiesce(nb, -side, -beta, -alpha)
            if sc > alpha:
                alpha = sc
            if alpha >= beta or self.nodes >= self.max_nodes:
                break
        return alpha

# --- game driver -----------------------------------------------------------
def play_game(red, black, max_plies=400, rng=None, ballot_plies=3):
    """red/black: callables (board, side) -> move. Returns +1 red win,
    -1 black win, 0 draw. First `ballot_plies` plies are random legal moves
    (a crude 3-move ballot)."""
    b = start_board()
    side = 1  # red to move first in this driver (colour assignment is what
    # matters for the match, not who moves first in real checkers)
    quiet = 0
    for ply in range(max_plies):
        moves = gen_moves(b, side)
        if not moves:
            return -side  # side to move has no move: loses
        if ballot_plies and ply < ballot_plies and rng is not None:
            mv = rng.choice(moves)
        else:
            mv = (red if side > 0 else black)(b, side)
            if mv is None:
                return -side
        was_capture = abs(mv[-1] - mv[0]) > 9
        b = do_move(b, mv, side)
        quiet = 0 if was_capture else quiet + 1
        if quiet >= 40:
            return 0
        side = -side
    return 0

def elo_diff(score, n):
    """Elo difference from a match score in [0,1] (logistic)."""
    if score <= 0:
        return -800.0
    if score >= 1:
        return 800.0
    import math
    return -400.0 * math.log10(1.0 / score - 1.0)
