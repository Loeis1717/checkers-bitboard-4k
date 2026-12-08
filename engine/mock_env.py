#!/usr/bin/env python3
"""Mock make.fun Tiny Checkers env (test harness only, USD 0, no network).

Implements the VERIFIED env protocol from the task brief:
  POST /game {}  -> game answer (starts next game when none active / after one ends)
  POST /move {"game": n, "move": "<move>"} -> game answer (house replies)
  POST /resign {"game": n} -> game answer (driver gives up)
  After the last game, /game answers {"status": "done", ...}.
The house plays with the real engine (small node budget). Driver moves are
validated against an INDEPENDENT legal-move enumeration (own DFS over
row/file geometry, not the engine's move generator), so a wrong path
reconstruction by the driver is caught here.
Config via env: MOCK_PORT (8471), MOCK_GAMES (2), MOCK_POSITION (resign/
targeted test: '<32 letters> <side> <plies>'), MOCK_LOG (jsonl path).
"""
import json, os, sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import checkers_golf_v2 as G

PORT = int(os.environ.get('MOCK_PORT', '8471'))
NGAMES = int(os.environ.get('MOCK_GAMES', '2'))
LOGPATH = os.environ.get('MOCK_LOG', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'mock_log.jsonl'))
CUSTOM_POS = os.environ.get('MOCK_POSITION', '')  # e.g. '................wwwwwwwwwwwwwwww b 0'
START = 'bbbbbbbbbbbb........wwwwwwwwwwww'


def S(s):
    r = s >> 2
    return chr(97 + (s & 3) * 2 + (r % 2 == 0)) + str(8 - r)


def A2S(a):
    # algebraic 'c3' -> engine square (inverse of S); independent of engine tables
    f, rk = ord(a[0]) - 97, int(a[1])
    r = 8 - rk
    return 4 * r + (f - (r % 2 == 0)) // 2


def F(r, c):
    return 4 * r + (c - (r % 2 == 0)) // 2 if 0 <= r < 8 and 0 <= c < 8 else -1


def pos_to_P(t):
    P = [0, 0, 0, 0]
    for i, x in enumerate(t[:32]):
        if x != '.':
            P['bBwW'.index(x)] |= 1 << (28 - i + 2 * (i % 4))
    return P


