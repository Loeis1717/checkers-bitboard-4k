"""Find positions where golfed and original engines diverge (move/score/nodes/depth)."""
import random
import checkers_bitboard as B
import checkers_golf as G

rng = random.Random(4242)
diffs = 0
checked = 0
for trial in range(120):
    P = B.start_bitboards()
    e = 1
    # random game, up to 70 plies, to reach varied/king-heavy positions
    for _ in range(rng.randint(6, 70)):
        mv = B.gen_moves(*P, e)
        if not mv:
            break
        P = B.apply_move(*P, e, rng.choice(mv))
        e = -e
        if rng.random() < 0.3:
            break
    e1 = B.BBEngine(max_nodes=25000, max_depth=16)
    e2 = G.E(n=25000, d=16)
    mv1, sc1, dep1, nd1 = e1.search_root(*P, e)
    mv2, sc2, dep2, nd2 = e2.r(P, e)
    checked += 1
    if mv1 != mv2 or sc1 != sc2 or nd1 != nd2 or dep1 != dep2:
        diffs += 1
        if diffs <= 6:
            print(f'DIFF trial {trial} side={e} pieces={bin(P[0]|P[1]|P[2]|P[3]).count("1")}')
            print(f'  P={P}')
            print(f'  orig: mv={mv1} sc={sc1} dep={dep1} nodes={nd1}')
            print(f'  golf: mv={mv2} sc={sc2} dep={dep2} nodes={nd2}')
print(f'checked={checked} diverging={diffs}', flush=True)
