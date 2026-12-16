"""Volatility section of wheel_macro_skip only (skip variants not re-run): event-day QQQ moves and live puts over each event."""
s = open('engine/experiments/wheel_macro_skip.py').read()
exec(s.split("row('live wheel")[0] + '# Volatility around' + s.split('# Volatility around')[1])
