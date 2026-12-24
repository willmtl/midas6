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
- Short stock + long call (price >= $10, 53 events with 15:50 quotes, fetched by direct ThetaData login `THETA_DIRECT=1`):
  - Plain short on the same 53: median +4.4%, without the top 5% +3.8%, worst 5% -19%, worst -60%; out-of-sample (n 25)
    median +10.0%, ex-top5% +6.8%. The >= $10 optionable names short better than the whole set (small n, look-ahead free but post-hoc).
  - Exit: the call is sold at the 15:50 bid, or exercised to cover the short when intrinsic is worth more (first run sold at the
    bid only; illiquid names like TSL bid far below intrinsic, which left the worst trade at -59% despite the call).
  - First expiration >= 30 days (n 53):
    - Call at 1.15x spot (premium median 7.9%): median -4.2%, ex-top5% -2.5%, worst 5% -20%, worst -30%; OOS median -4.3%.
    - Call at 1.25x (premium 5.6%): median -4.2%, ex-top5% -2.5%, worst -36%; OOS median -2.5%.
    - Call at 1.40x (premium 4.2%): median -1.4%, ex-top5% -1.7%, worst -48%; OOS median -0.8%.
  - First expiration >= 45 days (`DTE=45`, n 34; plain short on the same 34: median +4.2%, ex-top5% +4.8%, worst -60%):
    - Call at 1.10x (premium median 10.6%): median -4.2%, ex-top5% -2.2%, worst 5% -18%, worst -28%; OOS median -3.9%.
    - Call at 1.15x (premium 9.4%): median -4.2%, ex-top5% -1.6%, worst -33%.
    - Call at 1.25x (premium 8.0%): median -3.6%, ex-top5% -1.0%, worst -38%.
  - The call does cap the worst trade (-60% to about -30%), but the premium turns a +4% median into about -4% at every strike
    and tenor. Refuted. Rows/txt for 45 days: `regsho_short_borrow_dte45_rows.csv`, `regsho_short_borrow_dte45.txt`.
- Plain long put instead of the short (same names, bought at the 15:50 ask, sold at the exit-day bid or exercised if worth
  more; P&L as % of the premium paid):
  - 30 days, at the money (n 60, premium median 12.4% of spot): median -45%, win 33%, ex-top5% -30%; IS -63%, OOS -32%.
  - 30 days, 10% out of the money (premium 8.5%): median -74%, win 27%; IS -88%, OOS -47%.
  - 45 days, at the money (n 37, premium 15.5%): median -30%, win 38%; IS -45%, OOS -19%.
  - 45 days, 10% out of the money (premium 11.1%): median -47%, win 30%; IS -67%, OOS -30%.
  - Short stock on the same events: median +4.2 to +4.4% of spot. The put costs 8-16% of the stock price for a 20-session
    hold because the 76% borrow fee and the high volatility are priced in; the stock's drop does not cover it. Refuted.
  - Follow-up lead (backlog): plain short of >= $10 optionable Reg SHO joiners, shortable at IB, sized small for the -60% tail.

Answers the earlier question "can a stop loss make shorting safe here": no. Stops cut median returns without capping the worst
case (gaps). Only a long call caps it, and there is no positive base to pay for the premium.
