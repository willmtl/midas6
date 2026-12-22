"""Jade lizard and 1x2 put ratio as the QQQ wheel's put leg (RESEARCH_LOG TODO 2026-12-21 #3): live wheel (put 0.20 / 7
days / +roll / earnings skip, 0.50 calls on 'down+intra' days, 15:50 NBBO) as the control. Variants, all legs on the put's
expiry, held to expiry (more premium on the same collateral; check the slide and the gap days):
  call spread 0.20/0.10    every flat put sale also sells the ~0.20 call and buys the ~0.10 call (no credit rule)
  jade 0.20/0.10           same, only when put bid + short call bid - long call ask >= the call spread width (no upside risk)
  jade 0.20/+1 strike      long call = next listed strike above the short call, same credit rule
  ratio 0.30/0.15          1x2: the wheel's put at 0.15 delta (cash-secured n) plus n//2 long ~0.30 puts; own 0.15 control
  ratio 0.40/0.20          the control's 0.20 put plus n//2 long ~0.40 puts
  deck-stack exec backend -- env PYTHONPATH=/app QUOTE=15:50 THETADATA_API_KEY=... python -u -W ignore engine/experiments/wheel_jade_ratio.py
shortcut: see _wheel_ideas.overlay (legs settled at intrinsic in cash, no margin, a +roll resale gets no new legs; the
wheel's put sizing ignores the overlay's cash)."""
from engine.experiments._wheel_ideas import setup, run, overlay, near, rows, tails, pnl_lines, write

bt, sess, base, calls = setup()
t = bt.t['QQQ']
SKIP = {}


def spread(dl_s, dl_l, credit_rule, name):
    def add(f, k, b, x, n):
        s = t.surface(f, 'C', bt.rate[f])
        c1 = near(bt, s, x, dl_s)
        if c1 is None:
            return []
        if dl_l == '+1':
            g = s[(s.expiration == x) & (s.strike > c1.strike) & (s.ask > 0)]
            c2 = g.loc[g.strike.idxmin()] if len(g) else None
        else:
            c2 = near(bt, s, x, dl_l)
        if c2 is None or c2.strike <= c1.strike:
            return []
        if credit_rule and b + c1.bid - c2.ask < c2.strike - c1.strike:
            SKIP[name] = SKIP.get(name, 0) + 1
            return []
        return [(c1, -n), (c2, n)]
    return add


def ratio(dl_l):
    def add(f, k, b, x, n):
        p = near(bt, t.surface(f, 'P', bt.rate[f]), x, dl_l)
        return [(p, n // 2)] if p is not None and n // 2 and p.strike > k else []
    return add


e0, log0, att0 = run(bt, sess, base, calls)
out = ["QQQ wheel put leg as jade lizard / 1x2 put ratio; control = live wheel"] + rows('control', e0)
print("\n".join(out), flush=True)
tl, pl = [], []
for name, add in (('call spread 0.20/0.10', spread(0.20, 0.10, False, 'call spread 0.20/0.10')),
                  ('jade 0.20/0.10', spread(0.20, 0.10, True, 'jade 0.20/0.10')),
                  ('jade 0.20/+1 strike', spread(0.20, '+1', True, 'jade 0.20/+1 strike')),
                  ('ratio 0.40/0.20', ratio(0.40))):
    e, pnl = overlay(bt, sess, e0, log0, att0, add)
    out += rows(name, e); tl += tails(name, e, e0); pl += pnl_lines(name, pnl)
    print("\n".join(out[-4:] + tl[-1:] + pl[-1:]), flush=True)
e15, log15, att15 = run(bt, sess, base, calls, pd_=0.15)
out += rows('plain put 0.15', e15)
e, pnl = overlay(bt, sess, e15, log15, att15, ratio(0.30))
out += rows('ratio 0.30/0.15', e); tl += tails('ratio 0.30/0.15 vs plain 0.15', e, e15) + tails('ratio 0.30/0.15 vs control', e, e0)
pl += pnl_lines('ratio 0.30/0.15', pnl)
print("\n".join(out[-8:] + tl[-2:] + pl[-1:]), flush=True)
out += ["month gap vs control (pp):"] + tl + ["overlay legs P&L per package ($):"] + pl
out += [f"jade credit rule failed (no package): {SKIP}"]
write('wheel_jade_ratio', out)
