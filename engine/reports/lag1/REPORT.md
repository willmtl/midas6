# Indicators lagged one session (lag1)

Sessions 2020-03-02..2026-12-09, universe SPY, IWM, GLD, QQQ, GOOGL, MSFT, NVDA, AMZN, META, AAPL, SNDK, AMD, AVGO, MU, JPM, GS, BAC, XLF, XOM, CVX, XLE, UNH, LLY, ABBV, XLV, WMT, COST, KO, XLP, CAT, GE, XLI, TSLA, HD, capital 1,000,000 USD. Fills at next close (bid sell / ask buy). Every Ticker.ind column shifted one session (signals one day staler than the backtest's).

## Performance

| variant | cagr | total | vol | max_dd | sharpe | sortino | calmar | beta | alpha | up_capture | down_capture | cad_total | time_in_cash | avg_gross |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| L K+regime table | 0.081 | 0.689 | 0.067 | -0.089 | 0.754 | 1.149 | 0.907 | 0.097 | 0.039 | 0.173 | 0.116 | 0.799 | 0.607 | 0.176 |
| N L+SPY cash sleeve | 0.183 | 2.127 | 0.170 | -0.267 | 0.908 | 1.294 | 0.687 | 0.596 | 0.084 | 0.831 | 0.767 | 2.329 | 0.099 | 0.897 |

## P&L attribution (USD; realized by source, unrealized = open positions)

| variant | stock | puts | calls | dividends | interest | costs | unrealized |
| --- | --- | --- | --- | --- | --- | --- | --- |
| L K+regime table | 450,942 | 29,328 | 386 | 19,541 | 190,672 | -1,644 | -0 |
| N L+SPY cash sleeve | 1,913,239 | 59,009 | -560 | 147,548 | 59,073 | -7,195 | -44,295 |
