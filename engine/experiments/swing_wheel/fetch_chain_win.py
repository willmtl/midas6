"""Fetch end-of-day chains up to 130 DTE over each 4% pullback swing trade's hold (2020+), for 60/90 DTE call tests.
Run: deck-stack exec backend -- sh -c "timeout 2400 env THETA_DIRECT=1 THREADS=1 PYTHONPATH=/app python engine/experiments/swing_wheel/fetch_chain_win.py"
then bash engine/cache_share.sh publish"""
import pandas as pd
import engine.data as D
T = pd.read_csv('engine/.cache/swing_entry.csv', parse_dates=['d_in', 'd_out'])
T = T[(T.entry == 'pullback10') & T.rule.str.contains('4%') & (T.d_in >= '2020-01-01')]
for i, x in enumerate(T.itertuples()):
    df = D.chain_win(x.t, f'{x.d_in:%Y-%m-%d}', f'{x.d_out:%Y-%m-%d}')
    print(i, x.t, x.d_in.date(), len(df), flush=True)
