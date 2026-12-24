# Cash merger closes: options on the target are adjusted to deliver the cash deal price, and OCC accelerates their
# expiration so an ITM call pays exactly (deal - strike) a few days after the close. Last executable exit = selling at
# the 15:50 bid on the final trading sessions. Gap = (deal - K - bid) / (deal - K): what holding for settlement adds.
# Six all-cash deals; one ThetaData bulk quote (15:50, every expiration) per name per session, last 3 sessions.
# Output: stdout (saved as engine/reports/cash_merger_exit.txt)
import pandas as pd, engine.data as D

DEALS = {'ATVI': (95.00, '2023-10-12'), 'HZNP': (116.50, '2023-10-05'), 'SGEN': (229.00, '2023-12-13'),
         'SPLK': (157.00, '2024-03-15'), 'CTLT': (63.50, '2024-12-17'), 'JNPR': (40.00, '2025-07-01')}
out = []
for tk, (deal, last) in DEALS.items():
    for d in pd.bdate_range(end=last, periods=3):
        q = D._theta_call(lambda c: D._chain_frame(c.option_history_quote(symbol=tk, expiration='*', date=d.date(), interval='1m',
                          start_time='15:50:00', end_time='15:50:00')), f'{tk} {d:%Y-%m-%d}')
        if q is None or not len(q):
            out.append(f'{tk} {d:%Y-%m-%d}: no quotes'); continue
        q = q.to_pandas() if hasattr(q, 'to_pandas') else q
        right = q.right.astype(str).str.upper().str[0]
        c = q[(right == 'C') & (q.strike < deal * 0.95) & (q.strike > deal * 0.5) & (q.bid > 0)].copy()
        c['iv'] = deal - c.strike
        c['gap_bid'] = (c.iv - c.bid) / c.iv * 100
        c['gap_mid'] = (c.iv - (c.bid + c.ask) / 2) / c.iv * 100
        c['usd'] = (c.iv - c.bid) * 100
        out.append(f'{tk} {d:%Y-%m-%d} deal {deal}: ITM calls with a bid n {len(c)} | intrinsic minus bid median {c.gap_bid.median():.2f}% '
                   f'(min {c.gap_bid.min():.2f}%, max {c.gap_bid.max():.2f}%) = ${c.usd.median():.0f}/contract (max ${c.usd.max():.0f}) | '
                   f'vs mid {c.gap_mid.median():.2f}% | median call bid-ask ${((c.ask - c.bid) * 100).median():.0f}')
print('\n'.join(out))
