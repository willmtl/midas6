"""Records all feeds to data/YYYY-MM-DD.jsonl.gz, one JSON line [t_ms, src, payload] per event.

    python3 record.py [--assets btc,eth] [--durs 5m,15m] [--out data]
"""
import argparse
import asyncio
import gzip
import json
import os
import time

import feeds


async def main(a):
    os.makedirs(a.out, exist_ok=True)
    q, stop = asyncio.Queue(), asyncio.Event()
    feeds.start(q, stop, a.assets.split(","), a.durs.split(","))
    day, f, n, last = None, None, 0, time.time()
    while True:
        t, src, p = await q.get()
        d = time.strftime("%Y-%m-%d", time.gmtime(t / 1000))
        if d != day:
            if f:
                f.close()
            day, f = d, gzip.open(os.path.join(a.out, d + ".jsonl.gz"), "at")
        f.write(json.dumps([t, src, p], separators=(",", ":")) + "\n")
        n += 1
        if time.time() - last > 60:
            f.flush()  # a crash loses at most a minute
            print(time.strftime("%H:%M:%S"), n, "events", flush=True)
            last = time.time()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--assets", default=",".join(feeds.ASSETS))
    ap.add_argument("--durs", default=",".join(feeds.DURS))
    ap.add_argument("--out", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "data"))
    asyncio.run(main(ap.parse_args()))
