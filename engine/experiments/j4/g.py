from engine.experiments.swing_wheel.swing_cc_fetch import G
print(G.columns.tolist()); print(G.t.value_counts().head(25).to_dict()); print(G.r.describe())
print(G.nsmallest(12,'r')[['t','d_in','d_out','r']])
