# Reg SHO threshold-list shorts with real IBKR borrow, stops and a call hedge

Script: `engine/experiments/regsho_short_borrow.py`. Raw output: `regsho_short_borrow.txt`, rows `regsho_short_borrow_rows.csv`.
Events: the 329 treated rows of `regsho_threshold_breakout_rows.csv` (Nasdaq name joins the threshold list within 5 sessions of a
20-session closing-high breakout). Short at the next open, cover at the close 20 sessions after the join. Split-adjusted inside the
window. Borrow from `engine.data.borrow()` (IBorrowDesk/IBKR): entry fee and availability from the last row in the 7 days before
entry (no look-ahead), fee accrued daily /360. 20 bp a side. In-sample to 2023, out-of-sample 2024+.

## Result: REFUTED

- The gross short looks great (median +16.1%, win 68%), but that is almost all in names IBKR could not lend or charged
  huge fees. Only 71% had an IB row with shares available. Entry fee median 76%, p90 683%. Fee doubled while held in 14%.
- Shortable at IB, after real borrow and costs (n 232): median +2.3%, without the top 5% -3.9%, worst 5% -60%, worst -209%.
  In-sample median +0.1%, out-of-sample +3.0% but ex-top5% -3.6%. The tail kills it.
- By entry fee: <=1% median -9.6% (n 10); 1-10% median +2.6%, ex-top5% +2.5%, worst -80% (n 57, the only bucket that is not
  negative without its winners; too few and too fat-tailed to trade); 10-50% -2.2%; >50% +5.8% median but ex-top5% -3.6%.
- Buy stops make it worse at every level: the path reaches +25% in 35% of trades, +40% in 21%, +100% in 8%, so stops get hit
  on the noise and the gaps still go through them.
  - Stop +15%: median -12.7%, worst -136% (gapped opens).
  - Stop +25%: median -3.8%, out-of-sample -8.5%.
  - Stop +40%: median -1.3%, worst -140%.
- Short stock + long call: not testable from cache. Only 1 event had cached 15:50 quotes for the first expiration >= 30 days;
  put_spread_leads cached other expirations/days. A ThetaData refetch for ~114 names ran over an hour and the
  deck connection dropped twice. Put debit spreads on the same events already failed (put_spread_leads), and the plain
  shortable short has no edge to protect, so the hedge cannot rescue it. Not worth the refetch.

Answers the earlier question "can a stop loss make shorting safe here": no. Stops cut median returns without capping the worst
case (gaps). Only a long call caps it, and there is no positive base to pay for the premium.
