# List 12 #74: unusually large Brazilian central bank FX operations -> EWZ, beyond what the real and Brazil already did
# before the US session. Operations: BCB open data "Histórico de Atuações no Mercado de Câmbio" (every auction with its
# announcement time and accepted USD volume). Big operation = spot dollar sales ('Venda a Vista') on a day, split by the
# day's total accepted volume (>= $1bn = large). Entry: the US open on the auction day if the result's announcement time
# is <= 10:30 BRT (before the 09:30 ET open in either DST regime), else the next US open. The pre-US moves of the real and
# of Brazilian futures are in EWZ's open gap, so open -> close / open -> 5 sessions is the move "left" for a US trader.
# Control: all other sessions with an EWZ open gap of the same sign and size bucket. Prints only.
import io, numpy as np, pandas as pd
import engine.data as data

raw = pd.read_csv(io.BytesIO(data._get('https://www.bcb.gov.br/conteudo/dadosabertos/BCBDepin/historico-atuacoes-mercado-cambio.csv')),
                  encoding='utf-8-sig', decimal=',', thousands='.')
raw.columns = ['com', 'com_t', 'cmd', 'cmd_t', 'ann_t', 'proc', 'date', 'instr', 'mod', 'tipo', 'liq', 'venc', 'offered', 'accepted', 'cut']
sp = raw[(raw.instr == 'Venda a Vista') & (raw.date >= '2019-01-01')].copy()
sp['date'] = pd.to_datetime(sp.date).dt.normalize()
sp['ann'] = pd.to_datetime(sp.ann_t, errors='coerce')
day = sp.groupby('date').agg(usd=('accepted', 'sum'), last_ann=('ann', 'max'))
b = data.bars('EWZ', start='2018-06-01'); b.index = pd.to_datetime(b.index).tz_localize(None).normalize()
o, c = b.open, b.close
idx = c.index
R = pd.DataFrame({'gap': (o / c.shift(1) - 1) * 100, 'oc': (c / o - 1) * 100,
                  'o5': (c.shift(-4) / o - 1) * 100, 'pre': (c.shift(1) / c.shift(6) - 1) * 100}).dropna()
rows = []
for d, r in day.iterrows():
    i = idx.searchsorted(d)
    if i >= len(idx): continue
    late = pd.notna(r.last_ann) and (r.last_ann.hour, r.last_ann.minute) > (10, 30)
    e = idx[i + 1] if (late or idx[i] != d) and i + 1 < len(idx) else idx[i]
    rows.append({'entry': e, 'usd_bn': r.usd / 1e9})
E = pd.DataFrame(rows).groupby('entry').usd_bn.sum().to_frame().join(R, how='inner')
E['per'] = np.where(E.index < '2024', 'IS 2019-23', 'OOS 2024+')
R['per'] = np.where(R.index < '2024', 'IS 2019-23', 'OOS 2024+')
ctl = R[~R.index.isin(E.index)]
out = [f'spot-sale days matched to an EWZ entry: {len(E)} ({E.index.min():%Y-%m}..{E.index.max():%Y-%m}); large (>= $1bn) {sum(E.usd_bn >= 1)}; '
       'EWZ % (long; BCB selling dollars = supporting the real)']
for per in ('IS 2019-23', 'OOS 2024+'):
    for lab, g in (('all spot sales', E[E.per == per]), ('large >= $1bn', E[(E.per == per) & (E.usd_bn >= 1)])):
        if not len(g): continue
        cg = ctl[(ctl.per == per) & (np.sign(ctl.gap) == np.sign(g.gap.median()))]
        out.append(f'{per:10s} {lab:15s} n {len(g):3d} gap median {g.gap.median():+.2f} pre-5d {g.pre.median():+.2f} | open->close median {g.oc.median():+.2f} up {(g.oc > 0).mean():.0%} '
                   f'| open->5d median {g.o5.median():+.2f} up {(g.o5 > 0).mean():.0%} sum {g.o5.sum():+.1f} ex-top10% {g.o5.sort_values().iloc[:-max(1, len(g) // 10)].sum():+.1f} '
                   f'| control same-sign gap: oc {cg.oc.median():+.2f} o5 {cg.o5.median():+.2f} up {(cg.o5 > 0).mean():.0%}')
out.append('\nlargest 8 days:\n' + E.sort_values('usd_bn').tail(8).round(2).to_string())
print('\n'.join(out))