def P_to_pos(P, side, nc):
    out = ['.'] * 32
    for p in range(32):
        s = 28 - 4 * (p // 4) + p % 4
        for ci, ch in enumerate('bBwW'):
            if P[ci] >> s & 1:
                out[p] = ch
    return ''.join(out) + ' ' + side + ' ' + str(nc)


def occ(P):
    return P[0] | P[1] | P[2] | P[3]


def legal_paths(P, e):
    """Independent legal-move enumeration -> list of (path_str, captured_bits).
    Steps (men forward only, kings any diagonal); jumps any diagonal for all
    pieces; a man crowning mid-jump stops; captures are mandatory."""
    mine_m, mine_k = (P[0], P[1]) if e > 0 else (P[2], P[3])
    opp = (P[2] | P[3]) if e > 0 else (P[0] | P[1])
    O = occ(P)
    jumps, steps = [], []

    def sq(r, c):
        return F(r, c)

    def jump_dfs(s, board, path, cap, is_king):
        r, q = s >> 2, (s & 3) * 2 + ((s >> 2) % 2 == 0)
        moved = False
        for dr, dc in ((-1, -1), (-1, 1), (1, -1), (1, 1)):
            y = sq(r + dr, q + dc)
            l = sq(r + 2 * dr, q + 2 * dc)
            if y < 0 or l < 0:
                continue
            if not (opp >> y & 1) or (cap >> y & 1):
                continue
            if board >> l & 1:
                continue
            nb = board & ~(1 << y) & ~(1 << s) | (1 << l)
            if not is_king and ((e > 0 and l < 4) or (e < 0 and l > 27)):
                jumps.append((''.join(map(S, path + [l])), cap | (1 << y)))
                moved = True
            else:
                if jump_dfs(l, nb, path + [l], cap | (1 << y), is_king):
                    moved = True
        if cap and not moved:
            jumps.append((''.join(map(S, path)), cap))
            return True
        return moved

    for board_i in (mine_m, mine_k):
        b = board_i
        while b:
            bit = b & -b
            b ^= bit
            s = bit.bit_length() - 1
            r, q = s >> 2, (s & 3) * 2 + ((s >> 2) % 2 == 0)
            is_king = bool(mine_k >> s & 1)
            dirs = ((-1, -1), (-1, 1), (1, -1), (1, 1)) if is_king else \
                ((-1, -1), (-1, 1)) if e > 0 else ((1, -1), (1, 1))
            for dr, dc in dirs:
                t = sq(r + dr, q + dc)
                if t >= 0 and not (O >> t & 1):
                    steps.append((''.join(map(S, [s, t])), 0))
            jump_dfs(s, O, [s], 0, bool(mine_k >> s & 1))
    return jumps if jumps else steps


class Game:
    def __init__(self, num, colour):
        self.num = num
        self.colour = colour  # driver's colour
        if CUSTOM_POS and num == 1:
            parts = CUSTOM_POS.split()
            self.P = pos_to_P(parts[0])
            self.side = parts[1] if len(parts) > 1 else 'b'
            self.nc = int(parts[2]) if len(parts) > 2 else 0
            self.start = P_to_pos(self.P, self.side, self.nc)
        else:
            self.P = pos_to_P(START)
            self.side = 'b'
            self.nc = 0
            self.start = START + ' b 0'
        self.plies = 0
        self.moves = []
        self.over = False
        self.result = None
        self.outcome = None
        self.reason = None
        self.last_move = None
        self.clock = 360000
        # driver white: house (black) opens before the first /game answer
        if colour == 'white' and not (CUSTOM_POS and num == 1):
            self.house_move()

    def side_e(self):
        return 1 if self.side == 'b' else -1

    def house_move(self):
        e = self.side_e()
        mv = G.E(2000).r(self.P, e)[0]
        if mv is None:
            self.end('1-0' if e < 0 else '0-1', 'no_moves')
            return
        paths = legal_paths(self.P, e)
        want = (mv[0], mv[1], mv[2] | mv[3])
        s = None
        for ps, cap in paths:
            p0 = A2S(ps[:2])
            p1 = A2S(ps[-2:])
            if (p0, p1, cap) == want:
                s = ps
                break
        if s is None:
            raise RuntimeError('house engine move %r not in independent legal set %r' % (mv, paths))
        self.apply(s, e, house=True)

    def apply(self, s, e, house=False):
        # apply a validated algebraic path string for side e
        squares = [A2S(s[i:i + 2]) for i in range(0, len(s), 2)]
        f, t = squares[0], squares[-1]
        cap = 0
        board = occ(self.P)
        cur = f
        for nxt in squares[1:]:
            r, q = cur >> 2, (cur & 3) * 2 + ((cur >> 2) % 2 == 0)
            nr, nq = nxt >> 2, (nxt & 3) * 2 + ((nxt >> 2) % 2 == 0)
            if abs(nr - r) == 2:  # a jump: the square between holds the victim
                y = F((r + nr) // 2, (q + nq) // 2)
                cap |= 1 << y
            cur = nxt
        is_king = bool((self.P[1] if e > 0 else self.P[3]) >> f & 1)
        crowned = (not is_king) and ((e > 0 and t < 4) or (e < 0 and t > 27))
        mv = (f, t, cap & (self.P[2] if e > 0 else self.P[0]),
              cap & (self.P[3] if e > 0 else self.P[1]), crowned, is_king)
        self.P = list(G.p(tuple(self.P), e, mv))
        self.moves.append(s)
        self.last_move = s
        self.plies += 1
        self.nc = 0 if cap else self.nc + 1
        self.side = 'w' if self.side == 'b' else 'b'
        self.clock = max(0, self.clock - 137)

    def end(self, result, reason):
        self.over = True
        self.result = result
        self.reason = reason
        # outcome from the DRIVER's perspective
        if result == '1/2-1/2':
            self.outcome = 'draw'
        elif (result == '1-0') == (self.colour == 'black'):
            self.outcome = 'win'
        else:
            self.outcome = 'loss'

    def check_end(self):
        if self.over:
            return
        if self.plies >= 200:
            self.end('1/2-1/2', 'max_plies')
            return
        if not legal_paths(self.P, self.side_e()):
            # side to move has no legal move -> loses
            self.end('1-0' if self.side == 'w' else '0-1', 'no_moves')

    def answer(self):
        paths = [] if self.over else legal_paths(self.P, self.side_e())
        return {
            'game': self.num, 'games': NGAMES, 'level': 1,
            'opponent': 'house', 'opponent_name': 'Mock House',
            'opponent_rating': 1500, 'handicap': 0, 'colour': self.colour,
            'ballot': '11-15', 'start_position': self.start,
            'moves': list(self.moves),
            'position': P_to_pos(self.P, self.side, self.nc),
            'plies': self.plies, 'no_capture_plies': self.nc,
            'last_move': self.last_move,
            'status': 'over' if self.over else 'your_move',
            'legal_moves': [p for p, _ in paths],
            'result': self.result, 'outcome': self.outcome,
            'reason': self.reason, 'next_game': self.num < NGAMES,
            'move_limit_ms': 10000, 'clock_ms': 360000,
            'clock_left_ms': self.clock, 'max_plies': 200,
        }


class State:
    def __init__(self):
        self.game = None
        self.game_no = 0
        self.over_pending = False  # next /game returns the finished game once
        self.wins = self.draws = self.losses = 0
        self.log = open(LOGPATH, 'w')

    def note(self, path, body, extra=None):
        rec = {'path': path, 'body': body}
        if extra:
            rec.update(extra)
        self.log.write(json.dumps(rec) + '\n')
        self.log.flush()

    def tally(self, g):
        if g.outcome == 'win':
            self.wins += 1
        elif g.outcome == 'draw':
            self.draws += 1
        elif g.outcome == 'loss':
            self.losses += 1


ST = State()


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _read(self):
        n = int(self.headers.get('Content-Length') or 0)
        raw = self.rfile.read(n) if n else b''
        try:
            return json.loads(raw) if raw else {}
        except Exception:
            return {'_raw': raw.decode('utf-8', 'replace')}

    def _send(self, obj):
        data = json.dumps(obj).encode()
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        body = self._read()
        if self.path == '/game':
            if ST.game is not None and ST.game.over and not ST.over_pending:
                ST.over_pending = True
                ST.note('/game', body, {'served': 'over', 'game': ST.game.num})
                self._send(ST.game.answer())
                return
            if ST.game is None or ST.game.over:
                if ST.game is not None and ST.game.over:
                    ST.tally(ST.game)
                if ST.game_no >= NGAMES:
                    ST.note('/game', body, {'served': 'done'})
                    self._send({'status': 'done', 'stop': False, 'games': NGAMES,
                                'wins': ST.wins, 'draws': ST.draws, 'losses': ST.losses})
                    return
                ST.game_no += 1
                colour = 'black' if ST.game_no % 2 == 1 else 'white'
                ST.game = Game(ST.game_no, colour)
                ST.over_pending = False
            ST.note('/game', body, {'served': 'current', 'game': ST.game.num,
                                     'status': ST.game.answer()['status']})
            self._send(ST.game.answer())
            return
        if self.path == '/move':
            g = ST.game
            mv = body.get('move', '')
            ok = False
            if g is not None and not g.over and body.get('game') == g.num:
                paths = legal_paths(g.P, g.side_e())
                legal = [p for p, _ in paths]
                if mv in legal:
                    ok = True
                    g.apply(mv, g.side_e())
                    g.check_end()
                    if not g.over:
                        g.house_move()
                        g.check_end()
            ST.note('/move', body, {'legal': ok, 'game': g.num if g else None,
                                     'status': g.answer()['status'] if g else None})
            self._send(g.answer() if g else {'status': 'done'})
            return
        if self.path == '/resign':
            g = ST.game
            if g is not None and not g.over and body.get('game') == g.num:
                g.end('1-0' if g.colour == 'white' else '0-1', 'resign')
                ST.note('/resign', body, {'game': g.num})
            else:
                ST.note('/resign', body, {'ignored': True})
            self._send(g.answer() if g else {'status': 'done'})
            return
        self.send_response(404)
        self.end_headers()


if __name__ == '__main__':
    print('mock env on 127.0.0.1:%d games=%d log=%s' % (PORT, NGAMES, LOGPATH), flush=True)
    ThreadingHTTPServer(('127.0.0.1', PORT), H).serve_forever()
