const https=require('https');
const cookie=`sessionid=${process.env.TV_SESSION}; sessionid_sign=${process.env.TV_SIGNATURE||''}`;
https.get({host:'www.tradingview.com',path:'/api/v1/symbols_list/all/',headers:{Cookie:cookie,Accept:'application/json','User-Agent':'Mozilla/5.0'}},r=>{let b='';r.on('data',c=>b+=c);r.on('end',()=>{try{const a=JSON.parse(b);console.log('N lists:',a.length);a.forEach(x=>console.log(` id=${x.id}  "${x.name}"  (${x.symbols.filter(s=>!s.startsWith('###')).length} syms)`));}catch(e){console.log('parse err',b.slice(0,200));}});});
