// node render.cjs tl.json сцены.js ширина начало конец [кадры] -> поток JPEG в stdout
const fs=require('fs'),path=require('path');const pw=()=>{try{return require('playwright')}catch{return require('/opt/node22/lib/node_modules/playwright')}};
const[,,tl,sc,W,a,b,ls]=process.argv;process.stdout.on('error',()=>process.exit(1));
(async()=>{const br=await pw().chromium.launch({args:['--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']}),p=await br.newPage();p.setDefaultTimeout(0);let bad=0;p.on('pageerror',e=>{bad=1;console.error('PAGE',e.message)});
 p.on('console',m=>{if(m.type()==='error')console.error(m.text())});await p.setContent('<canvas id=v></canvas>');await p.addScriptTag({content:fs.readFileSync(path.join(__dirname,'kit.js'),'utf8')});const src=fs.readFileSync(sc,'utf8');if(src.startsWith('// blocks'))await p.addScriptTag({content:fs.readFileSync(path.join(__dirname,'blocks.bundle.js'),'utf8')});await p.addScriptTag({content:src});if(bad)process.exit(1);
 await p.evaluate(([w,t])=>{v.width=w;v.height=w*16/9;window.TL=t;return document.fonts.ready},[+W,JSON.parse(fs.readFileSync(tl))]);
 const F=ls?ls.split(',').map(Number):Array.from({length:b-a},(_,i)=>+a+i);
 for(let i=0;i<F.length;i+=6){const r=await p.evaluate(async l=>{const o=[];for(const f of l){draw(v,TL,f);o.push(v.toDataURL('image/jpeg',.96).slice(23))}return o},F.slice(i,i+6));for(const x of r)if(!process.stdout.write(Buffer.from(x,'base64')))await new Promise(k=>process.stdout.once('drain',k))}
 await br.close()})().catch(e=>{console.error(e);process.exit(1)});
