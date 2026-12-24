# ttt_8_registry

Item 8 (searchable research registry) + engineering lines "shared experiment runner" and "track variants per hypothesis,
multiple-testing, untouched period". Minimal: one JSONL file, one record per study run.

  store      engine/registry/studies.jsonl (one JSON object per line; id unique, re-registering replaces)
  register() validate + upsert a record; missing() lists empty required fields (recorded, not refused)
  search()   case-insensitive text search over hypothesis/tags/limitations/verdict + exact field filters
  family()   all variants of one hypothesis; family_bh() = BH q over their p-values (variant count is the family size)
  run()      shared runner: refuses windows that touch the untouched period, calls fn(params) -> dict(metrics, p, verdict),
             stamps commit / data version / timestamps, counts variants, registers, returns the record

Untouched period: every existing study used data through 2026-11-30, so nothing historical is untouched. HOLDOUT_START
= 2026-12-01 is reserved: a run whose end date is on/after it is refused unless holdout=True (meant to be used once per
hypothesis, recorded in the entry).
`python ttt_registry.py` seeds the first ten studies (incl. rejected ones and the put-sale studies) and writes
engine/reports/ttt_8_registry.md (index + missing metadata + a put-sale search).

Store: `engine/registry/studies.jsonl`, 11 records. Pass rule recorded for ttt studies: same sign, |t|>2 in IS 2020-23 and OOS 2024+, BH q<0.10. Untouched period reserved from 2026-12-01 (all history through 2026-11-30 has been used).

| id | hypothesis | verdict | n variants | missing metadata |
|---|---|---|---|---|
| ttt_3_market_similarity | historical market analogs forecast SPY 5/20/60d returns | refuted | 24 | commit |
| ttt_6_counterfactual | flagship result robust to entry delay / extra hold / ETF or SPY substitute | picks beat substitutes; timing not significant | 5 | commit |
| ttt_9_earnings_contagion | semis peers drift after major chipmaker earnings | same-window co-movement only; no drift | 12 | commit |
| ttt_59_corporate_actions | research conclusions invariant to share/price representation | adjusted views agree; raw breaks; $5 filter must use raw | 4 | commit |
| ttt_17_former_leader | former leaders rebound after a drawdown | refuted | None | params, commit, n_variants, limitations |
| ttt_23_staggered_rotation | staggered tranches beat single-anchor rotation | no return gain; removes anchor luck | 6 | commit, metrics |
| ttt_35_earnings_quality | low accruals / earnings quality predicts returns | weak | None | params, commit, n_variants |
| earnputs | sell puts across earnings reports | see report | None | params, data_version, commit, benchmark, metrics, held_out, n_variants |
| wheel_ideas_earnings_exclusion | skip new puts when mega-cap earnings fall inside the option life | see log | None | data_version, commit, held_out, n_variants |
| wheel_iv_z_gate | sell puts only when the 25-delta 30-DTE put IV z-score is high |  | None | data_version, start, end, commit, benchmark, metrics, held_out, n_variants, limitations, verdict, code |
| xs_overnight_jumps | overnight gap / jump filter for put entries |  | None | params, data_version, start, end, commit, benchmark, metrics, held_out, n_variants, limitations, verdict |

## Put-sale search

- `search('put-sale gap')` -> ['xs_overnight_jumps']
- `search('put-sale iv')` -> ['wheel_iv_z_gate']
- `search('put-sale earnings')` -> ['earnputs', 'wheel_ideas_earnings_exclusion']
- `search('put earnings')` -> ['earnputs', 'wheel_ideas_earnings_exclusion']

The put-sale studies are findable, but none records a commit, data version, variant count or held-out result. Those fields are listed as missing in the store and have to be filled in before registration is automated.
