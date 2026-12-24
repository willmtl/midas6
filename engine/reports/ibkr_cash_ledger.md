# IBKR cash ledger for stack collateral (List 10 #2)

Script: `engine/experiments/ibkr_cash_ledger.py`; output `ibkr_cash_ledger.txt`. Prior estimate: RESEARCH_LOG ~line 2032 (+0.21pt/yr from SGOV).

## Setup
- Daily 2020-03..2026 stack equity ($208,627 -> $2,761,105, from `ttt_stack_legs.parquet`). Cash = equity x (1 - need) on share-held days, else equity.
- IBKR Pro USD: credit = fed funds (DFF) - 0.5% above the first $10k, /360; debit = BM + 1.5% (<$100k) / +1.0%.
- SGOV = DTB3 - 0.09% (/365), 1bp per trade with a $1 minimum. T+1: the shortfall before a sale settles is charged at the debit rate.
- Shortcut: put-spread and calendar debits are left in cash; this applies equally to every policy.

## Result
- Shares are held on 48% of days. Cash is negative on 35% of days. Average positive cash is 51% of equity.
- Cash at IBKR earns $13,171/yr (1.14% of equity).
- Extra income vs leaving cash at IBKR:

| Policy | Extra $/yr full (% of equity) | IS | OOS | Sales / buys / short days / cost |
|---|---|---|---|---|
| SGOV, band 2% | +$818 (0.06%) | +$910 (0.12%) | +$700 (-0.02%) | 169 / 61 / 169 / $3,048 |
| SGOV, band 5% | +$800 | +$888 | +$687 | 115 sales |
| reserve 5% + SGOV | +$748 | | | |
| reserve 10% + SGOV | +$713 | | | 16 sales |
| reserve 20% + SGOV | +$633 | +$700 | +$546 | 16 / 25 / 16 / $2,252 |

- IBKR credit minus SGOV yield, in pp: 2020 -0.01, 2021 0, 2022 -0.64, 2023 -0.45, 2024 -0.23, 2025 -0.26, 2026 -0.48.
- Lost option entries: none, because the account is margin (puts are margined and SGOV is marginable).

## Verdict
SGOV adds only about $600-900/yr, roughly 0.05% of equity, against the earlier +0.21pt estimate. Two reasons: the cash is spent on assigned shares, or is negative, much of the time. A 10-20% cash reserve cuts forced sales from 115-169 down to 16 and costs only about $100-200/yr.

Marginal gain. If used, choose "reserve 10% + SGOV, band 5%". It is not worth the operational work unless it is automated.
