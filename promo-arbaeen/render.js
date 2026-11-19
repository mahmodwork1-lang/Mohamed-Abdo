// تصيير الإطارات بالتوازي إلى مقاطع فيديو: node render.js [workers]
const {chromium}=require('playwright');const path=require('path');const {spawn}=require('child_process');const fs=require('fs');
const FPS=30,DUR=60,TOTAL=FPS*DUR,WORKERS=+(process.argv[2]||4);
fs.mkdirSync('build',{recursive:true});
async function worker(k){
  const a=Math.floor(TOTAL*k/WORKERS),b=Math.floor(TOTAL*(k+1)/WORKERS);
  const ff=spawn('ffmpeg',['-y','-loglevel','error','-f','image2pipe','-framerate',String(FPS),'-c:v','mjpeg','-i','-',
    '-c:v','libx264','-preset','medium','-crf','17','-pix_fmt','yuv420p','-r',String(FPS),`build/seg${k}.mp4`],{stdio:['pipe','inherit','inherit']});
  const br=await chromium.launch();const p=await br.newPage({viewport:{width:1080,height:1920}});
  p.on('pageerror',e=>console.log('ERR',e.message));
  await p.goto('file://'+path.join(__dirname,'anim.html'));await p.evaluate(()=>window.ready);
  for(let f=a;f<b;f++){
    const d=await p.evaluate(t=>{render(t);return document.getElementById('c').toDataURL('image/jpeg',.95)},f/FPS);
    if(!ff.stdin.write(Buffer.from(d.slice(d.indexOf(',')+1),'base64')))await new Promise(r=>ff.stdin.once('drain',r));
    if(k===0&&(f-a)%60===0)console.log(`worker0 ${f-a}/${b-a}`);
  }
  ff.stdin.end();await new Promise(r=>ff.on('close',r));await br.close();
}
(async()=>{await Promise.all([...Array(WORKERS).keys()].map(worker));
  fs.writeFileSync('build/list.txt',[...Array(WORKERS).keys()].map(k=>`file 'seg${k}.mp4'`).join('\n'));console.log('frames done');})();
