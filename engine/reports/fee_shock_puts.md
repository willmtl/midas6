# Long puts after the fee shock: refuted (2026-12-25)

Script `engine/experiments/fee_shock_puts.py` (ThetaData 15:50 chains, 30-60 DTE, 0.30 / 0.50 delta, buy ask, sell bid 20 sessions later); outputs `fee_shock_puts.txt`, rows csv.
- 777 of 2864 events had quotes; median IV 86%; 0.30-delta spread 44% of mid.
- Fee >= 100%: 0.30-delta median -80%. Fee >= 200%: 0.50-delta -44.9% (mid-to-mid -11.1%; OOS mid +10.6, n 23). Reg SHO + fee >= 200%: n 13, too small.
- The put already prices the fall; spreads eat the rest.
