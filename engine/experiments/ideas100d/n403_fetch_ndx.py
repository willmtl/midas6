"""Fetch Wikipedia 'Historical components of the Nasdaq-100' wikitext (idea 403), single request."""
import urllib.request, pathlib, time
u = 'https://en.wikipedia.org/w/index.php?title=Historical_components_of_the_Nasdaq-100&action=raw'
r = urllib.request.Request(u, headers={'User-Agent': 'rotation research william2@webisoft.com'})
t = urllib.request.urlopen(r, timeout=60).read().decode('utf-8')
d = pathlib.Path('engine/.cache/ndx_hist'); d.mkdir(parents=True, exist_ok=True)
p = d / f'historical_components_wikitext_{time.strftime("%Y%m%d")}.txt'; p.write_text(t)
print(p, len(t))
