"""Live dip-buy sleeve on the wheel's idle cash: each Mag 7 name gets 1/7 of the idle cash; buy it the session after it
closes >= 30% below its all-time high (adj closes since 2019), sell the session after it closes within 1% of it.
Usage: python engine/reports/sleeve_signal.py [capital] [put strike]  (idle cash = capital - contracts * strike * 100)."""
import sys
from engine import data
M7, X, BACK = ('AAPL', 'MSFT', 'GOOGL', 'AMZN', 'META', 'NVDA', 'TSLA'), 30, 1
cap = float(sys.argv[1]) if len(sys.argv) > 1 else 300000
k = float(sys.argv[2]) if len(sys.argv) > 2 else round(data.bars('QQQ').close.iloc[-1] * 0.965)
idle = cap - int(cap // (k * 100)) * k * 100; slot = idle / 7
print(f'capital {cap:,.0f}: {int(cap // (k * 100))} QQQ puts at {k:g}, idle cash {idle:,.0f}, {slot:,.0f} per name')
for tk in M7:
    b = data.bars(tk); a, S = b.adj_close, b.close; off = (1 - a / a.cummax()) * 100; inn = False
    for d in off.index: inn = (off[d] >= X) if not inn else off[d] > BACK   # state after each close = position held next session
    d = off.index[-1]
    print(f'{tk:5} {d.date()} close {S[d]:8.2f} off ATH {off[d]:5.1f}%  ->', f'HOLD / BUY {int(slot // S[d])} sh (sell when within {BACK}% of ATH, ~{S[d] / (1 - off[d] / 100) * (1 - BACK / 100):.2f})' if inn else f'no position (buy under ~{S[d] / (1 - off[d] / 100) * (1 - X / 100):.2f})')
