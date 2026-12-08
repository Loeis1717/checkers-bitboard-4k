#!/usr/bin/env python3
"""Validate checkers_bitboard.py against checkers_engine.py (64-square).

* perft counts from the start position and from random midgame positions.
* targeted test: a KING jumping onto the far row must be allowed to keep
  chaining (only crowning a MAN ends the move). The old engine ends the
  move for kings too — a known deviation from WCDF/OpenSpiel rules, fixed
  in the bitboard engine. Perft mismatches are therefore investigated
  individually and attributed, not silently accepted.
"""
import random
import sys

import checkers_engine as C
import checkers_bitboard as B


def perft_old(b, side, depth):
    if depth == 0:
        return 1
    n = 0
    for mv in C.gen_moves(b, side):
        n += perft_old(C.do_move(b, mv, side), -side, depth - 1)
    return n


def perft_bb(rm, rk, bm, bk, side, depth):
    if depth == 0:
        return 1
    n = 0
    for mv in B.gen_moves(rm, rk, bm, bk, side):
        nrm, nrk, nbm, nbk = B.apply_move(rm, rk, bm, bk, side, mv)
        n += perft_bb(nrm, nrk, nbm, nbk, -side, depth - 1)
    return n


def main():
    # 1. start position perft
    b0 = C.start_board()
    bb0 = B.board64_to_bb(b0)
    assert B.bb_to_board64(*bb0) == b0, 'round-trip conversion failed'
    print('start moves red:', len(C.gen_moves(b0, 1)),
          'bb:', len(B.gen_moves(*bb0, 1)))
    for d in range(1, 7):
        a = perft_old(b0, 1, d)
        c = perft_bb(*bb0, 1, d)
        status = 'OK' if a == c else 'MISMATCH'
        print(f'start perft({d}): old={a} bb={c} {status}', flush=True)
        assert a == c, 'start perft mismatch'

    # 2. random midgame positions: random playouts with the old engine
    rng = random.Random(20261207)
    mismatches = 0
    checked = 0
    for game in range(60):
        b = C.start_board()
        side = 1
        for ply in range(rng.randint(4, 40)):
            moves = C.gen_moves(b, side)
            if not moves:
                break
            b = C.do_move(b, rng.choice(moves), side)
            side = -side
        bb = B.board64_to_bb(b)
        assert B.bb_to_board64(*bb) == b
        for d in (1, 2, 3):
            a = perft_old(b, side, d)
            c = perft_bb(*bb, side, d)
            checked += 1
            if a != c:
                mismatches += 1
                print(f'MISMATCH game={game} ply={ply} side={side} '
                      f'depth={d} old={a} bb={c}', flush=True)
    print(f'random positions: {checked} perft checks, {mismatches} mismatches')
    return mismatches


def king_rule_test():
    """Red king at (2,5) [64-sq 21], black men at (1,4) [12] and (1,2) [10].
    The king can jump (2,5)->(0,3) over (1,4), then (0,3)->(2,1) over (1,2).
    Correct rules: the double jump exists. Old engine: only the single jump."""
    b = [0] * 64
    b[21] = C.RK
    b[12] = C.BM
    b[10] = C.BM
    old_moves = C.gen_moves(b, 1)
    bb = B.board64_to_bb(b)
    bb_moves = B.gen_moves(*bb, 1)
    print('old engine moves:', old_moves)
    print('bb engine moves:', bb_moves)
    # bb double jump: from 32-sq of (2,5) to 32-sq of (0,3) to 32-sq of (2,1)
    s_from = B.SQ64_TO_32[21]
    s_mid = B.SQ64_TO_32[3]
    s_end = B.SQ64_TO_32[17]
    dbl = [m for m in bb_moves
           if m[0] == s_from and m[1] == s_end and m[2] | m[3]]
    print('bb double-jump present:', bool(dbl), dbl)
    assert dbl, 'bitboard engine must allow the king to continue jumping'
    assert not any(len(m) > 2 for m in old_moves), \
        'old engine unexpectedly allows the king double jump'
    print('king-continuation rule test: PASS (bb correct, old deviates)')


if __name__ == '__main__':
    king_rule_test()
    mm = main()
    print('perft mismatches:', mm)
