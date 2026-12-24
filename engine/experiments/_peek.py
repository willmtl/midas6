import importlib
for m in ('scipy','sklearn','statsmodels','arch','hmmlearn','lightgbm','xgboost'):
    try: importlib.import_module(m); print(m,'ok')
    except Exception as e: print(m,'NO')
from engine import data
b=data.bars('QQQ','2019-01-01'); print(b.columns.tolist(), b.index[-1], b.tail(2))
