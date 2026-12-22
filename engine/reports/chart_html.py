"""Render a chart JSON (title, note, desc? (HTML), stats, dates, equity, names{px, adj?, trades, shade, overlay, panels}) to one self-contained HTML page.
usage: python chart_html.py in.json out.html"""
import os
import json, sys
J = open(sys.argv[1]).read()
_dst = sys.argv[2]
_tmp = str(_dst) + ".tmp"
open(_tmp, "w").write("""<!doctype html><html><head><meta charset="utf-8"><title>chart</title>
<style>body{font:13px system-ui,sans-serif;margin:16px;color:#222}canvas{display:block;width:100%}h3{margin:14px 0 2px}.pt{color:#555;margin:10px 0 0}
.lg span{margin-right:14px;white-space:nowrap}#tip{position:fixed;pointer-events:none;background:#222;color:#fff;padding:6px 8px;border-radius:4px;font-size:12px;display:none;max-width:520px}
table{border-collapse:collapse;margin:8px 0;max-width:100%}td,th{white-space:nowrap;padding:2px 10px;text-align:right;border-bottom:1px solid #ddd}td.w{white-space:normal;text-align:left;min-width:420px;width:100%}
select{font-size:14px}</style></head><body><h2 id="ti"></h2><p id="no"></p><details open id="de" style="max-width:1100px;line-height:1.45"><summary><b>Strategy, in full</b></summary></details><table id="st"></table>
<h3>Equity ($1M start)</h3><canvas id="eq" height="200"></canvas>
<h3><span id="nm"></span> <select id="sel"></select> <span id="ct" style="font-weight:normal;color:#555"></span></h3>
<div class="lg"><span style="color:#1a9850">&#9660; put sold</span><span style="color:#e08214">&#9650; call sold</span><span style="color:#2166ac">&#9679; assigned</span>
<span style="color:#d73027">&#9679; called away / shares sold</span><span style="color:#777">&#10005; closed early</span><span style="color:#b8b8b8">&#9679; expired worthless</span>
<span style="color:#999">dashed: short strike to expiry; blue band: holding shares</span></div>
<canvas id="px" height="380"></canvas><div id="pn"></div>
<h3>Trades</h3><table id="tr"></table><div id="tip"></div>
<script>const J=""" + J + """;
const D=J.dates,N=D.length,ix=Object.fromEntries(D.map((d,i)=>[d,i])),C=['#333','#e08214','#2166ac','#d73027','#7b3294'];
const at=d=>ix[d]??D.findIndex(x=>x>=d);
ti.textContent=J.title;no.textContent=J.note;de.hidden=!J.desc;de.insertAdjacentHTML('beforeend',J.desc||'');document.title=J.title;
const ks=Object.keys(Object.values(J.stats)[0]);
st.innerHTML='<tr><th></th>'+ks.map(k=>'<th>'+k+'</th>').join('')+'</tr>'+Object.entries(J.stats).map(([n,s])=>'<tr><th>'+n+'</th>'+ks.map(k=>'<td>'+(k=='sharpe'?s[k].toFixed(2):(s[k]*100).toFixed(1)+'%')+'</td>').join('')+'</tr>').join('');
function setup(cv){const r=devicePixelRatio||1,w=cv.clientWidth,h=+cv.getAttribute('height');cv.width=w*r;cv.height=h*r;cv.style.height=h+'px';
 const g=cv.getContext('2d');g.setTransform(r,0,0,r,0,0);g.clearRect(0,0,w,h);g.font='11px system-ui';return [g,w,h]}
function plot(cv,series,o={}){const [g,w,h]=setup(cv),L=60,R=10,T=8,B=20,X=i=>L+(w-L-R)*i/(N-1);
 let a=[...Object.values(series).flat(),...(o.lines||[]),...(o.extra||[])].filter(v=>v!=null);let lo=Math.min(...a),hi=Math.max(...a);if(hi==lo)hi=lo+1;
 const Y=v=>T+(h-T-B)*(1-(v-lo)/(hi-lo));
 if(o.shade){g.fillStyle=o.shadeColor||'rgba(220,60,60,.10)';o.shade.forEach((s,i)=>{if(s)g.fillRect(X(i),T,Math.max(1,X(1)-X(0)+.5),h-T-B)})}
 g.strokeStyle='#eee';g.fillStyle='#777';for(let k=0;k<=4;k++){const v=lo+(hi-lo)*k/4;g.beginPath();g.moveTo(L,Y(v));g.lineTo(w-R,Y(v));g.stroke();g.fillText(Math.abs(hi-lo)>1e4?(v/1e6).toFixed(2)+'M':v.toFixed(Math.abs(hi-lo)>20?0:2),2,Y(v)+4)}
 let y0='';D.forEach((d,i)=>{if(d.slice(0,4)!=y0){y0=d.slice(0,4);g.fillText(y0,X(i),h-5);g.strokeStyle='#f2f2f2';g.beginPath();g.moveTo(X(i),T);g.lineTo(X(i),h-B);g.stroke()}});
 (o.lines||[]).forEach(v=>{g.strokeStyle='#999';g.setLineDash([4,4]);g.beginPath();g.moveTo(L,Y(v));g.lineTo(w-R,Y(v));g.stroke();g.setLineDash([])});
 Object.values(series).forEach((s,j)=>{g.strokeStyle=(o.colors||C)[j];g.lineWidth=j?1:1.4;
  if(o.bars){s.forEach((v,i)=>{if(v!=null){g.fillStyle=v<0?'#d73027':'#1a9850';g.fillRect(X(i),Y(Math.max(v,0)),Math.max(1,X(1)-X(0)),Math.abs(Y(v)-Y(0)))}});return}
  g.beginPath();let up=false;s.forEach((v,i)=>{if(v==null){up=false;return}up?g.lineTo(X(i),Y(v)):g.moveTo(X(i),Y(v));up=true});g.stroke()});g.lineWidth=1;
 return {g,X,Y,L,R,w}}
function hover(cv,f){cv.onmousemove=ev=>{const b=cv.getBoundingClientRect(),w=b.width,i=Math.round((ev.clientX-b.left-60)/(w-70)*(N-1));
 if(i<0||i>=N){tip.style.display='none';return}tip.innerHTML=f(i);tip.style.display='block';tip.style.left=Math.min(ev.clientX+14,innerWidth-540)+'px';tip.style.top=(ev.clientY+14)+'px'};cv.onmouseleave=()=>tip.style.display='none'}
const legend=(s,cols)=>Object.keys(s).map((k,j)=>'<span style="color:'+(cols||C)[j]+'">&#9632; '+k+'</span>').join(' ');
const f=v=>v==null?'':typeof v=='number'?v.toLocaleString(undefined,{maximumFractionDigits:2}):v;
const EC=['#2166ac','#999','#d73027'];
plot(eq,J.equity,{colors:EC});eq.insertAdjacentHTML('beforebegin','<div class="lg">'+legend(J.equity,EC)+'</div>');
hover(eq,i=>D[i]+'<br>'+Object.entries(J.equity).map(([k,s])=>k+': '+f(s[i])).join('<br>'));
const names=Object.keys(J.names);sel.innerHTML=names.map(k=>'<option>'+k+' ('+J.names[k].trades.length+')</option>').join('');sel.style.display=names.length>1?'':'none';
function show(k){const n=J.names[k],t=n.trades;nm.textContent=k;ct.textContent=t.length+' events';
 const hold=Array(N).fill(0);let s=null;t.forEach(r=>{if(r[1]=='assigned')s=at(r[0]);if((r[1]=='called away'||r[1]=='sold shares')&&s!=null){for(let i=s;i<=at(r[0]);i++)hold[i]=1;s=null}});if(s!=null)for(let i=s;i<N;i++)hold[i]=1;
 const A=n.adj||Array(N).fill(1),ser=Object.assign({[k]:n.px.map((v,i)=>v/A[i])},n.overlay||{}),p=plot(px,ser,{shade:hold,shadeColor:'rgba(33,102,172,.10)',extra:t.filter(r=>r[2]!=null).map(r=>r[2]/A[at(r[0])])}),g=p.g;
 t.forEach(r=>{const i=at(r[0]);if(i<0)return;const x=p.X(i),a=r[1];
  if(a.startsWith('sold')&&r[2]!=null){const j=r[4]?at(r[4]):N-1;g.strokeStyle=a=='sold P'?'#1a9850':'#e08214';g.setLineDash([3,3]);g.beginPath();g.moveTo(x,p.Y(r[2]/A[i]));g.lineTo(p.X(j<0?N-1:j),p.Y(r[2]/A[i]));g.stroke();g.setLineDash([])}
  const y=p.Y((r[2]??n.px[i])/A[i]),col={'sold P':'#1a9850','sold C':'#e08214',assigned:'#2166ac','called away':'#d73027','sold shares':'#d73027',expired:'#b8b8b8'}[a]||'#777';
  g.fillStyle=g.strokeStyle=col;g.beginPath();
  if(a=='sold P'){g.moveTo(x-5,y-5);g.lineTo(x+5,y-5);g.lineTo(x,y+3);g.fill()}else if(a=='sold C'){g.moveTo(x-5,y+5);g.lineTo(x+5,y+5);g.lineTo(x,y-3);g.fill()}
  else if(a=='rolled'||a.startsWith('exit')){g.moveTo(x-4,y-4);g.lineTo(x+4,y+4);g.moveTo(x+4,y-4);g.lineTo(x-4,y+4);g.stroke()}else{g.arc(x,y,4,0,7);g.fill()}});
 px.insertAdjacentHTML('beforebegin','');document.querySelectorAll('.ol').forEach(e=>e.remove());px.insertAdjacentHTML('beforebegin','<div class="lg ol">'+legend(ser)+'</div>');
 const byDay={};t.forEach(r=>(byDay[r[0]]=byDay[r[0]]||[]).push(r));
 hover(px,i=>'<b>'+D[i]+'</b> close '+f(n.px[i])+Object.entries(n.overlay||{}).map(([q,s])=>' &middot; '+q+' '+f(s[i])).join('')+(byDay[D[i]]||[]).map(r=>'<br><b>'+r[1]+'</b> '+(r[2]!=null?'strike '+f(r[2])+' ':'')+(r[3]!=null?'premium '+r[3].toFixed(2)+' ':'')+'&middot; value after '+f(r[5])+'<br>'+r[6]).join(''));
 pn.innerHTML=n.panels.map((q,j)=>'<p class="pt">'+q.title+' &nbsp; '+legend(q.series)+'</p><canvas id="p'+j+'" height="'+(q.bars?110:130)+'"></canvas>').join('');
 n.panels.forEach((q,j)=>{const cv=document.getElementById('p'+j);plot(cv,q.series,{lines:q.lines,bars:q.bars,shade:n.shade});
  hover(cv,i=>D[i]+'<br>'+Object.entries(q.series).map(([a,s])=>a+': '+f(s[i])).join('<br>'))});
 tr.innerHTML='<tr><th>date</th><th>action</th><th>stock price</th><th>strike</th><th>premium</th><th>expiry</th><th>value after</th><th style="text-align:left">reason</th></tr>'+
  t.map(r=>'<tr><td>'+r[0]+'</td><td>'+r[1]+'</td><td>'+f(n.px[at(r[0])])+'</td><td>'+f(r[2])+'</td><td>'+(r[3]==null?'':r[3].toFixed(2))+'</td><td>'+(r[4]||'')+'</td><td>'+f(r[5])+'</td><td class="w">'+r[6]+'</td></tr>').join('')}
sel.onchange=()=>show(names[sel.selectedIndex]);show(names[0]);onresize=()=>{plot(eq,J.equity,{colors:EC});show(names[sel.selectedIndex])};
</script></body></html>""")
os.replace(_tmp, _dst)
