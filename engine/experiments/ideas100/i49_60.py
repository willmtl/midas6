"""Ideas 49-54 of the 100-ideas batch (single-name events, long-only), 2026-12-25: EDGAR full-text 8-K events through
list12/company_events.study (entry next open, forward 5/21/63 sessions vs SPY and vs matched-move controls, IS < 2024).
55-60 are blocked or partial: see the report verdict."""
import sys; sys.path.insert(0, 'engine/experiments/ideas100')
from engine.experiments.list12.company_events import filings, minus, study
from engine.experiments.list9.ev import dedupe
EV = [
    ('49 cybersecurity incident 8-K Item 1.05', lambda: dedupe(filings(['"Item 1.05" "cybersecurity incident"', '"Material Cybersecurity Incidents"']), 180)),
    ('50 securities class action disclosed in 8-K', lambda: dedupe(filings(['"putative class action" "securities exchange act"', '"securities class action" "was filed"']), 180)),
    ('51 convertible notes pricing', lambda: dedupe(filings(['"announces pricing of" "convertible senior notes"', '"priced its offering of" "convertible senior notes"',
                                                           '"pricing of its private offering" "convertible"']), 90)),
    ('52 full-year guidance raise', lambda: dedupe(filings(['"raises full year guidance"', '"increases full-year guidance"', '"raising its full-year guidance"']), 60)),
    ('54 director (non-officer) resignation', lambda: dedupe(minus(filings(['"resigned from the Board of Directors"', '"resignation from the Board of Directors"']),
                                                                filings(['"resigned as Chief Executive Officer"', '"resigned as Chief Financial Officer"'])), 180)),
]
out = []
for label, f in [e for e in EV if e[0][:2] in sys.argv[1:]] or EV:
    o, R = study(f(), label); out += o + ['']; print('\n'.join(o), flush=True)
open(f'/tmp/i49_{"_".join(sys.argv[1:])}.md', 'w').write('# Ideas 49-60: single-name events, long-only\n\nVERDICT\n\n```\n' + '\n'.join(out) + '\n```\n')
