# Direction 3 (Sharpe 4 without shorts): the same wheel on SPY and IWM priced at the 15:50 NBBO (ThetaData chain_at, fetched once and cached),
# vs the close-based etf_wheels.py (SPY 16.26 / 0.91, IWM 11.11 / 0.71). Then corr and blends with stack + sleeve.
import engine.data as D
_c = D.chain_eod
def chain_eod(tk, year, max_dte=60):
    if tk not in ('SPY', 'IWM'): return _c(tk, year, max_dte)
    df = D.chain_at(tk, year, '15:50', max(max_dte, 60))
    return df[(df.expiration - df.date).dt.days <= max_dte].assign(close=lambda x: (x.bid + x.ask) / 2)
D.chain_eod = chain_eod
src = open('engine/experiments/swing_wheel/etf_wheels.py').read().replace("('GLD', 'TLT', 'XLE', 'XLV', 'XLP', 'IWM', 'SPY')", "('SPY', 'IWM')")
exec(src)
