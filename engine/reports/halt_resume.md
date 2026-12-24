# News-halt reopenings: up moves fade like ordinary gaps, down moves keep falling; put spreads lose ~80% of the debit (2026-12-23)

Scripts `engine/experiments/halt_resume.py` (shares) and `engine/experiments/halt_resume_opt.py` (options). Full output in `halt_resume.txt` and `halt_resume_opt.txt`, option rows in `halt_resume_opt_rows.csv`.

**Data.** The Nasdaq Trader trade-halt RSS archive (`rss.aspx?feed=tradehalts&haltdate=MMDDYYYY`) has one file per weekday, saved in `engine/.cache/halts/` for 2016-01..2026-12 (2,862 files).
The archive goes back further: 2000, 2005 and 2010 dates return halts. 2016 was the chosen start, and Polygon 5m bars return 403 before 2017.
The archive mostly shows each halt's final code. News halts are T1/T2/T3/T12, about 700-1,400 a year. Pauses are LUDP/M (LULD and volatility pauses), 2-13k a year.
Of 9,358 news halts:
- 3,626 halted before 09:35. Those that reopen in the session are tested separately as `news_pre`, with the prior close as the pre-halt price.
- 2,650 resume on a later day.
- 1,933 resume after 15:00.
- 1,133 halt and resume the same session, the `news` group. After the filters (pre-halt price >= $3, Polygon bars present), 251 remain, plus 206 news_pre.
- The OOS sample is small because most 2024+ news halts are in sub-$3 names.

The pause group is a random 4,000 sample, of which 1,150 have bars and a price >= $3. The control is all 672k overnight gaps of the same tickers (split-adjusted).

**Share result.** Continuation from the reopen price, |move| 5-50%, signed (+ = the move continues), median (IS <=2023 | OOS 2024+):

| reopen | to 15:55 | to next close | vs ordinary gap of same size |
|---|---|---|---|
| news up, n 97 | -1.7 \| -4.6, continues 39% \| 31% | -2.1 \| -7.3 | gaps also fade: -3.4 med, continue 27% |
| news down, n 48 (OOS 10) | +2.3 \| +4.9, continues 62% \| 70% | +3.7 \| +3.1 | gaps reverse: -1.6 med, continue 35% |
| news_pre up / down | ~0 / reverses (n 96 / 29) | | like gaps |
| pause up, n 383 | -5 \| -11.7 | -9.1 \| -13.1 | fades harder than gaps |
| pause down, n 293 | +3.7 \| +3.0, continues 57-58% | +4.5 \| +5.6 | continues, gaps reverse |

- Up news reopenings fade, but no more than ordinary gaps of the same size, so there is no news-specific edge.
- Down news reopenings and down LULD pauses keep falling, while ordinary down gaps bounce. This holds in both halves for pauses (n 169 / 124) and on medians and trimmed means, so it is not driven by the top events. For news halts the OOS n is only 10.
- Up pauses fade much harder than gaps (OOS median -11.7%).
- All of this is in mostly small, thin names: borrow and locate after a halt are not modelled.

**Options (run because the fade and continuation medians held in both halves).** These are intraday news events only (145). 87 had quotes (the rest have no listed options or no chain).
Entry 10+ minutes after the resumption trade at the 5m mark: buy the ATM put at the ask, sell the put nearest -10% at the bid, first expiration >= 5 days out. Exit 15:50, selling at the bid and buying back at the ask.
- Up (fade), n 67: median -75% of the debit IS and -104% OOS, 0 winners. Short stock over the same window had a median of +0.8%.
- Down (continue), n 20: median -79%, 0 winners.
- The entry bid-ask on the two legs averages ~16% of spot, against a debit of ~13% of spot. Most of the share move is in the reopen bar, before an order can fill, so the edge left after entry is ~1%.

**Verdict.**
- Refuted for news halts: they show no edge over ordinary gaps on the up side, and OOS n is too small on the down side.
- Put debit spreads are refuted outright: they lose the spread, 0% win rate.
- Lead (not adopted): after a down LULD pause, shares keep falling (median +3%/session, both halves), and after an up pause they fade (-5 to -12%). It can only be traded as a short in stock, so it needs borrow and locate data and intraday fills at the reopen. These are not modelled here.
