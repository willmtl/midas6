exec(open('engine/experiments/ideas100c/bh.py').read())
print(B.columns.tolist()); print(B.describe().T.to_string())
print(O0.columns.tolist(), A0.columns.tolist())
print(dict(zip(O0.columns, w0.round(3))))
for c in ['pos btc sleeve','pos btc sleeve gated','pos btc capitulation']:
    print(c, B[c].value_counts().head(6).to_dict())
import glob; print(glob.glob('engine/.cache/onchain_btc/*')); print(glob.glob('engine/.cache/*usdt*')+glob.glob('engine/.cache/*/*usdt*'))
print(pd.read_parquet('engine/.cache/btc_legs.parquet').columns.tolist())
print(ix[0], ix[-1], len(ix))
