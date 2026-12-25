# Squeeze signals as an accelerant to our techniques (log 236)

Script: `engine/experiments/squeeze_accel.py`; raw output `squeeze_accel.txt`. No fetch.

Logs 187-225 found no long squeeze trade of its own. Question here: do short interest, days to cover, the squeeze alarm score
or squeeze waves boost a technique we already run? IS 2016/2020-23, OOS 2024+; median, mean ex-top 5%, win.

## (a) Buyback authorization lead (auth >= 5% of cap, cap >= $1B, day-after open -> close)
665 events, 376 with short interest. Top third by SI / shares (>= 3.9%):
- open -> close IS median +0.44%, mean ex-top 5% -0.57% | OOS +0.50%, -0.16% vs rest IS +0.43%, -0.03% | OOS +0.26%, +0.22%.
- 5-session hold worse on high SI (OOS median -0.80% vs -0.11%).
- Days to cover top third: worse than rest in both halves. Squeeze score top third: n 22 / 24, OOS 5-session -1.70% median.
- SI >= 10%: OOS median +1.00%, ex-top 5% +0.72% (n 23) but IS +0.45%, -0.01% (n 15). SI >= 15%: n 1 / 6.
Verdict: no accelerant. High SI tilts the tail worse, not better; the SI >= 10% OOS bump has n 23 and no IS support.

## (b) Live stack (QQQ put wheel): squeeze waves as timing
Most-shorted top-10% basket beat the universe by x over k sessions; QQQ next open -> close h later, share of next-7-session lows <= -3%.
- 5% over 10 sessions (10% of days): h20 median IS +3.72% vs +2.34% off, OOS +1.68% vs +1.55%; 7d -3% risk IS 27% vs 36%, OOS 31% vs 30%.
- 5% over 5 sessions (4%): IS h20 +4.90% / risk 22% but OOS h20 -1.76% / risk 52% (n 23): flips sign.
- 10% over 10 (1%): OOS n 3, all down. 10% over 20 (6%): h20 IS +3.14% OOS +1.97% vs off +2.49% / +1.50%, risk 33/26% vs 35/30%.
- 15% over 20 (1%): n 18 / 2.
Verdict: no usable timing. Mild IS lift on the broad waves shrinks to noise OOS; the sharp waves flip sign OOS on tiny n.
Neither "sell more puts on waves" nor "pause the wheel on waves" is supported.

## Not tested
- Short-side techniques (Reg SHO short lead, reverse-split short): user does not short; log 187 already found the alarm no help there.
- Borrow-stress dip lead: n 13-14, too few to split.
- Shrinker / FCF-yield books: monthly large-cap books, short interest near zero on their names; no plausible channel.
