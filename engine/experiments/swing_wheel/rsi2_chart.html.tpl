<!doctype html>
<html><head><meta charset="utf-8"><title>RSI(2) dip-buy, 15 ETFs</title>
<style>
body{font:13px system-ui,sans-serif;margin:16px;background:#fff;color:#222}
h1{font-size:18px;margin:0 0 4px} h2{font-size:14px;margin:18px 0 4px} p{margin:2px 0;color:#555}
canvas{display:block;border:1px solid #ddd} #tip{position:fixed;pointer-events:none;background:#222;color:#fff;padding:4px 6px;border-radius:3px;font-size:12px;display:none}
table{border-collapse:collapse;font-size:12px} td,th{border:1px solid #ddd;padding:2px 6px;text-align:right} th{background:#f4f4f4}
</style></head><body>
<h1>RSI(2) dip-buy on 15 index / sector ETFs</h1>
<p>Rule: buy at the close when RSI(2) &lt; 10 and price &gt; SMA200; sell at the close when price &gt; SMA5. 1/15 of capital per ETF.</p>
<p id="sum"></p>
<h2>Positions held (one row per ETF; green = in a trade)</h2><canvas id="held"></canvas>
<h2>ETFs held at the same time</h2><canvas id="cnt"></canvas>
<h2>Equity (growth of 1): strategy vs SPY buy-and-hold</h2><canvas id="eq"></canvas>
<h2>Trades per ETF per year</h2><div id="tbl"></div>
<div id="tip"></div>
<script>
const D=__DATA__, N=D.dates.length, L=60, W=Math.max(900,innerWidth-60);
const tip=document.getElementById('tip');
function cv(id,h){const c=document.getElementById(id);c.width=W;c.height=h;return c.getContext('2d')}
const x=i=>L+(W-L-10)*i/(N-1), xi=px=>Math.max(0,Math.min(N-1,Math.round((px-L)*(N-1)/(W-L-10))));
function years(g,h){g.fillStyle='#888';g.strokeStyle='#eee';let y0='';D.dates.forEach((d,i)=>{if(d.slice(0,4)!=y0){y0=d.slice(0,4);g.beginPath();g.moveTo(x(i),0);g.lineTo(x(i),h-14);g.stroke();g.fillText(y0,x(i)+2,h-3)}})}
function hover(id,f){const c=document.getElementById(id);c.onmousemove=e=>{const r=c.getBoundingClientRect(),t=f(xi(e.clientX-r.left),e.clientY-r.top);if(!t){tip.style.display='none';return}tip.innerHTML=t;tip.style.display='block';tip.style.left=e.clientX+12+'px';tip.style.top=e.clientY+12+'px'};c.onmouseleave=()=>tip.style.display='none'}
// held strip
const RH=16,gh=cv('held',D.tk.length*RH+16);years(gh,D.tk.length*RH+16);
D.tk.forEach((t,k)=>{gh.fillStyle='#222';gh.fillText(t,4,k*RH+12);gh.fillStyle='#2a9d4b';const h=D.held[t];for(let i=0;i<N;i++)if(h[i])gh.fillRect(x(i),k*RH+2,Math.max(1,x(1)-x(0)+.5),RH-4)});
hover('held',(i,y)=>{const k=Math.floor(y/RH);if(k<0||k>=D.tk.length)return;const t=D.tk[k],d=D.dates[i];const tr=D.trades.find(o=>o.t==t&&o.s<=d&&d<=o.e);return `<b>${t}</b> ${d}`+(tr?`<br>trade ${tr.s} → ${tr.e}, ${tr.d} days, ${tr.r>=0?'+':''}${tr.r}%`:'<br>not held')});
// count
const CH=140,gc=cv('cnt',CH),mx=Math.max(...D.n);years(gc,CH);gc.fillStyle='#3b6fb6';
D.n.forEach((v,i)=>{const hh=(CH-20)*v/mx;gc.fillRect(x(i),CH-16-hh,Math.max(1,x(1)-x(0)+.5),hh)});gc.fillStyle='#222';gc.fillText(mx+' max',4,12);
hover('cnt',i=>`${D.dates[i]}: ${D.n[i]} of 15 held (${(D.n[i]/15*100).toFixed(0)}% invested)`);
// equity
const EH=260,ge=cv('eq',EH);years(ge,EH);const lo=Math.min(...D.eq,...D.spy),hi=Math.max(...D.eq,...D.spy),yy=v=>EH-18-(EH-30)*(Math.log(v)-Math.log(lo))/(Math.log(hi)-Math.log(lo));
[[D.spy,'#aaa','SPY'],[D.eq,'#2a9d4b','RSI(2) 15 ETFs']].forEach(([s,c,n],k)=>{ge.strokeStyle=c;ge.lineWidth=1.5;ge.beginPath();s.forEach((v,i)=>i?ge.lineTo(x(i),yy(v)):ge.moveTo(x(i),yy(v)));ge.stroke();ge.fillStyle=c;ge.fillText(n,L+10,14+k*14)});
hover('eq',i=>`${D.dates[i]}<br>strategy ${D.eq[i].toFixed(3)}<br>SPY ${D.spy[i].toFixed(3)}`);
// summary + table
const T=D.trades,yrs=[...new Set(T.map(o=>o.s.slice(0,4)))].sort(),med=a=>{a=[...a].sort((p,q)=>p-q);return a.length?a[a.length>>1]:0};
const inv=D.n.reduce((a,b)=>a+b,0)/N/15*100,days=D.n.filter(v=>v>0).length/N*100;
document.getElementById('sum').innerHTML=`<b>${T.length}</b> trades, ${(T.length/(N/252)).toFixed(0)} per year; median hold ${med(T.map(o=>o.d))} days; win rate ${(T.filter(o=>o.r>0).length/T.length*100).toFixed(0)}%; median trade ${med(T.map(o=>o.r)).toFixed(2)}%; at least one ETF held ${days.toFixed(0)}% of days; average invested ${inv.toFixed(0)}%.`;
let h='<table><tr><th>ETF</th>'+yrs.map(y=>`<th>${y}</th>`).join('')+'<th>total</th><th>win %</th><th>median %</th><th>worst %</th></tr>';
D.tk.forEach(t=>{const a=T.filter(o=>o.t==t);h+=`<tr><th>${t}</th>`+yrs.map(y=>`<td>${a.filter(o=>o.s.startsWith(y)).length}</td>`).join('')+`<td>${a.length}</td><td>${a.length?(a.filter(o=>o.r>0).length/a.length*100).toFixed(0):'-'}</td><td>${med(a.map(o=>o.r)).toFixed(2)}</td><td>${a.length?Math.min(...a.map(o=>o.r)).toFixed(2):'-'}</td></tr>`});
document.getElementById('tbl').innerHTML=h+'</table>';
</script></body></html>
