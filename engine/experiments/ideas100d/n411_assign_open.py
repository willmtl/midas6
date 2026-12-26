"""Global idea 411 (engine/reports/new_ideas_2026-12-27.md), 2026-12-27: after a QQQ wheel put assignment, sell the 100 shares at
09:35 on the first session after assignment (close of the 09:30 5-minute bar, Polygon via engine.data.bars_5m, 1 bp cost) instead of
holding them under the live weak-day covered-call rule. Reuses the replay of engine/experiments/ttt_22_assignment_recovery.py
(lines 1-102: 46 assignments, 0.20-delta ~7-DTE puts, 16:15 EOD chain at the bid; the 0.50-delta call on the live rule's
down+intra days). Policies over the next H sessions (21, 63), per event as % of 100 x strike:
  none          hold the shares
  live          live weak-day 0.50-delta call (the current rule)
  open_idle     sell at 09:35 on session 1, cash idle
  open_wheel    sell at 09:35 on session 1, then sell 0.20-delta puts again from that session's close (assigned again -> sell at the
                next 09:35 again)
  live_wheel    live rule, and once called away sell 0.20-delta puts again (assigned again -> live rule again)
open_wheel vs live_wheel is the fair test (both go back to selling puts). The weekend gap (Friday close -> Monday open) is taken in
every policy: assignment is known only after Friday's close.
Usage: deck-stack exec backend -- timeout 3000 env PYTHONPATH=/app python -W ignore engine/experiments/ideas100d/n411_assign_open.py"""
import os
src = open('engine/experiments/ttt_22_assignment_recovery.py').read().split('\n')
exec('\n'.join(src[:102]))
import engine.data as DA

P0935 = {}


def p0935(d):
    if d not in P0935:
        try:
            b = DA.bars_5m('QQQ', str(pd.Timestamp(d).date()))
            tt = pd.to_datetime(b.index).strftime('%H:%M')
            P0935[d] = float(b.close[tt == '09:30'].iloc[0]) if '09:30' in tt else np.nan
        except Exception:
            P0935[d] = np.nan
    return P0935[d]


def sim(e, H, mode):
    i0 = days.get_loc(e.d); end = min(i0 + H, len(days) - 1)
    shares, cash, call, put, sold_at = 100, 0.0, None, None, 1          # cash = premiums and trades; start = 100 shares bought at K
    cash -= 0                                                           # the strike cash was paid at assignment (base 100*K)
    for j in range(i0 + 1, end + 1):
        d = days[j]; S = B.close[d]; cx = False
        if put is not None and d >= put[2]:                             # put expiry
            if S < put[1]:
                shares = 100; cash -= 100 * put[1]; sold_at = j - i0 + 1  # assigned again: shares from the next session
            put = None
        if call is not None and d >= call[2]:
            if S > call[1]:
                cash += 100 * call[1]; shares = 0
            call = None; cx = True                                   # as ttt_22: no new call on the expiry session
        if mode.startswith('open') and shares and j - i0 >= sold_at:
            p = p0935(d)
            if not np.isfinite(p): p = B.open[d] if 'open' in B else S
            cash += 100 * p * (1 - 1e-4); shares = 0
        if mode in ('live', 'live_wheel') and shares and call is None and not cx and sig[d] and d in CALLS:
            c = CALLS[d].iloc[0]; cash += 100 * c.bid - FEE
            call = (c.expiration, c.strike, days[days.searchsorted(c.expiration, side='right') - 1])
        if mode in ('open_wheel', 'live_wheel') and not shares and put is None and d in PUTS:
            p = PUTS[d].iloc[0]
            if p.expiration <= days[-1]:
                cash += 100 * p.bid - FEE
                put = (p.expiration, p.strike, days[days.searchsorted(p.expiration, side='right') - 1])
    d = days[end]; S = B.close[d]; val = shares * S + cash
    if call is not None: val -= 100 * MID.get((d, call[0], call[1], 'C'), max(S - call[1], 0))
    if put is not None: val -= 100 * MID.get((d, put[0], put[1], 'P'), max(put[1] - S, 0))
    return (val - 100 * e.K) / (100 * e.K) + 0                           # base: 100 shares at K, i.e. the put loss counted from K


print(f"assignments {len(E)} ({E.d.min().date()}..{E.d.max().date()}; IS {(E.d < '2024').sum()}, OOS {(E.d >= '2024').sum()}); "
      f"weekday of the assignment session {E.d.dt.day_name().value_counts().to_dict()}")
chk = [run(e, 21, POL['live'])['ret'] - sim(e, 21, 'live') for e in E.itertuples()]
chk2 = [run(e, 21, POL['none'])['ret'] - sim(e, 21, 'none') for e in E.itertuples()]
print(f"replay check vs ttt_22 run(): live max abs diff {np.max(np.abs(chk)):.2e}, none {np.max(np.abs(chk2)):.2e}")
gap = []
for e in E.itertuples():
    j = days.get_loc(e.d) + 1
    if j < len(days):
        p = p0935(days[j]); gap.append((days[j], B.close[e.d], p, B.close[days[j]]))
G = pd.DataFrame(gap, columns=['d', 'c0', 'p935', 'c1']).set_index('d')
print(f"09:35 prices found {G.p935.notna().sum()} of {len(G)}; first-session move: close->09:35 mean {(G.p935 / G.c0 - 1).mean():+.2%}, "
      f"09:35->close mean {(G.c1 / G.p935 - 1).mean():+.2%} median {(G.c1 / G.p935 - 1).median():+.2%}")

MODES = ['none', 'live', 'open_idle', 'open_wheel', 'live_wheel']
for H in (21, 63):
    R = pd.DataFrame({m: [sim(e, H, m) for e in E.itertuples()] for m in MODES}, index=E.d) * 100
    print(f"\n== H = {H} sessions, per-event return % of 100 x strike")
    print(R.describe(percentiles=[.1, .5, .9]).T[['mean', '10%', '50%', '90%', 'min', 'max']].round(2).to_string())
    for a, b in (('open_idle', 'live'), ('open_wheel', 'live_wheel'), ('open_idle', 'none'), ('live_wheel', 'live')):
        dlt = R[a] - R[b]; isx = dlt.index < '2024'
        srt = dlt.sort_values()
        print(f"  {a} - {b}: all mean {dlt.mean():+.2f} median {dlt.median():+.2f} (n {len(dlt)}, changed {(dlt.abs() > 1e-6).sum()}) | "
              f"IS {dlt[isx].mean():+.2f} (n {isx.sum()}) | OOS {dlt[~isx].mean():+.2f} (n {(~isx).sum()}) | win {(dlt > 0).mean():.0%} | "
              f"w/o 5 best {srt.iloc[:-5].mean():+.2f} w/o 10 best {srt.iloc[:-10].mean():+.2f} | w/o 5 worst {srt.iloc[5:].mean():+.2f} | "
              f"worst {srt.iloc[0]:+.1f} best {srt.iloc[-1]:+.1f}")
