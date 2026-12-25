# Short-squeeze way in on the short-interest report (covering under way / shorts piling in): refuted

**Verdict: refuted.** Polygon short interest becomes usable 8 sessions after settlement. On that day, a high short-interest name
(>= 15% of shares at the previous report) is bought at the close if:
- covering: SI fell >= 10/20/40% (log) and the price rose >= 0/10/25% over the last 10 sessions (shorts buying into strength);
- piling: SI rose >= 10/20/40% and the price rose >= 0/10/25% (shorts adding into a rally, fuel for a squeeze).
Hold 5/10/20 sessions, stop none / -25%, cost 0.5% round trip >= $5, 1.5% under. Control: every report on the same names.
13,459 reports, 2020+. Script: `engine/experiments/squeeze_siprint.py`, output `squeeze_siprint.txt`.

| | walk-forward n | median | mean ex-top 5% | median ex-2021 |
|---|---|---|---|---|
| covering | 149 | -3.5% | -8.2% | -2.3% |
| piling | 85 | -5.7% | | |
| control, same years and exits | 11,145 | -1.7% to -1.9% | -3.1% | |

- IS-best covering (SI -40%, hold 10): IS -0.3%, OOS -0.9%. IS-best piling (SI +20%, price +10%, hold 10): IS +3.8% (n 42), OOS
  -5.8% (n 47). Flips.
- All reports, hold 5: IS -0.7%, OOS -1.5%. High short-interest names drift down after reports. Shorts are right on average,
  which is the short side (already in the short sleeves), not a way in.
