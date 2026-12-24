# EWZ after large Brazilian central bank FX operations (List 12 #74, 2026-12-24)

Script `engine/experiments/brazil_fx_ops.py`, raw `brazil_fx_ops.txt`. Data: BCB open data `historico-atuacoes-mercado-cambio.csv`
(spot dollar sales, "Venda a Vista", with announcement time), EWZ daily bars.

**Test**: long EWZ from the first US open after the announcement (BCB selling dollars supports the real), open→close and
open→5 sessions. Large = >= $1bn. Control: all days with a same-sign opening gap.

**Result** (137 spot-sale days 2019-08..2026-11, 33 large):
- IS 2019-23 all: open→5d median +1.16, 66% up, but −11.4 without the top 10% (the March 2020 cluster carries it).
- IS large: open→5d sum −65.4.
- OOS 2024+: open→close median −0.40, 22% up: opposite to IS. Open→5d sum +14.8, +1.6 without the top 10%.
- The biggest day (2024-12-19, $8bn) came after −15.5% in the 5 sessions before entry; the move happened before the US open.
- **Verdict: refuted**: no edge beyond the real's own move; IS gain is one crisis cluster. Options not priced.
- Unblock/next: an intraday test against B3 futures (WIN) before the US open would need Brazil futures data we do not have.
