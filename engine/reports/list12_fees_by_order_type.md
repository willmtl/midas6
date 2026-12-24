# Statement-level fees by order type (List 12 #3)

Code: `engine/experiments/list12_exec/chain_rules.py`. Data: chain_1550 QQQ 2020-2026.

**Blocked (statement-level part): no broker statements in the repo**, so actual per-order fees (commission, exchange,
ORF, OCC, SEC/TAF on sales, by order type) cannot be read. Unblocks with: an IBKR activity statement (CSV/Flex query)
covering singles, spreads and rolls; then replace the assumed rates below with the realized per-contract fee per order type.

**Partial result** with an assumed $0.65 per contract (the backtest rate) and $1.00 (a stand-in for exchange, ORF and OCC
on top), per package (contracts x legs, opening + closing orders), as a share of the median |net credit or debit| at the
natural and of the mean P&L at mid:

| order type | contract fills | fee at $0.65 | share of median net | share of mean P&L | fee at $1.00 |
|---|---|---|---|---|---|
| wheel put (single) | 1 | $0.65 | 0.4% | 1% | $1.00 |
| put credit spread 0.20/0.10 | 2 | $1.30 | 1.7% | 10% | $2.00 |
| double calendar (open 4, close 2) | 6 | $3.90 | 0.5% | 15% | $6.00 |
| 2/8 put spread | 2 | $1.30 | 0.3% | 37% (mean is small) | $2.00 |
| +roll (buy back + sell new) | 2 per contract | $1.30 | | | $2.00 |

Minimum net credit: no wheel put credit was below $20 per contract, and one (IS) below $30; the live wheel has no
minimum-credit rule and does not need one at QQQ's 0.20 delta.

**Verdict: blocked for statements; partial says fees are immaterial for the wheel put (1% of mean P&L) and matter for
the credit spread (10%) and double calendar (15%), where a $1.00 all-in fee would take 15-23% of the mean.**
