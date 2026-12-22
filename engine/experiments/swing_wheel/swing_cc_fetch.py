# Data for swing_cc_intraday.py: Polygon 5m bars (20 sessions warmup .. exit) and ThetaData 5m whole-chain NBBO for every
# expiration 1-2 sessions out, on each session of the 4% day pullback10 trades (2020-03+). Serial (one ThetaData session).
import pandas as pd, polars as pl
import engine.data as D
T = pd.read_csv('engine/.cache/swing_entry.csv', parse_dates=['d_in', 'd_out'])
G = T[(T.entry == 'pullback10') & T.rule.str.contains('4%') & (T.d_in >= '2020-03-02') & (T.t != 'FB_old')]   # FB_old rows duplicate META
CAL = D.bars('QQQ').index
def expirations(t):   # no listing (e.g. FB_old) -> empty
    def build():
        x = D._theta_call(lambda c: c.option_list_expirations(symbol=t).to_pandas(), t)
        return pd.DataFrame({'expiration': pd.Series(dtype=str)}) if x is None else x
    return D._cached(f'expirations/{t}', build)
def plan():
    """[(t, session, expiration)] chain fetches; expiration 1-2 sessions after the session, sessions d_in .. d_out-1, plus d_out buybacks."""
    out = []
    for _, x in G.iterrows():
        ex = pd.to_datetime(expirations(x.t).expiration).drop_duplicates().sort_values()
        ss = CAL[(CAL >= x.d_in) & (CAL < x.d_out)]
        for d in ss:
            k = CAL.get_loc(d)
            for e in ex[(ex > d) & (ex <= CAL[min(k + 2, len(CAL) - 1)])]:
                out.append((x.t, d, e))
                if e > x.d_out: out.append((x.t, x.d_out, e))
    return sorted(set(out), key=lambda r: (r[1], r[0]))
if __name__ == '__main__':
    for _, x in G.iterrows():
        for d in CAL[(CAL >= CAL[max(CAL.get_loc(x.d_in) - 20, 0)]) & (CAL <= x.d_out)]: D.bars_5m(x.t, str(d.date()))
    P = plan(); print('chain fetches', len(P), flush=True)
    for i, (t, d, e) in enumerate(P):
        D.chain_5m(t, str(d.date()), str(e.date()))
        if i % 50 == 0: print(i, t, d.date(), e.date(), flush=True)
    print('done')
