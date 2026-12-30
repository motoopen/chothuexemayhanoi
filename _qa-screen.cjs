const {chromium}=require('playwright-core');
const fs=require('fs');
(async()=>{
  const browser=await chromium.launch({executablePath:'/usr/bin/google-chrome'});
  const page=await browser.newPage({viewport:{width:1440,height:940},serviceWorkers:'block',locale:'vi-VN'});
  const url='http://127.0.0.1:8383/chothuexemayhanoi/';
  const report=[];
  const check=(name,result)=>report.push([name,result]);
  page.on('pageerror', e =>check('pageerror',e.message));
  page.on('response',r=>{if(r.status()>=400&&r.url().startsWith(url))check('http',r.url())});
  await page.route('**/*',route=>route.request().url().startsWith(url)?route.continue():route.abort());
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
  try {
    await go();
    await inspect('desk'); await snap('desk');
    if(await page.locator('.lb-picker').count()){
      await page.locator('[data-plan=week]').click({timeout:3500});
      check('week',await page.locator('#hminiPrice').textContent());
      await page.locator('[data-plan=week]').press('ArrowRight');
      check('month',await page.locator('#hminiPrice').textContent());
      await jump('#chon-xe');await snap('fleet');
      await page.locator('.lb-switch button').last().click({timeout:3500}); await wait(650);
      check('carousel',await page.locator('#lb-fleet').evaluate(e=>e.scrollLeft));
      await jump('#bang-gia-thue-xe'); await snap('rates');
      await jump('.mapp-steps'); await snap('steps');
      await jump('.lb-book');await snap('book');
      await jump('.footer-rental-grid'); await snap('footer');
      await page.evaluate(()=>scrollTo({top:0,behavior:'instant'}));
      for(const [w,h] of [[1121,800],[1024,768],[810,900],[768,1024],[430,932],[390,844],[360,800],[320,680]]) {
        await viewport(w,h);await inspect('home'+w);await snap('home'+w);
      }
      await viewport(390);
      await page.locator('#hamburger').click({timeout:3000});await wait(440);
      check('menu',await page.locator('#drawer').getAttribute('aria-hidden')); await snap('menu');
      await page.keyboard.press('Escape');await wait(400);
      check('escape',await page.locator('#drawer').getAttribute('aria-hidden'));
      await page.locator('#toggle-dark-mobile').click({timeout:3500});await wait(430);await snap('night');
      await jump('#chon-xe');await snap('mfleet');
      await jump('#bang-gia-thue-xe');await snap('mrates');
      await jump('.lb-book'); await snap('mbook');
      await page.evaluate(()=>location.hash='thue-xe-cho-sinh-vien'); await wait(650);
      check('anchor',await page.locator('#thue-xe-cho-sinh-vien').evaluate(e=>e.checkVisibility()));
      await page.locator('#toggle-dark-mobile').click({timeout:3500});
      await page.emulateMedia({reducedMotion:'reduce'});
      check('reduced',await page.locator('.lb-photo img').evaluate(e=>getComputedStyle(e).animationName));
      await page.emulateMedia({reducedMotion:'no-preference'});
    }
    for (const [name,path] of [['guide','dat-xe.html'],['prices','banggia.html'],['article','blog/xe-ga-hay-xe-so/'],['list','blog/']]) {
      await viewport(390); await go(path); await inspect(name); await snap(name);
      await viewport(1366,880); await inspect('wide'+name); await snap('wide'+name);
    }
  } catch (e){check('exception',e.message)}
  fs.writeFileSync('screens/results.json',JSON.stringify(report,null,2));
  console.log(JSON.stringify(report));
  await browser.close();
})().catch(e=>{console.error(e);process.exit(1)});