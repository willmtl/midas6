exec(open('test_d.py').read().split("A = ADOPT.astype(float)")[0])
A = ADOPT.astype(float)
print(' ' * 57 + '2014-19 2020-23 2024+        CAGR by period')
print(line('ADOPTED', A))
for th in (1.1, 1.2, 1.3, 1.5):
    for k in (1.5, 2):
        print(line(f'x{k} when price < {th}x 155d avg', A * np.where(P < th * sth_px, k, 1)))
for n in (100, 200, 365):
    print(line(f'x1.5 when price < 1.2x {n}d avg', A * np.where(P < 1.2 * P.rolling(n).mean(), 1.5, 1)))
for lo in (.3, .4, .5):
    print(line(f'x1.5 while NUPL < {lo}', A * np.where(NUPL < lo, 1.5, 1)))
pd.DataFrame({'a': A, 'near': A * np.where(P < 1.2 * sth_px, 1.5, 1), 'early': A * np.where(NUPL < .4, 1.5, 1), 'btc_ret': r}).to_parquet('size_legs.parquet')
