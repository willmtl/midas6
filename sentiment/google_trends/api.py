import http.cookiejar
import json
import urllib.error
import urllib.parse
import urllib.request

TRENDS = "https://trends.google.com/trends/"


def client():
    """Returns get(path, **params) for Google Trends' unofficial JSON API, with the cookie it needs."""
    # shortcut: unofficial endpoints (no API exists); if Google changes them this breaks loudly
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
    opener.addheaders = [("User-Agent", "Mozilla/5.0")]
    try:
        opener.open(TRENDS + "explore?geo=US")
    except urllib.error.HTTPError:
        pass  # answers 429 but still sets the NID cookie, without which every API call is 429

    def get(path, **params):
        with opener.open(TRENDS + "api/" + path + "?" + urllib.parse.urlencode({"hl": "en-US", "tz": 0, **params})) as r:
            body = r.read().decode()
        return json.loads(body[body.index("{"):])  # strips the )]}' guard

    return get


def widgets(get, keyword, time, category=0):
    """The explore page's widgets for a keyword ("" = all searches), US, time like "today 5-y" or "2019-01-07 2019-01-13"."""
    req = {"comparisonItem": [{"keyword": keyword, "geo": "US", "time": time}], "category": category, "property": ""}
    return {w["id"]: w for w in get("explore", req=json.dumps(req))["widgets"]}
