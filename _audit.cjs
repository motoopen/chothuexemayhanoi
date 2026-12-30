const {chromium}=require('playwright-core'),fs=require('fs');
const root='http://127.0.0.1:8383/chothuexemayhanoi/';
async function run() {
 const b=await chromium.launch({executablePath:'/usr/bin/google-chrome',args:['--disable-dev-shm-usage']});
 const files=fs.readdirSync('_site',{recursive:true}).filter(x=>x.endsWith('.html')).sort();
 const urls=[...files];const data={},error=[],ax={},api=[];
 const context=await b.newContext({locale:'vi-VN',reducedMotion:'reduce',serviceWorkers:'block',colorScheme:'light'});
 const log=(f,e)=>error.push([f,String(e).slice(0,180)]);
 const stats=()=>{const $$=s=>Array.from(document.querySelectorAll(s)),q=s=>document.querySelector(s);
 const width=innerWidth; const val=e=>e.tagName+'.'+[...e.classList].join('.')+'#'+e.id;
 const wide=$$('main,main h1,main h2,main p,main article,main section,main form,.blog-shell,footer,.topbar,.rental-guide,.rental-tool').filter(e=>{const r=e.getBoundingClientRect();return r.width>0 && (r.left< -2||r.right>width+2)&&!e.closest('#lb-fleet,.table-wrap,.mapp-table-wrap')}).map(val);
 const clips=$$('main h1,main h2,main p,main a,main button,footer a,form label,form input,textarea,select').filter(e=>e.clientWidth>0&&e.scrollWidth-e.clientWidth>3&&e.getBoundingClientRect().width>0&&!e.closest('table,#lb-fleet')).map(e=>[val(e),e.scrollWidth-e.clientWidth,e.textContent.trim().slice(0,45)]);
 let state=[document.documentElement.scrollWidth-width,wide.slice(0,4),clips.slice(0,5),$$('h1').length,$$('.footer-rental-grid a').length,$$('#lb-chat-action').length,$$('.bottom-appbar a').length,$$('#drawer[inert]').length,$$('img').filter(e=>e.src.startsWith(location.origin)&&e.complete&&!e.naturalWidth).map(e=>e.src)];
 return state;};
 const test=async (id)=>{
 const p=await context.newPage();let f;
 p.setDefaultTimeout(4800);
 await p.route('**/*',route=>route.request().url().startsWith(root)?route.continue():route.abort());
 p.on('pageerror',e=>log(f,e));p.on('response',r=>{if(r.url().startsWith(root)&&r.status()>=400)log(f,r.url())});
 for(;;){
  f=urls.shift();if(!f)break;
  try{
   await p.setViewportSize({width:320,height:780});
   let res=await p.goto(root+f.replace(/index\.html$/,''),{waitUntil:'domcontentloaded',timeout:14000});
   if(!res.ok())log(f,res.status());
   const sample=!f.startsWith('blog/')||f.startsWith('blog/danh-muc/')||f==='blog/index.html'||files.indexOf(f)%45===0;
   await p.evaluate(async()=>{await document.fonts.ready});
   data[f]={};
   for(const w of [320,390,1366]){
    if(w!==320)await p.setViewportSize({width:w,height:850});
    data[f][w]=await p.evaluate(stats);
    if(sample && (w===390||w===1366)){
     await p.addScriptTag({path:require.resolve('axe-core/axe.min.js')});
     const result=await p.evaluate(async dark=>{
       document.body.classList.toggle('dark',dark);
       const violations=(await axe.run({runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21aa']}})).violations;
       return violations.map(v=>[v.id,v.nodes.length,v.nodes.slice(0,3).map(n=>[n.target.join(' '),n.failureSummary?.slice(-220)])])
     },w===1366);
     ax[f+' '+w]=result;
    }
   }
   if(!sample && files.indexOf(f)%70===0)console.log('tested',Object.keys(data).length);
  }catch(e){log(f,e)}
 }
 await p.close();
 };
 await Promise.all([test(0),test(1),test(2),test(3)]);
 fs.writeFileSync('checks/visual.json',JSON.stringify({data,ax,error}));
 console.log('Total',Object.keys(data).length,'errors',error.length,'axe',Object.keys(ax).length);
 if(fs.existsSync('_flows.cjs'))await require('./_flows.cjs')(b,root);
 await b.close();
}
run().catch(e=>{console.error(e);process.exit(1)});