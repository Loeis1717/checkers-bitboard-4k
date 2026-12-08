#!/usr/bin/env python3
"""Match driver: bitboard engine (BB) vs the old 64-square engine (OLD).

Games are played on bitboards. The old engine is wrapped: each of its moves
is converted board->bitboard->board. Ballots are random 3-ply starts, colours
alternate, seeds fixed. Results appended as JSON lines to matches_bb.jsonl.
"""
import json
import random
import sys
import time

import checkers_engine as C
import checkers_bitboard as B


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


def make_old_player(depth, max_nodes=200000):
    eng = C.Engine(max_nodes=max_nodes)
    state = {'t': 0.0, 'n': 0}

    def play(rm, rk, bm, bk, side):
        t0 = time.time()
        b = B.bb_to_board64(rm, rk, bm, bk)
        mv64, _sc = eng.search_root(b, side, depth)
        state['t'] += time.time() - t0
        state['n'] += 1
        if mv64 is None:
            return None
        path32, caps = B.move64_to_bb(mv64)
        cap_m = cap_k = 0
        em, ek = (bm, bk) if side > 0 else (rm, rk)
        for sq in caps:
            bit = 1 << sq
            if em & bit:
                cap_m |= bit
            else:
                cap_k |= bit
        frm, to = path32[0], path32[-1]
        was_king = bool(((rk if side > 0 else bk) >> frm) & 1)
        crown = (side > 0 and B.ROW[to] == 0) or (side < 0 and B.ROW[to] == 7)
        return (frm, to, cap_m, cap_k, crown and not was_king, was_king)

    play.state = state
    play.eng = eng
    return play


def run_match(name, player_a, player_b, games=16, seed=99,
              logfile='matches_bb.jsonl'):
    rng = random.Random(seed)
    wins = draws = losses = 0
    results = []
    for g in range(games):
        if g % 2 == 0:
            res = B.play_game_bb(player_a, player_b, rng=rng)
            a_won = res == 1
        else:
            res = B.play_game_bb(player_b, player_a, rng=rng)
            a_won = res == -1
        if res == 0:
            draws += 1
            results.append('D')
        elif a_won:
            wins += 1
            results.append('W')
        else:
            losses += 1
            results.append('L')
        rec = {'match': name, 'game': g, 'result': results[-1],
               'A_time': round(player_a.state['t'], 1),
               'A_moves': player_a.state['n'],
               'B_time': round(player_b.state['t'], 1),
               'B_moves': player_b.state['n']}
        with open(logfile, 'a') as f:
            f.write(json.dumps(rec) + '\n')
        print(rec, flush=True)
    score = (wins + 0.5 * draws) / games
    summary = {'match': name, 'games': games, 'W': wins, 'D': draws,
               'L': losses, 'score': round(score, 3),
               'elo_diff_vs_opp': round(C.elo_diff(score, games), 1),
               'A_s_per_move': round(player_a.state['t']
                                     / max(player_a.state['n'], 1), 3),
               'B_s_per_move': round(player_b.state['t']
                                     / max(player_b.state['n'], 1), 3)}
    if 'depths' in player_a.state:
        ds = player_a.state['depths']
        summary['A_mean_depth'] = round(sum(ds) / len(ds), 1)
    if 'depths' in player_b.state:
        ds = player_b.state['depths']
        summary['B_mean_depth'] = round(sum(ds) / len(ds), 1)
    with open(logfile, 'a') as f:
        f.write(json.dumps(summary) + '\n')
    print('SUMMARY', summary, flush=True)


if __name__ == '__main__':
    which = sys.argv[1] if len(sys.argv) > 1 else 'all'
    if which in ('all', 'm1'):
        run_match('BB15k_vs_OLD_E6', make_bb_player(15000),
                  make_old_player(6), games=16, seed=111)
    if which in ('all', 'm2'):
        run_match('BB50k_vs_OLD_E8', make_bb_player(50000),
                  make_old_player(8), games=16, seed=222)
    if which in ('all', 'm3'):
        run_match('BB50k_vs_OLD_E6', make_bb_player(50000),
                  make_old_player(6), games=16, seed=333)
    if which in ('all', 'm4'):
        run_match('BB15k_vs_BB50k', make_bb_player(15000),
                  make_bb_player(50000), games=16, seed=444)
