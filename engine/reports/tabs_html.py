"""Pack chart pages into one self-contained tabbed page (each page inlined as an iframe srcdoc).
charts draw at the visible width, so a tab is re-rendered when shown.
usage: python tabs_html.py out.html "label=page.html" ..."""
import os
import html, sys
tabs = [a.split("=", 1) for a in sys.argv[2:]]
_dst = sys.argv[1]
_tmp = str(_dst) + ".tmp"
open(_tmp, "w").write("""<!doctype html><html><head><meta charset="utf-8"><title>QQQ wheel</title>
<style>body{margin:0;font:14px system-ui,sans-serif}nav{padding:8px 16px;border-bottom:1px solid #ccc}button{font-size:14px;padding:6px 14px;margin-right:6px;cursor:pointer}
button.on{background:#222;color:#fff}iframe{border:0;width:100%;height:calc(100vh - 48px)}</style></head><body><nav>"""
    + "".join(f'<button data-i="{i}"{" class=on" if i == 0 else ""}>{html.escape(l)}</button>' for i, (l, _) in enumerate(tabs)) + "</nav>"
    + "".join(f'<iframe id="f{i}"{" hidden" if i else ""} srcdoc="{html.escape(open(f).read(), quote=True)}"></iframe>' for i, (_, f) in enumerate(tabs))
    + """<script>document.querySelectorAll('button').forEach(b=>b.onclick=()=>{document.querySelectorAll('button,iframe').forEach(x=>{x.classList.remove('on');if(x.tagName=='IFRAME')x.hidden=x.id!='f'+b.dataset.i});b.classList.add('on');const f=document.getElementById('f'+b.dataset.i);f.srcdoc=f.srcdoc})</script></body></html>""")
os.replace(_tmp, _dst)
