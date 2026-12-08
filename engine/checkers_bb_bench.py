#!/usr/bin/env python3
"""Benchmark the bitboard engine: nodes/s and depth reached, vs the old
64-square engine, on the same midgame position."""
import random
import time

import checkers_engine as C
import checkers_bitboard as B


def midgame_position(seed=5, plies=12):
    rng = random.Random(seed)
    b = C.start_board()
    side = 1
    for _ in range(plies):
        moves = C.gen_moves(b, side)
        b = C.do_move(b, rng.choice(moves), side)
        side = -side
    return b, side


def main():
    b, side = midgame_position()
    bb = B.board64_to_bb(b)
    print('position side to move:', side)
    print('pieces:', sum(1 for p in b if p != 0))
    # old engine timing at fixed depths
    for depth in (6, 7, 8):
        eng = C.Engine(max_nodes=10 ** 9)
        t0 = time.time()
        mv, sc = eng.search_root(b, side, depth)
        dt = time.time() - t0
        print(f'OLD depth {depth}: nodes={eng.nodes} time={dt:.2f}s '
              f'nodes/s={eng.nodes / dt:.0f}', flush=True)
    # bb engine timing at fixed node budgets (iterative deepening)
    for budget in (15000, 50000, 150000):
        eng = B.BBEngine(max_nodes=budget, max_depth=16)
        t0 = time.time()
        mv, sc, dep, nodes = eng.search_root(*bb, side)
        dt = time.time() - t0
        print(f'BB budget {budget}: depth_reached={dep} nodes={nodes} '
              f'time={dt:.2f}s nodes/s={nodes / dt:.0f}', flush=True)


if __name__ == '__main__':
    main()
