const {chromium}=require('playwright-core');
const fs=require('fs');
(async()=>{
  const browser=await chromium.launch({executablePath:'/usr/bin/google-chrome'});
  const page=await browser.newPage({viewport:{width:1440,height:940},serviceWorkers:'block',locale:'vi-VN'});
  const url='http://127.0.0.1:8383/chothuexemayhanoi/';
  const report=[];
  const axe = async path=>{
    await page.addScriptTag({path:require.resolve('axe-core/axe.min.js')});
    const issues=await page.evaluate(async ()=>(await axe.run({runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21aa']}})).violations.map(v=>[v.id,v.nodes.length,v.nodes.slice(0,4).map(n=>n.target.join(' '))]));
    check('axe'+path,issues);
  };
  const check=(name,result)=>report.push([name,result]);
  page.on('pageerror', e =>check('pageerror',e.message));
  page.on('response',r=>{if(r.status()>=400&&r.url().startsWith(url))check('http',r.url())});
  await page.route('**/*',route=>{
    const req = route.request().url();
    if (req === 'https://motoopen.github.io/chothuexemayhanoi/motoai_v39_modelfirst_nomarkdown_nolink.js')return route.fulfill({contentType:'application/javascript',body:fs.readFileSync('_site/motoai_v39_modelfirst_nomarkdown_nolink.js')});
    return req.startsWith(url)?route.continue():route.abort();
  });
  const wait=(time=190)=>page.waitForTimeout(time);
  const snap=async(name)=>{await wait();await page.screenshot({path:'screens/'+name+'.jpg',quality:91,timeout:5500})};
  const viewport=async(w,h=844)=>{await page.setViewportSize({width:w,height:h});await wait(100)};
  const inspect=async name=>check(name,await page.evaluate(()=>({
    view:innerWidth,doc:document.documentElement.scrollWidth,
    heading:document.querySelectorAll('h1').length,
    wide:[...document.querySelectorAll('main section,main article,footer,main h1,main h2,.lb-fares,main .lb-actions')].filter(e=>e.getBoundingClientRect().right>innerWidth+1 && !e.closest('#lb-fleet')).map(e=>e.tagName+'.'+e.className).slice(0,8),
    pic:document.querySelector('.lb-photo img')?.currentSrc.split('/').pop(),
    top:document.querySelector('#topbar')?.offsetHeight
  })));
  const go=async(path='')=>{await page.goto(url+path,{waitUntil:'domcontentloaded'});await page.evaluate(()=>document.fonts.ready);await wait(300)};
  const jump=async selector=>{await page.locator(selector).first().evaluate(e=>e.scrollIntoView({behavior:'instant',block:'start'}));await wait(350)};
const site=fs.readdirSync('_site',{recursive:true}).filter(x=>x.endsWith('.html'));
  const details={};
  for(const path of site){
    const html=fs.readFileSync('_site/'+path,'utf8');
    const tags = [...html.matchAll(/<link\b[^>]*\bhref="([^"]+\.css[^"]*)"/g)].map(m=>m[1].split('/').pop());
    const scripts = [...html.matchAll(/<script\b[^>]*\bsrc="([^"]+\.js[^"]*)"/g)].map(m=>m[1].split('/').pop());
    const key=['id="topbar"','class="premium app-footer"','class="bottom-appbar"','class="lb-progress"','id="lb-close"','id="hminiPrice"','motoai_v39','class="footer-rental-grid"'].map(k=>html.split(k).length-1);
    const title = html.match(/<title>([\s\S]*?)<\/title>/)?.[1];
    const footer=html.split('footer-rental-grid"').pop().split('</section>')[0];
    const footlinks=Array.from(footer.matchAll(/<a [^>]*?href="([^"]*)"/g),m=>m[1]);
    const meta = html.match(/<meta [^>]*?(?:description|og:title|twitter:title)[^>]*?>|<link[^>]*canonical[^>]*>/g);
    const h1 = html.match(/<h1\b[^>]*>[\s\S]*?<\/h1>/g);
    const refs = [...html.matchAll(/<a\b[^>]*?\bhref="([^"]*)"/g)].map(m=>m[1].replace('https://motoopen.github.io/','/')).sort();
    details[path]={tags,scripts,key,title,meta,h1,footlinks,refs,main:html.match(/<main\b[^>]*>/)?.[0]};
  }
  fs.writeFileSync('screens/pages.json',JSON.stringify(details));
  const cases=['index.html','gioithieu.html','dichvu.html','banggia.html','thutuc.html','loaixe.html','huongdan.html','kinhnghiem.html','faq.html','lienhe.html','mangxahoi.html','chinhsachbaomat.html','dieukhoansudung.html','dat-xe.html','blog/index.html','blog/danh-muc/index.html','404.html','blog/xe-ga-hay-xe-so/index.html'];
  try {
    await viewport(390);
    for(let p of cases) {
      await go(p);
      const name=p.replaceAll('/','_').replace('.html','');
      await inspect(name);
      await snap(name);
      const state=await page.evaluate(()=>[document.querySelectorAll('.footer-rental-grid a').length,document.querySelectorAll('#lb-chat-action, #mta-bubble').length,document.querySelectorAll('.bottom-appbar a').length,document.querySelectorAll('#tocList a').length,getComputedStyle(document.body).getPropertyValue('--lb-red')]);
      check('ui-'+name,state);
      if(await page.locator('.lb-picker').count()){
        await page.locator('[data-plan=week]').click({timeout:2200});
        check('choice-'+name,await page.locator('#hminiPrice').textContent());
        await page.evaluate(()=>scrollTo(0,0));
      }
      if(['index','dichvu','blog_xe-ga-hay-xe-so_index','dat-xe','faq','banggia','lienhe','kinhnghiem','dieukhoansudung','blog_index','404'].includes(name))await axe(name);
      if(['index','dichvu','blog_xe-ga-hay-xe-so_index','dat-xe'].includes(name)) {
        await page.locator('#lb-chat-action').click({timeout:2300});
        await wait(450);
        check('chat-'+name,await page.evaluate(()=>[document.querySelector('#mta-card')?.className,document.querySelectorAll('#lb-chat-action,#mta-bubble').length]));
        await page.keyboard.press('Escape');
        await page.locator('#hamburger').click({timeout:2500});
        check('open-'+name,await page.locator('#drawer').getAttribute('aria-hidden'));
        await page.keyboard.press('Escape');
        await page.locator('#toggle-dark-mobile').click({timeout:2500});await wait(320);
        check('dark-'+name,await page.evaluate(()=>document.body.classList.contains('dark')));
        await page.locator('#toggle-dark-mobile').click({timeout:2500});
      }
    }
    for(const w of [320,768,1024,1366]){
      await viewport(w,890);
      for(const path of ['dichvu.html','banggia.html','gioithieu.html','lienhe.html','blog/index.html','dat-xe.html','index.html']){
        await page.goto(url+path,{waitUntil:'domcontentloaded'});await wait(110);
        await inspect(w+'-'+path);
        if(['dichvu.html','banggia.html','index.html'].includes(path))await snap(w+'-'+path.split('.')[0]);
      }
    }
    for(const w of [320,390,1366]){
      await viewport(w,844);await go('banggia.html');
      await page.locator('.lb-more').click({timeout:3000});await wait(1150);
      check('priceJump-'+w,await page.evaluate(()=>[location.hash, document.querySelector('#mapp-banggia').getBoundingClientRect().top,document.querySelector('#topbar').getBoundingClientRect().bottom,document.querySelectorAll('a[href="#mapp-banggia"]').length]));
      check('priceTable-'+w, await page.evaluate(()=>{const box=document.querySelector('#lb-ledger'); return [box.clientWidth, box.scrollWidth, box.querySelectorAll('td[data-label]').length, getComputedStyle(box.querySelector('td')).display]}));
      await snap(w+'-priceJump');
    }
  }catch(e){check('error',e.message)}
  fs.writeFileSync('screens/results.json',JSON.stringify(report));
  console.log('summary',site.length,JSON.stringify(report));
  await browser.close();
})().catch(e=>{console.error(e);process.exit(1)});