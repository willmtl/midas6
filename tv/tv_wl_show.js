const https=require('https');
const cookie=`sessionid=${process.env.TV_SESSION}; sessionid_sign=${process.env.TV_SIGNATURE||''}`;
const want=(process.argv[2]||'Flagship').toLowerCase();
https.get({host:'www.tradingview.com',path:'/api/v1/symbols_list/all/',headers:{Cookie:cookie,Accept:'application/json','User-Agent':'Mozilla/5.0'}},r=>{let b='';r.on('data',c=>b+=c);r.on('end',()=>{const a=JSON.parse(b);a.filter(x=>x.name.toLowerCase().includes(want)).forEach(x=>console.log(`"${x.name}" created=${(x.created||'').slice(0,16)} modified=${(x.modified||'').slice(0,16)}\n   ${x.symbols.join(', ')}`));});});
