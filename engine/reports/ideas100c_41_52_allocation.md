# Ideas 41-52 and 66: capital allocation inside the main strategy (2026-12-26)

Script: `engine/experiments/ideas100c/n41_52_alloc.py` (harness `bh.py`: rerun live stack, main weights; Docker,
`deck-stack exec backend`). The stack holds whatever the overlays do not use, so any cut goes to the stack unless a row says otherwise.
Scaling a column by g: return and activity both times g, minus 10 bp per unit change of g x activity (BTC legs: 30 bp, as the BTC gate).
Shortcut: the per-$1 streams are scaled daily, not rebuilt trade by trade (except idea 44).

Baseline (rerun main, main weights): 60.3 / 2.66 / -12.4; IS 2020-23 70.5 / 2.93; OOS 2024+ 48.1 / 2.29; without the top 10 days 49.9 / 2.39.
Overlays' use at main weights: median 24%, max 98%. Goal = beat the baseline on CAGR and Sharpe in IS, OOS and without the top 10 days.

| idea | rule | full CAGR / Sharpe / DD | vs baseline IS / OOS / ex-top10 (CAGR, Sharpe) | max use | verdict |
| --- | --- | --- | --- | ---: | --- |
| 41 | VIX/VIX3M > 1.05: overlays x0.5, freed cash to the stack | 60.4 / 2.69 / -12.4 | -0.7/+0.03, +0.8/+0.04, +0.5/+0.04 | 98% | lead holds (Sharpe up everywhere, IS CAGR -0.7); stack is the right home |
| 41 | same, freed cash to T-bills | 59.7 / 2.69 / -12.4 | -1.7/+0.02, +0.5/+0.04, -0.0/+0.03 | 98% | worse than to the stack in all three |
| 41 | same, freed cash to GLD | 59.5 / 2.67 / -12.4 | -1.7/+0.01, +0.2/+0.02, -0.3/+0.01 | 98% | worse than to the stack in all three |
| 42 | BTC legs by 60d BTC-QQQ correlation 0.3/0.6 | 59.3 / 2.66 / -12.4 | -1.9/-0.01, -0.0/+0.02, -1.0/-0.00 | 98% | killed |
| 42 | neighbours 0.2/0.5, 0.4/0.7 | 58.2 / 2.66; 59.9 / 2.66 | -4.1/-0.04 ...; -0.7/+0.00 ... | 98% | killed (same sign) |
| 43 | overlay priority queue | - | - | 98% | moot: overlays never want more than equity (0 days > 100%, 3 days > 95%) |
| 44 | shares slot = free cash / free slots | 63.9 / 2.55 / -12.3 | +5.9/-0.19, +1.0/+0.01, -0.2/-0.11 | **214%** | killed (needs margin, Sharpe down) |
| 45 | CALM 12% (egg 3m > +20%) from the stack | 60.9 / 2.70 / -11.6 | -0.1/+0.01, +1.3/+0.08, +0.7/+0.04 | **110%** | fails IS CAGR and needs margin on some days (= idea 40) |
| 45 | CALM 12% from the BTC legs | 59.4 / 2.68 / -11.6 | -1.2/+0.00, -0.6/+0.03, -0.8/+0.02 | 110% | killed |
| 45 | CALM 12% from all overlays pro rata | 59.1 / 2.67 / -11.6 | -2.3/-0.04, -0.0/+0.07, -1.1/+0.01 | 98% | killed |
| 46 | cash floor 3 / 5 / 8% | 59.0 / 58.1 / 56.8 | IS -1.6 / -2.6 / -4.2 CAGR, OOS -1.0 / -1.8 / -2.8 | 100% | killed (0 overdraft days; the floor just idles cash) |
| 47 | stack floor 30% | 59.7 / 2.66 / -12.4 | -0.6/+0.00, -0.7/-0.02, -0.3/-0.00 | 70% | killed (binds 41 days) |
| 48 | column regime-break cap | 60.3 / 2.66 / -12.4 | +0.0/+0.00, -0.2/-0.00, -0.1/-0.00 | 98% | killed (fires only on the gated BTC sleeve, 153 OOS days) |
| 49 | >= 3 overlays on -> x0.8 | 54.7 / 2.62 / -12.2 | -7.9/-0.01, -3.1/-0.06, -4.3/-0.04 | 78% | killed |
| 49 | same, bull call not counted | 57.4 / 2.64 / -12.2 | -4.2/-0.01, -1.6/-0.03, -2.3/-0.02 | 98% | killed |
| 50 | top-50 dispersion: shares x1.25 / x0.75 | 61.0 / 2.67 / -12.4 | +0.3/-0.01, +1.1/+0.02, +0.5/+0.00 | **116%** | killed (IS Sharpe down, needs margin) |
| 51 | capitulation size by NUPL depth | 58.3 / 2.66 / -12.4 | -2.3/+0.03, -1.7/-0.05, -1.7/-0.01 | 98% | killed (n = 3, fragile) |
| 66 | BTC legs together <= 40% | 59.8 / 2.65 / -12.4 | -1.1/-0.02, +0.0/+0.00, -0.3/-0.01 | 98% | killed (binds on 24 days, all IS) |
| 52 | BTC + CALM <= 40% | 59.6 / 2.67 / -11.6 | -1.9/-0.02, +0.5/+0.06, -0.4/+0.02 | 110% | killed (vs CALM from the stack: worse in all three) |

