"""Bench golfed engine nodes/s on the same midgame position as checkers_bb_bench.py."""
import random, time
import checkers_engine as C
import checkers_golf as G

def midgame_position(seed=5, plies=12):
    rng = random.Random(seed)
    b = C.start_board(); side = 1
    for _ in range(plies):
        moves = C.gen_moves(b, side)
        b = C.do_move(b, rng.choice(moves), side); side = -side
    return b, side

b, side = midgame_position()
bb = tuple(__import__('checkers_bitboard').board64_to_bb(b))
print('position side to move:', side, 'pieces:', sum(1 for p in b if p != 0), flush=True)
for budget in (15000, 25000, 50000):
    eng = G.E(n=budget, d=16)
    t0 = time.time()
    mv, sc, dep, nodes = eng.r(bb, side)
    dt = time.time() - t0
    print(f'GOLF budget {budget}: depth={dep} nodes={nodes} time={dt:.2f}s nodes/s={nodes/dt:.0f}', flush=True)
