# SMH vs QQQ after TSMC monthly sales (List 7 #2, 2026-12-23)

Script `engine/experiments/smh_tsmc_sales.py`, raw `smh_tsmc_sales.txt`.

**Partial data.** investor.tsmc.com sits behind a Cloudflare challenge (HTTP 403), so the actual release dates and revenue
figures are not available here. Proxy setup:
- Release day = the last Taiwan session on or before the 10th. TSMC posts after the Taiwan close.
- Surprise = 2330.TW's next-session return minus TAIEX (EODHD).
- Trade starts at the first US open after that Taiwan session (the first executable US quote).
- Measure: SMH minus QQQ (the control), signed by the surprise.
- 95 release months from 2016. Control = every other US session, signed by the same day's 2330.TW excess.

| signed SMH-QQQ | IS 2016-23 (n 59) | OOS 2024+ (n 36) | control days IS / OOS |
|---|---|---|---|
| open → close | +0.6 bp, hit 51% | -5.6 bp, hit 42% | +3.6 / -2.7 bp |
| open → +5 closes | **+31 bp, hit 61%, t 1.8** | -15 bp, hit 50% | -5.5 / +9.5 bp |
| big half of surprise, +5 | +28 bp, hit 63%, t 2.0 | +6 bp (median), trimmed mean -41 bp | |

- Nothing on the day itself: SMH-QQQ ignores TSMC's Taiwan reaction once the US opens.
- The IS +5 day drift (+31 bp, 61%) **does not hold OOS** (-15 bp, 50%; big surprises have a trimmed mean of -41 bp).
  The largest OOS surprises go both ways: 2024-07-11 +1.8% surprise, SMH-QQQ -5.0%; 2026-05-11 -2.8% surprise, -3.6%.
- **Options not priced:** the share effect fails OOS.
- Unblocks: exact release timestamps and revenue YoY/MoM vs consensus (MOPS monthly revenue or a non-Cloudflare source).
  The approximate dates add noise, but the release is always before the US open of the day used, so the sign test is
  not look-ahead.
