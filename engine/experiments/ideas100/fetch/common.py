"""Shared polite HTTP getter for the ideas100 fetchers (<= ~4 req/s per process, backoff on 429/5xx)."""
import json, time, urllib.request, urllib.error

_last = [0.0]


def get(url, min_gap=0.25, tries=8, proxy=None, headers=None):
    h = {"User-Agent": "Mozilla/5.0 (research data fetch)", "Accept": "application/json"}
    h.update(headers or {})
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({"http": proxy, "https": proxy} if proxy else {}))
    for i in range(tries):
        wait = _last[0] + min_gap - time.time()
        if wait > 0:
            time.sleep(wait)
        _last[0] = time.time()
        try:
            with opener.open(urllib.request.Request(url, headers=h), timeout=60) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 504):
                time.sleep(min(60, 2 ** i))
                continue
            body = e.read()[:300]
            raise RuntimeError(f"HTTP {e.code} {url}: {body}")
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            time.sleep(min(60, 2 ** i))
    raise RuntimeError(f"gave up {url}")
