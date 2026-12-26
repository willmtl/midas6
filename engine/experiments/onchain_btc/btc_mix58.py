# BTC legs on top of the 58.1% long-only mix (user 2026-12-25: "you should have some btc technique in there"). Saved sleeve =
# trend AND NUPL > SMA180 AND +DI > -DI AND crowd filter, x1.5 near cost (dca_btc.py), optionally only while QQQ > 200d; capitulation
# DCA = test_j.py. BTC daily (UTC) returns compounded onto US sessions; prior-day signals; 10 bp per change; financing .5% on weight.
# Run from engine/experiments/onchain_btc (needs fetch_a.py + fetch_bnm.py data): python btc_mix58.py > ../../reports/btc_mix58.txt
src = open('../dca_martingale/dca_btc.py').read()
exec(src[:src.index("dd = P")])
import yfinance as yf


def strat(sg, cost=.001):                                            # test_j.py: prior-day position, cost per change
    pos = sg.reindex(idx).fillna(0).astype(float).shift(1).fillna(0); return pos * r - pos.diff().abs().fillna(0) * cost


nupl_dca = pd.Series(0.0, idx); cur = 0.0
for i, t in enumerate(idx):
    nu = NUPL.iloc[i]
    if nu > .6: cur = 0.0
    elif nu < 0 and t.day_of_week == 0: cur = min(1.0, cur + 1 / 52)
    nupl_dca.iloc[i] = cur

S = pd.read_parquet('../../.cache/combo_longonly3_S.parquet'); bill, ix = S.pop('bill'), S.index; IS = ix < pd.Timestamp('2024-01-01')
assert bill[ix.year == 2023].sum() > .03, "stale combo_longonly3_S.parquet (BIL bills ~0%): rerun engine.experiments.swing_wheel.combo_longonly3"
q = yf.download('QQQ', start='2018-01-01', progress=False, auto_adjust=True).Close.squeeze(); q.index = q.index.tz_localize(None)
gate = (q > q.rolling(200).mean()).reindex(idx, method='ffill').fillna(False)
on_us = lambda x: (1 + x).cumprod().reindex(ix, method='ffill').pct_change().fillna(0)   # calendar-day BTC returns -> US sessions
L = {'saved sleeve, QQQ > 200d gate': on_us(strat(SAVED * near * gate)), 'saved sleeve, no gate': on_us(strat(SAVED * near)),
     'capitulation DCA': on_us(strat(nupl_dca))}
base = S.G + .2 * S.P + .1 * S.bb + .4 * S.nb - .7 * .005 / 252
shs = lambda x: x.mean() / x.std() * 252 ** .5
cg = lambda x: (1 + x).prod() ** (252 / len(x)) - 1
md = lambda x: ((1 + x).cumprod() / (1 + x).cumprod().cummax() - 1).min()


def row(lbl, e, leg=None):
    x = e + bill; ex = e.drop(leg.nlargest(10).index) if leg is not None else e.drop(e.nlargest(10).index)
    yr = " ".join(f"{cg(x[ix.year == y]):+.0%}" for y in sorted(set(ix.year)))
    print(f"{lbl:44s} {cg(x):6.1%} {shs(e):4.2f} {md(x):6.1%} | IS {cg(x[IS]):6.1%} {shs(e[IS]):4.2f} | OOS {cg(x[~IS]):6.1%} {shs(e[~IS]):4.2f} {md(x[~IS]):6.1%} "
          f"| ex best 10 leg days {shs(ex):4.2f} | {yr}")


print(f"{'row':44s} full CAGR / Sharpe / DD | IS | OOS | Sharpe without best 10 days of the BTC leg | CAGR by year {sorted(set(ix.year))}")
row('58.1% mix (live)', base)
for k, b in L.items():
    print(f"\n{k}: alone Sharpe IS {shs(b[IS]):.2f} OOS {shs(b[~IS]):.2f}, corr with mix {b.corr(base):.2f}")
    for w in (.1, .2, .3, .4):
        row(f'  + {w:.0%}', base + w * b - w * .005 / 252, w * b)
print()
for ws, wd in ((.2, .1), (.2, .2), (.3, .2)):
    b = ws * L['saved sleeve, QQQ > 200d gate'] + wd * L['capitulation DCA']
    row(f'saved gated {ws:.0%} + capitulation {wd:.0%}', base + b - (ws + wd) * .005 / 252, b)
print("\nnow:", f"NUPL {NUPL.dropna().iloc[-1]:.2f}, saved sleeve on {bool(SAVED.iloc[-1])}, QQQ gate {bool(gate.iloc[-1])}, DCA position {nupl_dca.iloc[-1]:.0%}, data to {idx[-1].date()}")

print("\nrobustness, saved gated 20% + capitulation 20% (realistic: IBIT in US hours, one more day of lag, 30 bp per change)")
lag = lambda sg, c: on_us((sg.reindex(idx).fillna(0).astype(float).shift(2).fillna(0) * r) - sg.reindex(idx).fillna(0).astype(float).shift(2).diff().abs().fillna(0) * c)
for lbl, sv, dc in (('as tested', L['saved sleeve, QQQ > 200d gate'], L['capitulation DCA']),
                    ('30 bp per change', on_us(strat(SAVED * near * gate, .003)), on_us(strat(nupl_dca, .003))),
                    ('+1 day lag, 30 bp', lag(SAVED * near * gate, .003), lag(nupl_dca, .003))):
    b = .2 * sv + .2 * dc; e = base + b - .4 * .005 / 252
    row(f'  {lbl}', e, b)
    n20 = ix.year != 2020
    print(f"    ex-2020: mix {cg((base + bill)[n20]):.1%} / {shs(base[n20]):.2f} -> {cg((e + bill)[n20]):.1%} / {shs(e[n20]):.2f}")

# per-$1 BTC legs for mix_unlevered.py: sleeve / 1.5 (max position 1.5 near cost) so it never exceeds its capital; realistic = +1 day lag, 30 bp
pos = lambda sg: sg.reindex(idx).fillna(0).astype(float).shift(2).fillna(0).reindex(ix, method='ffill').fillna(0)
pd.DataFrame({'btc sleeve gated': lag(SAVED * near * gate / 1.5, .003), 'btc sleeve': lag(SAVED * near / 1.5, .003),
              'btc capitulation': lag(nupl_dca, .003), 'pos btc sleeve gated': pos(SAVED * near * gate / 1.5),
              'pos btc sleeve': pos(SAVED * near / 1.5), 'pos btc capitulation': pos(nupl_dca)}).to_parquet('../../.cache/btc_legs.parquet')
