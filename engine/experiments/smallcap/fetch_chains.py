import sys
from engine import data
for a in sys.argv[1:]:
    tk, ys = a.split(":")
    for y in map(int, ys.split(",")):
        print(tk, y, len(data.chain_at(tk, y)), flush=True)
