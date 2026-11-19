// معاينة لقطات ثابتة: node stills.js 2 5 10 ...
const {chromium}=require('playwright');const path=require('path');
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1080,height:1920}});
p.on('console',m=>console.log('PAGE',m.text()));p.on('pageerror',e=>console.log('ERR',e.message));
await p.goto('file://'+path.join(__dirname,'anim.html'));await p.evaluate(()=>window.ready);
const out=process.env.OUT||'.';
for(const t of process.argv.slice(2)){const d=await p.evaluate(t=>{render(+t);return document.getElementById('c').toDataURL('image/jpeg',.85)},t);
require('fs').writeFileSync(path.join(out,`still_${t}.jpg`),Buffer.from(d.split(',')[1],'base64'));}
await b.close();})();
