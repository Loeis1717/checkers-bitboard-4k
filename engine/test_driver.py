#!/usr/bin/env python3
"""Verification for driver_golfed.py (Project BOUNTY Tiny Checkers).
Runs, in order:
  1. Unit: S() on all 32 squares + spot checks (a1/h8/c3/e5).
  2. Unit: position-string <-> bitboard round-trip (start + 20 random).
  3. Unit: mock DFS vs engine move generator (300 random positions).
  4. E2E: full trial (2 games, driver black then white) vs mock env;
     every driver move must be in the mock's independent legal set.
  5. Targeted single-position trials (real driver vs mock):
     double jump, king triple jump, crowning jump, plain step.
  6. Resign trial: position with no legal move -> driver must POST /resign.
Prints exact numbers; exits non-zero on any failure. USD 0, no network.
"""
import json, os, random, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
ENG = os.path.join(HERE, 'checkers_golf_v2.py')
DRV = os.path.join(HERE, 'driver_golfed.py')
MAIN = os.path.join(HERE, 'main_test.py')
MOCK = os.path.join(HERE, 'mock_env.py')
PORT = 8471
URL = 'http://127.0.0.1:%d' % PORT

fails = []


def check(name, cond, detail=''):
    print(('PASS' if cond else 'FAIL'), '-', name, detail)
    if not cond:
        fails.append(name)


def build_main():
    eng = open(ENG).read()
    drv = open(DRV).read()
    open(MAIN, 'w').write(eng + drv)
    return len(eng), len(drv), len(eng) + len(drv)


def alg_to_p(a):
    f, rk = ord(a[0]) - 97, int(a[1])
    r = 8 - rk
    # position-string index: rank (rk-1)*4 + (file - (rk odd? 0:1))//2
    return (rk - 1) * 4 + (f - (rk % 2 == 0)) // 2


def pos_from(pieces, side='b', nc=0):
    s = ['.'] * 32
    for a, ch in pieces.items():
        s[alg_to_p(a)] = ch
    return ''.join(s) + ' ' + side + ' ' + str(nc)


