"""RSI(2) dip-buy (long_only_streams2.mr) on a wider universe: the live 15 ETFs, + 15 country ETFs, + 15 industry ETFs.
1/15 of capital per name (slot), scaled down when more than 15 fire at once. Stream excess over bills; stack + 1x."""
s = open('engine/experiments/swing_wheel/no_short_combo.py').read(); exec(s[:s.index('m = mr(BRD, R)[0]')])
CTY = ['EWJ', 'EWG', 'EWU', 'EWC', 'EWA', 'EWZ', 'FXI', 'EWT', 'EWY', 'EWW', 'INDA', 'EWL', 'EWQ', 'EWS', 'EWH']
IND = ['SMH', 'XBI', 'KRE', 'XHB', 'ITB', 'XRT', 'IBB', 'XOP', 'GDX', 'XME', 'KBE', 'IYR', 'XLRE', 'XLC', 'IGV']
RW = pd.DataFrame({t: tr(t) for t in BRD + CTY + IND})['2019-01-01':]; RW = RW[~RW.index.duplicated()]
r = E.pct_change().dropna(); f = rf.reindex(r.index).fillna(0)
sh = lambda x: x.mean() / x.std() * 252 ** .5
row = lambda x: f"all {sh(x):5.2f} IS {sh(x[:'2023']):5.2f} OOS {sh(x['2024':]):5.2f}"
for name, A in (('15 live', BRD), ('15 + countries', BRD + CTY), ('15 + industries', BRD + IND), ('all 45', BRD + CTY + IND)):
    A = [a for a in A if RW[a].notna().sum() > 300]
    m = mr(A, RW, 1 / 15)[0].reindex(r.index).fillna(0); e = m - f
    print(f"{name} ({len(A)}): stream ex {row(e)} | corr {m.corr(r):.2f} | stack + 1x ex {row(r + m - f)} | stack + 0.5x ex {row(r + .5 * m - f)}")
print("stack ex", row(r - f))
