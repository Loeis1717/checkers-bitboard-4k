"""Independent benchmark: FINAL Tiny Checkers candidate (engine v3, fixed)
vs the established OLD_E6 / OLD_E8 anchors, same protocol as the published
golf matches (16 games, seeds 111/222, colours alternate).
The driver does not affect strength (protocol translation only, verified
separately by the mock-env e2e suite), so this benchmarks main.py's engine.
"""
import sys, time
import checkers_golf_v3 as G
from checkers_bb_matches import make_old_player, run_match

def make_v3_player(max_nodes):
    eng = G.E(n=max_nodes)
    state = {'t': 0.0, 'n': 0, 'depths': []}
    def play(rm, rk, bm, bk, side):
        t0 = time.time()
        mv, _sc, dep, _nodes = eng.r((rm, rk, bm, bk), side)
        state['t'] += time.time() - t0
        state['n'] += 1
        state['depths'].append(dep)
        return mv
    play.state = state
    play.eng = eng
    return play

if __name__ == '__main__':
    which = sys.argv[1] if len(sys.argv) > 1 else 'all'
    if which in ('all', 'e6'):
        run_match('V3FIX25k_vs_OLD_E6', make_v3_player(25000),
                  make_old_player(6), games=16, seed=111,
                  logfile='matches_v3fix.jsonl')
    if which in ('all', 'e8'):
        run_match('V3FIX25k_vs_OLD_E8', make_v3_player(25000),
                  make_old_player(8), games=16, seed=222,
                  logfile='matches_v3fix.jsonl')
