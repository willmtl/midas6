"""Noise-area intraday momentum (noise_band.py, same rules and 1 bp a side, plus 3 bp) on small-cap ETFs: XBI (biotech, equal
weight, mostly small/mid) and IWC (micro caps), 1m RTH bars 2020-2026, 2026-12-24. IWM already failed (Sh -1.23, noise_band.md).
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/noise_band_small.py"""
src = open('/app/engine/experiments/noise_band.py').read().replace("('SPY', 'QQQ', 'IWM') if __name__ == '__main__' else ()", "('XBI', 'IWC')")
exec(src[:src.index("if __name__ == '__main__':\n    open(")])
for tk in ('XBI', 'IWC'):
    D = daily(tk, cost=3e-4)
    D.index = pd.to_datetime(D.index)
    out.append(f"{tk} 3 bp a side: 1x {st(D.r)} | IS {st(D.r[:'2023'])} | OOS {st(D.r['2024':])}")
print('\n'.join(out))