def run_mock_and_driver(env_extra, timeout=600):
    log = os.path.join(HERE, 'mock_log.jsonl')
    if os.path.exists(log):
        os.remove(log)
    env = dict(os.environ)
    env.update({'MOCK_PORT': str(PORT), 'MOCK_LOG': log})
    env.update(env_extra)
    mock = subprocess.Popen([sys.executable, MOCK], env=env,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    try:
        # wait for the mock to listen
        for _ in range(100):
            time.sleep(0.05)
            if mock.poll() is not None:
                raise RuntimeError('mock exited early: ' + mock.stdout.read())
            try:
                import urllib.request
                urllib.request.urlopen(URL + '/game', data=b'{}', timeout=1)
                break
            except Exception:
                pass
        denv = dict(os.environ)
        denv['MAKEFUN_ENV_URL'] = URL
        t0 = time.time()
        drv = subprocess.run([sys.executable, MAIN], env=denv, capture_output=True,
                             text=True, timeout=timeout)
        dt = time.time() - t0
        recs = [json.loads(l) for l in open(log)] if os.path.exists(log) else []
        return drv, recs, dt
    finally:
        mock.terminate()
        try:
            mock.wait(timeout=5)
        except Exception:
            mock.kill()


def main():
    sys.path.insert(0, HERE)
    import checkers_golf_v2 as G
    import mock_env as K

    # ---- 1. S() ----
    ns = {}
    exec(open(ENG).read(), ns)
    exec(open(DRV).read().split('while(k:=')[0], ns)
    S = ns['S']

    def Sref(s):
        r = s >> 2
        return chr(97 + (s & 3) * 2 + (r % 2 == 0)) + str(8 - r)
    check('S() all 32 squares', all(S(s) == Sref(s) for s in range(32)))
    check('S() spot a1/h8/c3/e5',
          S(28) == 'a1' and S(3) == 'h8' and S(21) == 'c3' and S(14) == 'e5',
          '(got %s/%s/%s/%s)' % (S(28), S(3), S(21), S(14)))

    # ---- 2. round-trip ----
    def B(t):
        P = [0] * 5
        for i in range(32):
            P['bBwW.'.index(t[i])] |= 1 << (28 - i + i % 4 * 2)
        return P

    def back(P):
        out = ['.'] * 32
        for p in range(32):
            s = 28 - 4 * (p // 4) + p % 4
            for ci, ch in enumerate('bBwW'):
                if P[ci] >> s & 1:
                    out[p] = ch
        return ''.join(out)
    random.seed(12345)
    tests = ['bbbbbbbbbbbb........wwwwwwwwwwww']
    tests += [''.join(random.choice('.bBwW') for _ in range(32)) for _ in range(20)]
    bad = sum(1 for t in tests if back(B(t)[:4]) != t)
    check('position<->bitboard round-trip', bad == 0,
          '(%d/%d exact, start + 20 random, mismatches=%d)' % (len(tests) - bad, len(tests), bad))

    # ---- 3. mock DFS vs engine ----
    bad = tot = 0
    random.seed(7)
    for _ in range(300):
        chars = ''.join(random.choice('.bBwW') for _ in range(32))
        P = K.pos_to_P(chars)
        for e in (1, -1):
            a = {(K.A2S(p[:2]), K.A2S(p[-2:]), c) for p, c in K.legal_paths(P, e)}
            b = {(f, t, cm | ck) for f, t, cm, ck, _, _ in G.m(P, e)}
            tot += 1
            bad += (a != b)
    check('mock DFS == engine moves', bad == 0, '(%d/%d positions agree)' % (tot - bad, tot))

    # ---- sizes ----
    elen, dlen, total = build_main()
    print('SIZE: engine=%d driver=%d main.py=%d cap=4096 over_by=%d'
          % (elen, dlen, total, total - 4096))

    # ---- 4. full-game E2E (2 games) ----
    drv, recs, dt = run_mock_and_driver({'MOCK_GAMES': '2'})
    moves = [r for r in recs if r['path'] == '/move']
    illegal = [r for r in moves if not r.get('legal')]
    games = [r for r in recs if r['path'] == '/game']
    done = [r for r in games if r.get('served') == 'done']
    overs = [r for r in games if r.get('served') == 'over']
    resigns = [r for r in recs if r['path'] == '/resign']
    check('e2e driver exit 0', drv.returncode == 0, '(rc=%s stderr=%s)' % (drv.returncode, drv.stderr[-300:]))
    check('e2e trial reached done', len(done) == 1, '(done=%d)' % len(done))
    check('e2e /game served over (continue branch)', len(overs) >= 1, '(over=%d)' % len(overs))
    check('e2e all driver moves legal', len(illegal) == 0,
          '(%d moves, %d illegal)' % (len(moves), len(illegal)))
    check('e2e no resigns in full games', len(resigns) == 0, '(%d)' % len(resigns))
    check('e2e 2 games played', len([r for r in games if r.get('served') == 'current']) >= 2)
    print('E2E: %d /game, %d /move (all legal), %d /resign, %.1fs wall'
          % (len(games), len(moves), len(resigns), dt))
    dmoves = [r['body']['move'] for r in moves]
    multi = [m for m in dmoves if len(m) > 4]
    print('E2E: driver moves=%d, multi-jumps=%d, sample=%s'
          % (len(dmoves), len(multi), dmoves[:6]))

    # ---- 5. targeted trials ----
    trials = [
        ('double jump c3e5g7', pos_from({'c3': 'b', 'd4': 'w', 'f6': 'w'}), ['c3e5g7']),
        ('king triple jump d4f6d8b6', pos_from({'d4': 'B', 'e5': 'w', 'e7': 'w', 'c7': 'w'}), ['d4f6d8b6']),
        ('crowning jump b6d8', pos_from({'b6': 'b', 'c7': 'w'}), ['b6d8']),
        ('plain step', pos_from({'c3': 'b', 'a5': 'w'}), ['c3b4', 'c3d4']),
    ]
    for name, pos, expect in trials:
        drv, recs, dt = run_mock_and_driver({'MOCK_GAMES': '1', 'MOCK_POSITION': pos}, timeout=120)
        mv = [r for r in recs if r['path'] == '/move']
        got = mv[0]['body']['move'] if mv else None
        legal = bool(mv) and mv[0].get('legal')
        check('targeted %s' % name, legal and got in expect and drv.returncode == 0,
              '(got %r, expected one of %r, legal=%s, rc=%s, stderr=%s)' % (got, expect, legal, drv.returncode, drv.stderr[-200:]))

    # ---- 6. resign trial ----
    pos = '................wwwwwwwwwwwwwwww b 0'
    drv, recs, dt = run_mock_and_driver({'MOCK_GAMES': '1', 'MOCK_POSITION': pos}, timeout=120)
    mv = [r for r in recs if r['path'] == '/move']
    rs = [r for r in recs if r['path'] == '/resign']
    done = [r for r in recs if r['path'] == '/game' and r.get('served') == 'done']
    check('resign when no move', len(rs) == 1 and len(mv) == 0,
          '(resigns=%d moves=%d)' % (len(rs), len(mv)))
    check('resign trial reached done', len(done) == 1 and drv.returncode == 0,
          '(done=%d rc=%s)' % (len(done), drv.returncode))

    print()
    if fails:
        print('FAILURES: %d -> %s' % (len(fails), fails))
        sys.exit(1)
    print('ALL CHECKS PASSED')


if __name__ == '__main__':
    main()
