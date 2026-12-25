# Gamma squeeze: near-the-money call open interest vs share volume as the squeeze fuel: refuted

**Verdict: refuted.** Dealers who are short calls must buy shares as the price rises, so heavy call open interest from spot up to 1.5x
spot vs the stock's own volume should mark the alarms that turn into squeezes. Log 207 used option volume and skew; this test uses
ThetaData open interest (DTE <= 60, as of the prior close, known on the day).
Events: the same 1,993 first-day top-2% alarm events as squeeze_combo (2020+), 94% with options. Features per event:
- call OI: call open interest, strike spot..1.5x spot, DTE <= 45, x 100 shares / 20-session average share volume (log1p);
- call OI change: log change d-5 -> d;  call/put: log call / put open interest (all strikes).
Label: log 187 (+50% run in 10 sessions). IS 2020-23, OOS 2024+. Script `engine/experiments/squeeze_gamma.py`, output
`squeeze_gamma.txt`; data cached in `studies/squeeze_oi`.

| AUC IS / OOS | top-third precision IS / OOS (base 7.5% / 5.5%) |
|---|---|
| alarm score 0.500 / 0.584 | 7.7% / 5.8% |
| call OI 0.423 / 0.520 | 6.1% / 5.6% |
| call OI change 0.502 / 0.487 | 8.3% / 4.2% |
| call/put 0.376 / 0.499 | 4.8% / 5.1% |
| combined (IS-fit logistic) 0.628 / 0.521 | 10.4% / 6.7% |

- Call open interest points the wrong way IS (hits had less, 0.09 vs 0.15) and is flat OOS. Call/put flips from 0.38 to 0.50: no
  stable sign. The combined score's IS edge is the fit: 0.63 -> 0.52 OOS.
- Buying the next open (time 10, stop -25%, target +30%): all events IS -3.0% / OOS -0.1% median; call-OI top third -3.9% / -0.9%;
  combined top third -4.4% / +1.0% (n 206, mean ex-top 5% +0.1%). Every grid cell is negative IS; the one positive OOS median is
  the overfit combo after a -4.4% IS. Not a way in.
