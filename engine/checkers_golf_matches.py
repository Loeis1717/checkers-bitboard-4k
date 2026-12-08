"""Matches for the golfed engine: equivalence vs original, strength vs OLD_E6/E8."""
import sys, time
import checkers_bitboard as B
import checkers_golf as G
from checkers_bb_matches import make_old_player, run_match

def make_golf_player(max_nodes, max_depth=16):
    eng = G.E(n=max_nodes, d=max_depth)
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

def make_bb_player(max_nodes, max_depth=16):
    eng = B.BBEngine(max_nodes=max_nodes, max_depth=max_depth)
    state = {'t': 0.0, 'n': 0, 'depths': []}
    def play(rm, rk, bm, bk, side):
        t0 = time.time()
        mv, _sc, dep, _nodes = eng.search_root(rm, rk, bm, bk, side)
        state['t'] += time.time() - t0
        state['n'] += 1
        state['depths'].append(dep)
        return mv
    play.state = state
    play.eng = eng
    return play

if __name__ == '__main__':
    which = sys.argv[1]
    if which == 'equiv':
        run_match('GOLF25k_vs_BB25k', make_golf_player(25000), make_bb_player(25000),
                  games=16, seed=555, logfile='matches_golf.jsonl')
    elif which == 'e6':
        run_match('GOLF25k_vs_OLD_E6', make_golf_player(25000), make_old_player(6),
                  games=16, seed=111, logfile='matches_golf.jsonl')
    elif which == 'e8':
        run_match('GOLF25k_vs_OLD_E8', make_golf_player(25000), make_old_player(8),
                  games=16, seed=222, logfile='matches_golf.jsonl')
