"""Sanity checks of sec_lib (panel, market cap, TTM revenue)."""
import sys, time; sys.path.insert(0, 'engine/experiments/ideas100b')
import pandas as pd, numpy as np
import sec_lib as L
t0 = time.time()
P = L.panel(); print('panel', time.time() - t0, P.adj.shape)
U = L.univ(P, 1000); print('univ counts', U.sum(1).iloc[[0, 50, 100, 150, -1]].to_dict())
for c in (320193, 1045810, 1318605):
    print(c, (P.mcap[c] / 1e9).iloc[[18, 60, 120, 180, -1]].round(0).to_dict())
rev = L.ttm(['Revenues', 'RevenueFromContractWithCustomerExcludingAssessedTax', 'SalesRevenueNet'], how='max')
print(rev[rev.cik == 320193].tail(6))
S = L.snap(rev, 'val', P.months)
print((S[320193] / 1e9).iloc[-30::6])
print('r1 stats', P.r1.stack().describe())
print('EW univ monthly mean', P.r1.where(U).mean(1).mean())
