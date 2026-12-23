"""Turn downloaded tastylive / Tom Sosnoff captions (json3 or vtt) into plain text.

engine/.cache/tasty/subs/<id>.<lang>.<ext> -> engine/.cache/tasty/text/<id>.txt
Header line: id, channel, minutes, title (from all.tsv).
"""
import os
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / '.cache' / 'tasty'
SUBS, TEXT = ROOT / 'subs', ROOT / 'text'
LANG_PREF = ['en', 'en-US', 'en-orig']


def json3_text(p):
    segs = [s.get('utf8', '') for e in json.loads(p.read_text()).get('events', []) for s in e.get('segs') or []]
    return ''.join(segs)


def vtt_text(p):
    out, last = [], None
    for line in p.read_text(errors='ignore').splitlines():
        if '-->' in line or not line.strip() or line.startswith(('WEBVTT', 'Kind:', 'Language:')):
            continue
        line = re.sub(r'<[^>]+>', '', line).strip()
        if line != last:  # auto captions repeat each line twice
            out.append(line)
        last = line
    return ' '.join(out)


def main():
    TEXT.mkdir(exist_ok=True)
    meta = {}
    for row in (ROOT / 'all.tsv').read_text().splitlines():
        f = row.split('\t')
        meta[f[0]] = f[1:]
    for line in (ROOT / 'outside.txt').read_text().splitlines():
        f = line.split('|')
        meta.setdefault(f[3], [f[0], f[2], '|'.join(f[4:])])
    files = {}
    for p in SUBS.iterdir():
        vid, lang, ext = p.name.rsplit('.', 2)
        if ext not in ('json3', 'vtt'):  # skip .part files still downloading
            continue
        files.setdefault(vid, {})[lang] = p
    n = 0
    for vid, langs in files.items():
        out = TEXT / f'{vid}.txt'
        if out.exists():
            continue
        p = next((langs[l] for l in LANG_PREF if l in langs), None)
        if p is None:
            continue
        txt = json3_text(p) if p.suffix == '.json3' else vtt_text(p)
        txt = re.sub(r'\s+', ' ', txt).strip()
        ch, dur, title = (meta.get(vid) or ['?', '0', '?'])[:3]
        mins = round(float(dur or 0) / 60) if dur not in ('NA', '') else 0
        _tmp = out.with_name(out.name + ".tmp")
        _tmp.write_text(f'{vid} | {ch} | {mins} min | {title}\n{txt}\n')
        os.replace(_tmp, out)
        n += 1
    print(f'{n} new, {len(list(TEXT.iterdir()))} total')


if __name__ == '__main__':
    main()
