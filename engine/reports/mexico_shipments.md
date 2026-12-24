# EWW on Mexico shipment data vs recent returns (List 12 #75, 2026-12-24)

Script `engine/experiments/mexico_shipments.py`, raw `mexico_shipments.txt`. Data: EODHD calendar MX 'Auto Exports' and
'Industrial Production' 2019-01..2026-11 (279 releases); EWW daily bars; peso EODHD `USDMXN.FOREX`.

**Signal**: surprise = actual − estimate (− previous when no estimate). Divergence rule: trade the surprise's sign when EWW's last
21 sessions went the other way; entry at the release-day open, 5 / 21 sessions. Controls on the same days: the peso's 21d move
in place of the data (peso-only rule) and a plain fade of the last 21 sessions (reversal only). "1/month" keeps the first release
per month.

**Result** (rule sums in % points, "ex" = without the top 10%):

| period | rule | f21 all sum / ex | f21 1/month sum / median / ex |
|---|---|---|---|
| IS 2019-23 | data surprise | +49.9 / −32.3 | +15.4 / +1.46 / −40.4 |
| IS 2019-23 | peso 21d | −30.6 / −45.0 | −23.0 / −0.52 / −29.8 |
| IS 2019-23 | reversal only | +91.0 / −113.1 | +2.7 / +0.28 / −73.2 |
| OOS 2024+ | data surprise | +134.0 / +51.0 | +49.0 / +1.88 / +13.9 |
| OOS 2024+ | peso 21d | +78.4 / +46.8 | +40.6 / +4.43 / +24.8 |
| OOS 2024+ | reversal only | +231.1 / +101.2 | +56.2 / +2.13 / +21.8 |

- IS: the data rule is negative once the top 10% is removed.
- OOS: it turns positive, but a plain fade of EWW on the same days does as well or better, so the shipment data adds nothing.
- **Verdict: refuted**: data adds nothing beyond reversal. EWW spreads not priced.
- Unblock/next: OOS EWW mean reversion (2024+) is a regime effect, not this idea; not chased.
