# Options on VIX futures vs VIX index options (List 12, idea 87)

## Idea
At matched premium and hedge horizon, compare Cboe options on VIX futures with standard VIX index options; score which pays during the basket's losses, accounting for settlement (cash on SOQ vs a futures position at exercise).

## Status: blocked
- No quotes for options on VIX futures on disk; ThetaData covers listed equity/index options (OPRA), not CFE futures options. No CFE futures data either.

## Partial result (from earlier work)
- VIX index call spreads vs QQQ put spreads at the same dollars during live-put weeks (RESEARCH_LOG, wheel hedge batch, item 9): VIX paid $0.32-0.49 per $ spent, edge -1.3 to -4.5; QQQ put spreads paid $0.80 per $. VIX calls are already refuted as a hedge for this basket, so the futures-option variant would have to beat a losing benchmark.
- VIX vs VXN regime choice (2026-12-17, `wheel_vix_regime.py`) also did not help.

## What would unblock it
- CFE options-on-VIX-futures quotes (Cboe DataShop / Databento CFE). Then: same budget, same 30d horizon, score on the basket's 10 worst weeks and on payoff timing vs the drawdown trough.
