"""Drop-in for thetadata.ThetaClient that goes through the shared Theta Terminal (THETA_REST_URL, compose service thetaterminal).
The key allows one Terminal session, and any ThetaClient login kicks it (HTTP 478), so every job uses this instead: one session, 8 requests at once.
c.option_history_greeks_eod(symbol=..., start_date=date, ...) -> GET {THETA_REST_URL}/option/history/greeks/eod?...&format=csv; returns a polars
DataFrame like ThetaClient's default, so .to_pandas() keeps working. Errors carry the gRPC words callers already test for (NOT_FOUND, UNAUTHENTICATED, ...)."""
import datetime as dt, io, os, re, urllib.error, urllib.parse, urllib.request

import polars as pl

URL = os.environ.get("THETA_REST_URL", "http://thetaterminal:8080/v3")
CODES = {472: "NOT_FOUND No data found", 429: "RESOURCE_EXHAUSTED", 474: "RESOURCE_EXHAUSTED", 478: "UNAUTHENTICATED", 400: "INVALID_ARGUMENT", 403: "PERMISSION_DENIED"}


def path(name):
    m = re.fullmatch(r"(option|stock|index|interest_rate)_(history|list|snapshot|at_time)_(.+)", name)
    if not m:
        raise AttributeError(f"theta_rest: no REST path for {name}")
    rest = re.sub(r"^greeks_", "greeks/", m[3])
    return f"/{m[1]}/{m[2]}/{rest}"


def arg(v):
    if isinstance(v, (dt.date, dt.datetime)):
        return v.strftime("%Y%m%d")
    return str(v).lower() if isinstance(v, bool) else str(v)


class ThetaClient:
    def __init__(self, *a, **k):  # credentials live in the Terminal
        pass

    def __getattr__(self, name):
        p = path(name)

        def call(**kw):
            q = urllib.parse.urlencode({k: arg(v) for k, v in kw.items() if v is not None} | {"format": "csv"}, safe="*")
            try:
                body = urllib.request.urlopen(f"{URL}{p}?{q}", timeout=300).read()
            except urllib.error.HTTPError as x:
                raise RuntimeError(f"{CODES.get(x.code, x.code)}: {x.read()[:200]!r}") from None
            return pl.read_csv(io.BytesIO(body), try_parse_dates=True, infer_schema_length=None)
        return call


if os.environ.get("THETA_DIRECT"):  # shortcut: direct login while the Terminal is kicked (HTTP 478); drop once the Terminal holds its session
    from thetadata import ThetaClient  # noqa: F811
