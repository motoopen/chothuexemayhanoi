const fs=require('fs');
module.exports=async(b,root)=>{
 const ctx=await b.newContext({viewport:{width:390,height:844},serviceWorkers:'block',reducedMotion:'reduce',locale:'vi-VN'});
 const p=await ctx.newPage(),R={};p.setDefaultTimeout(2800);
 const f='blog/kiem-tra-noi-dat-xe-may-online/';
 const go=async file=>{await p.goto(root+file,{waitUntil:'domcontentloaded'});await p.evaluate(()=>document.fonts.ready)};
 const check=async(k,fn)=>{try{R[k]=await fn()}catch(e){R[k]=e.message.slice(0,130)}};
 await p.addInitScript(()=>{Object.defineProperty(navigator,'clipboard',{configurable:true,value:{writeText:async s=>window.copied=s}})});
 await p.route('**/*',route=>route.request().url().startsWith(root)?route.continue():route.abort());
 const snap=async name=>p.screenshot({path:'checks/'+name+'.jpg',quality:79,timeout:3600});
 await check('desktop',async()=>{
  await p.setViewportSize({width:1366,height:800});await go(f);
  const group=p.locator('.nav-dropdown').first(),button=group.locator('.dropdown-toggle'),menu=group.locator('.dropdown-menu');
  await button.click();const open=await menu.isVisible();await p.keyboard.press('Escape');let esc=await menu.isVisible();
  await p.mouse.move(1,1);await button.focus();await p.keyboard.press('Enter');const viaKey=await menu.isVisible();await p.keyboard.press('Escape');
  return {open,esc,viaKey,closed:!(await menu.isVisible())};
 });
 await check('hover',async()=>{
  await p.mouse.move(0,0);
  const g=p.locator('.taxonomy-dropdown').first(),a=g.locator('.dropdown-toggle'),m=g.locator('.dropdown-menu');
  await a.hover();const initial=[await m.isVisible(),await a.getAttribute('aria-expanded')];await p.keyboard.press('Escape');
  const esc=[await m.isVisible(),await a.getAttribute('aria-expanded')];
  await a.click();const click=await m.isVisible();await a.click();const close=!(await m.isVisible());
  return {initial,esc,click,close};
 });
 await check('drawer',async()=>{
  await p.setViewportSize({width:390,height:844});await go(f);
  await p.click('#hamburger');await p.waitForTimeout(150);
  await p.click('[data-drawer-toggle="drawerCategoryMenu"]');
  const sub=await p.locator('#drawerCategoryMenu').getAttribute('class');
  await p.keyboard.press('Escape');
  const esc=await p.evaluate(()=>[document.activeElement.id,document.querySelector('#drawer').inert,getComputedStyle(document.documentElement).overflow]);
  await p.click('#hamburger');await p.waitForTimeout(90);
  await p.setViewportSize({width:1366,height:800});await p.waitForTimeout(180);
  return {sub,esc,resize:await p.evaluate(()=>[getComputedStyle(document.documentElement).overflow,document.querySelector('#drawer').inert,document.querySelector('#hamburger').getAttribute('aria-expanded')])}
 });
 await check('toc',async()=>{
  await p.setViewportSize({width:320,height:720});await go(f);
  await p.click('.article-toc summary');await p.locator('.article-toc a').first().click();await p.waitForTimeout(300);
  await snap('article');
  return p.evaluate(()=>[document.querySelector(':target')?.getBoundingClientRect().top,document.querySelector('#topbar').getBoundingClientRect().bottom,document.documentElement.scrollWidth]);
 });
 await check('chat',async()=>{
   await p.click('#lb-chat-action');await p.waitForSelector('#mta-card.open');await p.waitForTimeout(230);
   const open=await p.evaluate(()=>{let el=document.querySelector('#mta-card');let r=el.getBoundingClientRect();return [Math.round(r.left),Math.round(r.right),Math.round(r.top),Math.round(r.bottom),document.activeElement.id]});
   await snap('chat');await p.keyboard.press('Escape');
   return {open,esc:await p.evaluate(()=>[document.querySelector('#mta-card').getAttribute('aria-hidden'),document.activeElement.id])};
 });
 await check('dark',async()=>{
   await p.setViewportSize({width:390,height:844});await go('blog/');await p.click('#toggle-dark-mobile');
   const read=()=>p.evaluate(()=>[document.body.classList.contains('dark'),document.querySelector('#toggle-dark-mobile').getAttribute('aria-pressed')]);
   const state=await read();await go('dat-xe.html');const persist=await read();await p.click('#toggle-dark-mobile');return [state,persist,await read()];
 });
 for(let file of fs.readdirSync('_site',{recursive:true}).filter(f=>f.endsWith('.html')&&fs.readFileSync('_site/'+f,'utf8').includes('id="rental-tool"'))){
  await check('tool:'+file,async()=>{
   await go(file);
   return p.evaluate(async()=>{
    const form=document.querySelector('#rental-tool'),out=form.querySelector('textarea'),btn=form.querySelector('[data-copy]'),mode=form.dataset.tool;
    let tests={initial:!!out.value.trim()};
    function fill(name,val){const i=form.elements.namedItem(name);i.value=val;i.dispatchEvent(new Event('input',{bubbles:true}))}
    if(mode==='price'){
     fill('count','3');fill('out','50000');fill('deposit','2000000');tests.day=out.value.includes('500.000')&&out.value.includes('2.500.000');
     fill('unit','package');tests.clear=!out.value;fill('rate','1000000');tests.pack=out.value.includes('3.050.000');
    }else if(mode==='draft'&&form.elements.namedItem('start')&&form.elements.namedItem('end')){
     fill('start','2027-02-08T09:00');fill('end','2027-02-07T09:00');tests.reject=!out.value.trim();fill('end','2027-02-09T12:00');tests.valid=!!out.value;
    }else{
     let inp=form.querySelector('input[type=text],select');
     if(inp){let first=out.value;fill(inp.name,inp.tagName==='SELECT'?inp.options[1].value:'Test');tests.update=out.value!==first;}
    }
    btn.click();await Promise.resolve();tests.copy=!!window.copied&&window.copied===out.value;return tests;
   });
  })
 }
 await check('priceJump',async()=>{await go('banggia.html');await p.click('.lb-more');await p.waitForTimeout(220);return p.evaluate(()=>[location.hash,document.querySelector('#lb-ledger').scrollWidth-document.querySelector('#lb-ledger').clientWidth])});
 fs.writeFileSync('checks/flows.json',JSON.stringify(R));await ctx.close();
}