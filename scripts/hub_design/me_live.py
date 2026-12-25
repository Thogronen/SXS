"""Where the user's own character is, for the local map (serve.py /me.json). Follows the recording spawn_watch.py is making; records nothing itself, sends nothing.
Only the own character is kept: the login message holds one account id, other players' entries are dropped. No id ever leaves this file."""
import glob, os, struct, sys, threading, time
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')); sys.path.insert(0, os.path.join(ROOT, 'scripts'))
WALK, JUMP = 22021, 22007


class Follow(threading.Thread):
    def __init__(self): super().__init__(daemon=True); self.tail = self.path = None; self.err = ''
    def setup(self):
        import collections, live_tail as L, places as P, spawn_watch as W, sxs_decode as D
        D.SC = D.Schema(); types = W.message_types(); self.P = P

        class Mine(L.Stream):
            def __init__(s, t): super().__init__(t); s.login = b''; s.me = s.walk = s.pos = s.acc = None; s.cls = {}; s.go = None; s.seq = 0; s.took = []; s.got = []; s.ids = {}
            def set(s, pos, go=None): s.pos, s.go, s.seq = pos, go, s.seq + 1
            def apply(s, t, kind, body):
                n = types.get(kind)
                if n == 'PLAYER_DATAS': s.login, s.acc = body, None
                if n == 'PLAYER_AWARD':      # what a spot on the map gave
                    v = D.decode_record(body)[1]; src = v.get('SourceData')
                    if src and src[0] == 'AsMapEntity': s.got = (s.got + [[t, x['AwardId'], x['Amount']] for x in v['DataList']])[-40:]
                    return
                if n not in ('MAP_ENTITY_LIST', 'MAP_MSG_PACKAGE'): return
                reg, ev = D.build_events([(t, kind, body)], types)
                for _, what, i, c, x in ev:
                    b = reg.get(i, (0, {}))[1]; xy = lambda p: (p['X'], p['Y'])
                    if what in ('LIST', 'ADD'):
                        if 8000 <= (c or 0) < 8100: s.ids[i] = c
                        if what == 'LIST': s.cls.setdefault(i[0], set()).add(c)
                        if c == 3001:
                            who = ((b.get('CharacterComponent') or {}).get('TargetData') or [0, {}])[1].get('k1')
                            if isinstance(who, int) and s.acc is None and s.login and struct.pack('>q', who) in s.login: s.acc = who
                            if who is not None and who == s.acc: s.me = i; s.walk = None; s.set(D.entity_pos(reg, i))
                        elif c in (WALK, JUMP) and s.me and tuple((b.get('ActionComponent') or {}).get('ApplyId') or ()) == s.me:
                            if c == WALK:
                                m = b['ActionWorldMoveComponent']; p = [xy(q) for q in m['Path']]
                                if p: s.walk = i; s.set(p[-1], (t, p, m.get('WorldMoveTime') or .33))
                            else: s.set(xy(b['ActionTransferComponent']['Pos']))
                    elif what == 'MOD:MoveUpdatePathModification' and i == s.walk and x['Path']: p = [xy(q) for q in x['Path']]; s.set(p[-1], (t, p, s.go[2] if s.go else .33))
                    elif what == 'MOD:UpdateGridPosModification' and i == s.me: s.set(xy(x['Pos']))
                    elif what == 'REMOVE' and i in s.ids:
                        c = s.ids.pop(i)
                        if s.acc is not None and x and x[0] == 'LongData' and x[1]['Val'] == s.acc: s.took = (s.took + [[t, c]])[-40:]
                    elif what == 'REMOVE' and i == s.walk:
                        s.walk = None; end = x and x[0] == 'MapMoveActionRemovedData' and x[1].get('ApplyEntityPos')
                        if end: s.set(xy(end))
                    elif what == 'REMOVE' and i == s.me: s.me = s.walk = None; s.set(None)
        L.Stream = Mine; self.new = lambda: L.Tail(types)
    def run(self):
        try: self.setup()
        except Exception as e: self.err = type(e).__name__; print('own character: not available', self.err, flush=True); return
        while True:
            try:
                f = [p for p in glob.glob(os.path.join(ROOT, 'captures', 'live_*.pcapng')) if time.time() - os.path.getmtime(p) < 900]
                f = max(f, key=os.path.getmtime) if f else None
                if f != self.path: self.path, self.tail = f, self.new() if f else None
                if f: self.tail.poll(f)
            except Exception as e: self.err = type(e).__name__
            time.sleep(.7)
    def now(self):
        s = self.tail and self.tail.streams.get(self.tail.shown)
        if not s or not s.me or not s.pos: return {'on': False, 'now': time.time()}
        m = self.P.map_of(s.cls.get(s.me[0], ())); o = {'on': m is not None, 'map': m, 'x': s.pos[0], 'y': s.pos[1], 'seq': s.seq, 'now': time.time(), 'took': s.took, 'got': s.got}
        if s.go: o['go'] = {'ago': time.time() - s.go[0], 'path': s.go[1], 'step': s.go[2]}
        return o
