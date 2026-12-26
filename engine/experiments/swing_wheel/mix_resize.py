"""Can the main strategy (mix_sweep.py, IS Sharpe >= 3.1) be run with a wheel that cannot resize freely every day? (user 2026-12-26:
"lets test it all"; puts can be bought back early when in profit to fund stock signals). mix_sweep resized the stack daily at 2 bp.
1. cost of shrinking the wheel early: half bid/ask of QQQ 5-9 DTE puts 1.5-4% OTM (~0.20 delta; shortcut: moneyness, not delta)
   at 15:50, in bp of strike (cash-secured notional), 2020-26 cached chains; plus $0.65 a contract.
2. resize rules (target stack = 1 - overlay use, as in mix_sweep; when the stack is above target the overlays are cut pro rata
   to the free capital, never levered):
   daily          resize every day (mix_sweep)
   early close    shrink any day (buy back puts), grow only on the weekly roll day (last session of the week)
   weekly         resize only on the roll day
   band 10%       resize any day, only when |target - stack| > 10% of equity
   each at 2 / 5 / 10 / 20 bp per unit of stack change.
3. shares leg at 2% per trade (weight 40%) instead of 3.6% (72%), rest of the weights as adopted.
Usage: python -m engine.experiments.swing_wheel.mix_resize > engine/reports/mix_resize.txt"""
src = open('engine/experiments/swing_wheel/mix_sweep.py').read()
exec(src[:src.index('print(f"overlay activity')])
W0 = np.array([.72, .22, 0, .04, 0, 0, .18, .20, .44])               # adopted 2026-12-25, order of O.columns
W2 = W0.copy(); W2[0] = .40                                         # shares leg 2% per trade x 20 = 40%

hs = []
for y in range(2020, 2027):
    try: ch = D_.chain_at('QQQ', y)
    except Exception as ex: print(f"  chain {y}: {ex}"); continue
    q_ = D_.bars('QQQ').close.astype(float); q_.index = pd.to_datetime(q_.index).normalize()
    ch = ch[(ch.right.astype(str).str.upper().str[0] == 'P') & (ch.bid > 0)].copy()
    ch['spot'] = q_.reindex(ch.date.dt.normalize()).to_numpy(); ch['dte'] = (ch.expiration - ch.date).dt.days
    ch = ch[(ch.dte >= 5) & (ch.dte <= 9) & (ch.strike <= .985 * ch.spot) & (ch.strike >= .96 * ch.spot)]
    hs.append(pd.DataFrame({'y': y, 'hs': (ch.ask - ch.bid) / 2 / ch.strike * 1e4 + .65 / ch.strike}))
hs = pd.concat(hs)
print("1. half bid/ask of a ~0.20 delta 7-day QQQ put at 15:50, bp of strike (+ $0.65 a contract): median / 90th pct by year")
for y, h in hs.groupby('y').hs: print(f"  {y}: {h.median():.2f} / {h.quantile(.9):.2f} bp ({len(h)} quotes)")
print(f"  all: {hs.hs.median():.2f} / {hs.hs.quantile(.9):.2f} bp; assigned shares sold ~1 bp. Grid below: 2 / 5 / 10 / 20 bp per unit of stack change")

roll = np.r_[ix[1:].isocalendar().week.to_numpy() != ix[:-1].isocalendar().week.to_numpy(), True]   # last session of each week


def sim(w, rule, cost):
    u = Av @ w; tgt = np.clip(1 - u, 0, 1); s = np.empty(len(ix)); cur = tgt[0]
    for t in range(len(ix)):
        if rule == 'daily' or (rule == 'weekly' and roll[t - 1 if t else 0]) or (rule == 'band 10%' and abs(tgt[t] - cur) > .10):
            cur = tgt[t]
        elif rule == 'early close':
            cur = min(cur, tgt[t]) if not roll[t - 1 if t else 0] else tgt[t]   # the roll was decided at the prior week's close
        s[t] = cur
    k = np.where(u > 1e-9, np.minimum(1, (1 - s) / np.where(u > 1e-9, u, 1)), 1)
    e = k * (Ov @ w) + s * Gv - np.abs(np.diff(s, prepend=s[0])) * cost
    return pd.Series(e, ix), s, k


print(f"\nrow                                full CAGR / Sharpe / DD | IS | OOS | ex-2020 | ex best 10 days of the mix | CAGR by year {sorted(set(ix.year))}")
row("stack alone", S.G)
for nm, w in (('shares leg 3.6%/trade (adopted)', W0), ('shares leg 2%/trade', W2)):
    print(f"\n=== {nm} ===")
    for rule in ('daily', 'early close', 'weekly', 'band 10%'):
        for cost in (2e-4, 5e-4, 1e-3, 2e-3):
            e, s, k = sim(w, rule, cost); row(f"{rule}, {cost * 1e4:.0f} bp", e)
            if cost == 2e-4:
                print(f"    stack changes on {(np.abs(np.diff(s)) > 1e-9).mean():.0%} of days, turnover {np.abs(np.diff(s)).sum() / (len(ix) / 252):.1f}x a year;"
                      f" overlays cut on {(k < 1 - 1e-9).mean():.0%} of days (mean cut on those {1 - k[k < 1 - 1e-9].mean() if (k < 1 - 1e-9).any() else 0:.0%})")
