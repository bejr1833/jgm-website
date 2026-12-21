const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1600,height:900},deviceScaleFactor:+process.argv[2]||1});
await p.goto('file://'+__dirname+'/poster.html');await p.evaluate(()=>document.fonts.ready);await p.waitForTimeout(400);
await p.screenshot({path:process.argv[3]||'out.png'});
const m=await p.evaluate(()=>[...document.querySelectorAll('.xmas,.ws,.tel,.info,.brand,.name')].map(e=>{const r=e.getBoundingClientRect();return e.className+' '+[r.left,r.top,r.right,r.bottom].map(Math.round)}));console.log(m.join('\n'));await b.close();})();
