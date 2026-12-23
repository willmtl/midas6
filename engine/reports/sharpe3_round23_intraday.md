# Sharpe-3 round 23: intraday momentum and overnight drift on ETF 1-minute bars (refuted)

- Data: EODHD 1-minute bars (EODHD_API_KEY), regular hours, 2020-01-02 to 2026-12-11, about 680k bars and 1746 days per ETF. Fetch `backend/sharpe3_intraday_fetch.py` → `backend/_intraday/<T>.parquet`; endpoint probe `backend/eodhd_probe.py` (intraday 1m OK from 2020, news sentiment and insider transactions OK; US options marketplace 403, short interest 404).
- Test: `backend/sharpe3_intraday.py` → `_intraday_sig.csv`. Judged on SPY QQQ IWM DIA TLT IEF (the other 6 ETFs were still downloading).
- Rules, flat overnight unless stated, 1.5 bp per side (3 bp per trading day):
  - first 30m: sign(prior close → 10:00) × return 15:30 → 16:00 (Gao-Han-Li-Zhou intraday momentum).
  - open to 15:30: sign(open → 15:30) × return 15:30 → 16:00.
  - overnight: always long close → next open.
  - basket = per-ETF streams scaled by IS vol, averaged.
- Sharpe (IS 2020-03-03..2022, OOS 2023+):

| stream | net IS | net OOS | gross IS | gross OOS |
|---|---|---|---|---|
| SPY first 30m | −1.34 | −1.85 | −0.33 | 0.27 |
| SPY open to 15:30 | −1.00 | −3.47 | 0.02 | −1.33 |
| SPY overnight | −0.05 | 0.42 | 0.39 | 1.19 |
| QQQ overnight | −0.03 | 0.69 | 0.37 | 1.25 |
| IWM overnight | 0.66 | 0.47 | 1.03 | 1.04 |
| TLT first 30m | −1.47 | −2.43 | 0.33 | 1.36 |
| basket first 30m | −2.94 | −5.77 | −0.33 | 0.52 |
| basket open to 15:30 | −1.74 | −6.37 | 0.93 | −0.65 |
| basket overnight | −0.69 | −0.55 | 0.21 | 0.63 |

- Even before costs, no stream reaches the 1.74 needed at zero correlation with p4, and none is positive both IS and OOS above 1.1. The last-half-hour momentum documented for 1993-2013 is gone in 2020-2026 SPY (gross ≈ 0). The overnight drift is real but small (gross about 1.0-1.25) and the daily round trip costs more than it earns. No IS weight would be picked, so no p4 blend was run. Verdict: refuted.
- Best result unchanged: p4 + .5 earnings yield, OOS 2.62.
- Update, all 12 ETFs (adds GLD SLV USO XLE XLF EEM): basket first 30m net IS −3.27 / OOS −5.49 (gross −0.20 / 0.53); basket open to 15:30 net −2.36 / −6.33 (gross 1.06 / −0.98); basket overnight net −0.20 / −0.01 (gross 0.53 / 1.04). Best single stream GLD overnight net IS −0.16 / OOS 0.92 (gross 0.45 / 1.39); GLD first 30m gross 0.93 / 1.44 but net −2.42 / −1.56. Verdict unchanged: refuted.