## Notes per idea

- **41.** The VIX/VIX3M gate is on for 2.6% of days, in 17 episodes. It frees a median 10% of equity on those days. That capital is best left
  in the stack: T-bills and GLD are worse than the stack in IS, OOS and without the top 10 days. The gate itself still fails the
  goal on IS CAGR (-0.7). Its daily gain is concentrated: the diff vs the baseline is -10.6% once its 10 best diff days are removed.
- **42.** The 60-day BTC-QQQ correlation has median 0.39. It is under 0.3 on 32% of days and over 0.6 on 8%. Cutting the BTC legs when
  the correlation is high costs IS CAGR at every band (-0.7 to -4.1) and gains nothing OOS. BTC's high-correlation spells (2022) were
  not its loss spells for these gated legs.
- **43.** The main strategy is never over-committed at main weights, so a priority queue has nothing to rank.
- **44.** Sizing new shares-leg slots at free cash / free slots makes trades 1.35x larger at the median. Peak use is 214% of equity,
  so this needs margin. IS CAGR rises (+5.9) but Sharpe falls in IS (-0.19) and without the top 10 days (-0.11).
- **45 (and 40).** Egg-price CALM is on 16% of days. Funded from the stack it is the best row here: OOS +1.3 / +0.08 and max DD -11.6.
  But IS CAGR is -0.1, and with the BTC legs on, the main strategy uses 110% of equity on some days. Taking CALM from the BTC legs or
  from all overlays (no margin) loses in IS. This is the same idea-40 sleeve, rechecked: still no pass.
- **46/47.** There are no overdraft days, so a cash floor only idles cash: -1.0 to -4.2 CAGR. A 30% stack floor binds on 41 days and
  costs about 0.6 CAGR in both halves.
- **48.** Only the gated BTC sleeve ever falls more than 1.2x its IS max drawdown (-20.9 vs -17.3, OOS). Halving it costs 0.2 OOS CAGR.
- **49.** At least 3 overlays are on on 44% of days, or 21% if the always-on bull call is not counted. Trimming then costs CAGR everywhere.
- **50.** Top-50 point-in-time cross-sectional dispersion (110 names, all with bars). Shares leg x1.25 on 36% of days and x0.75 on 29%.
  Small gains in OOS (+1.1 CAGR) and without the top 10 days (+0.5), but IS Sharpe -0.01, and the x1.25 takes use to 116% (margin).
  Not conclusive, so no gate tried.
- **51.** NUPL at the three capitulation entries was -0.03, -0.04 and -0.09, all shallow, so the rule shrank the two big winners
  (+70% and +67% per $1). n = 3: fragile, and no idea for a better shape.
- **52/66.** The BTC legs together go over 40% of equity on only 24 days, all IS, max 50%. The cap costs 1.1 IS CAGR for no DD change.
  Adding CALM under the same 40% cap is worse than CALM on its own in all three periods.

**Net:** nothing beats the baseline on all three. The VIX/VIX3M gate (41, freed cash to the stack) remains the only rule that raises
Sharpe everywhere, but it still costs 0.7 IS CAGR. CALM from the stack (45) and dispersion sizing (50) each lose only in IS, and both need
margin on some days.
