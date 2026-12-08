"""Validate checkers_golf.py against checkers_bitboard.py: perft, eval, move agreement."""
import random
import checkers_bitboard as B
import checkers_golf as G

def perft(P, e, depth, which):
    if depth == 0:
        return 1
    n = 0
    if which == 'g':
        for mv in G.m(P, e):
            n += perft(G.p(P, e, mv), -e, depth-1, which)
    else:
        for mv in B.gen_moves(*P, e):
            n += perft(B.apply_move(*P, e, mv), -e, depth-1, which)
    return n

# perft start position, depths 1..5, both engines
for depth in range(1, 6):
    a = perft(B.start_bitboards(), 1, depth, 'o')
    b = perft(G.s(), 1, depth, 'g')
    print(f'start perft({depth}): orig={a} golf={b} {"OK" if a==b else "MISMATCH"}', flush=True)

# random midgame perft + eval agreement
rng = random.Random(777)
mism = 0
for trial in range(60):
    b = B.start_bitboards()
    e = 1
    plies = rng.randint(4, 16)
    for _ in range(plies):
        mv = B.gen_moves(*b, e)
        if not mv:
            break
        mv = rng.choice(mv)
        b = B.apply_move(*b, e, mv)
        e = -e
    for depth in (1, 2, 3):
        a = perft(b, e, depth, 'o')
        c = perft(b, e, depth, 'g')
        if a != c:
            mism += 1
            print(f'  MISMATCH trial {trial} depth {depth}: orig={a} golf={c}')
    if B.evaluate(*b) != G.v(b):
        mism += 1
        print(f'  EVAL MISMATCH trial {trial}: orig={B.evaluate(*b)} golf={G.v(b)}')
print('perft/eval mismatches:', mism, flush=True)

# move agreement: same node budget, same positions
agree = tot = 0
for trial in range(20):
    b = B.start_bitboards()
    e = 1
    for _ in range(rng.randint(4, 14)):
        mv = B.gen_moves(*b, e)
        if not mv:
            break
        b = B.apply_move(*b, e, rng.choice(mv)); e = -e
    e1 = B.BBEngine(max_nodes=25000, max_depth=16)
    e2 = G.E(n=25000, d=16)
    mv1, sc1, _, _ = e1.search_root(*b, e)
    mv2, sc2, _, _ = e2.r(b, e)
    tot += 1
    if mv1 == mv2:
        agree += 1
    else:
        print(f'  MOVE DIFF trial {trial}: orig={mv1} sc={sc1} golf={mv2} sc={sc2}')
print(f'move agreement: {agree}/{tot}', flush=True)
