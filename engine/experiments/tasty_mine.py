"""Cut tastylive / Tom Sosnoff transcripts down to passages that state a testable rule or study result.

engine/.cache/tasty/text/*.txt -> engine/.cache/tasty/mined/batch_NNN.txt (~BATCH_WORDS words each),
one block per video: header line, then the merged keyword windows. Feed batches to rule extraction.
"""
import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / '.cache' / 'tasty'
TEXT, OUT = ROOT / 'text', ROOT / 'mined'
HIT = re.compile(
    r'\b(stud(y|ied|ies)|backtest\w*|research|we (looked|tested|ran)|since 20\d\d|win(ning)? rate|'
    r'percent of the time|p ?(and|&) ?l|dte|days to expir\w*|delta|iv ?rank|ivr|implied vol\w*|'
    r'manag\w+|roll\w*|take profits?|50 ?percent|21 days|45 days|strangle|straddle|condor|'
    r'butterfl\w+|lizard|ratio|calendar|diagonal|covered|naked|short (put|call)|mechanic\w*|'
    r'buying power|allocation|occurrences|expected move|standard deviation|beta|correlat\w+|'
    r'vix|earnings|0 ?dte|zero dte|stop ?loss|rule)\b', re.I)
STRONG = re.compile(r'\b(stud(y|ied|ies)|backtest\w*|research|since (19|20)\d\d|win(ning)? rate|percent|\d+%?)\b', re.I)
WIN, CAP, BATCH_WORDS = 45, 600, 60000


def windows(words):
    spans = []
    for i, w in enumerate(words):
        if HIT.match(w) or (i + 1 < len(words) and HIT.match(f'{w} {words[i + 1]}')):
            a, b = max(0, i - WIN), min(len(words), i + WIN)
            if spans and a <= spans[-1][1] and b - spans[-1][0] <= 4 * WIN:
                spans[-1][1] = b
            else:
                spans.append([a, b])
    return spans


def main():
    OUT.mkdir(exist_ok=True)
    for p in OUT.glob('batch_*.txt'):
        p.unlink()
    batch, size, k = [], 0, 0
    for p in sorted(TEXT.glob('*.txt')):
        head, _, body = p.read_text().partition('\n')
        words = body.split()
        # keep the densest windows first so CAP drops the chatter, then restore time order
        score = lambda s: sum(3 * bool(STRONG.match(w)) + bool(HIT.match(w)) for w in words[s[0]:s[1]]) / (s[1] - s[0])
        spans = sorted(windows(words), key=lambda s: -score(s))
        keep, n = [], 0
        for a, b in spans:
            if n >= CAP:
                break
            keep.append((a, b))
            n += b - a
        if not keep:
            continue
        block = head + '\n' + ' … '.join(' '.join(words[a:b]) for a, b in sorted(keep)) + '\n\n'
        batch.append(block)
        size += n
        if size >= BATCH_WORDS:
            _dst = OUT / f'batch_{k:03d}.txt'
            _tmp = _dst.with_name(_dst.name + ".tmp")
            (_tmp).write_text(''.join(batch))
            os.replace(_tmp, _dst)
            batch, size, k = [], 0, k + 1
    if batch:
        _dst = OUT / f'batch_{k:03d}.txt'
        _tmp = _dst.with_name(_dst.name + ".tmp")
        (_tmp).write_text(''.join(batch))
        os.replace(_tmp, _dst)
        k += 1
    print(f'{k} batches')


if __name__ == '__main__':
    main()
