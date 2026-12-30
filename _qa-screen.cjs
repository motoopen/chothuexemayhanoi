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
  try {
    await go();
    await inspect('desk'); await snap('desk');
    await axe('desktop');
    if(await page.locator('.lb-picker').count()){
      check('shortcuts',await page.locator('.footer-rental-grid a').count());
      check('planDay',await page.locator('[data-plan=day]').evaluate(e=>{e.click();return document.querySelector('#hminiPrice').innerText}));
      check('footerHome',await page.locator('#main').evaluate(e=>e.querySelectorAll('p a[href^="/"]').length));
      await page.locator('[data-plan=week]').click({timeout:3500});
      check('week',await page.locator('#hminiPrice').textContent());
      await page.locator('[data-plan=week]').press('ArrowRight');
      check('month',await page.locator('#hminiPrice').textContent());
      await jump('#chon-xe');await snap('fleet');
      await page.locator('.lb-switch button').last().click({timeout:3500}); await wait(650);
      check('carousel',await page.locator('#lb-fleet').evaluate(e=>e.scrollLeft));
      await jump('#bang-gia-thue-xe'); await snap('rates');
      await jump('.mapp-steps'); await snap('steps');await jump('#mapp-giao');await snap('handover');
      await jump('.lb-book');await snap('book');
      await jump('.footer-rental-grid'); await snap('footer');
      await page.evaluate(()=>scrollTo({top:0,behavior:'instant'}));
      for(const [w,h] of [[1121,800],[1024,768],[810,900],[768,1024],[430,932],[390,844],[360,800],[320,680]]) {
        await viewport(w,h);await inspect('home'+w);await snap('home'+w);
      }
      await viewport(390);
      await axe('phone');
      await page.locator('#mta-bubble').click({timeout:2200});
      await wait(350);
      check('chat',await page.locator('#mta-card').getAttribute('class'));
      await page.keyboard.press('Escape');
      await go();
      await jump('#bang-gia-thue-xe');
      await page.locator('.lb-compare button').last().click({timeout:2800});
      check('priceSwitch',await page.locator('#lb-ledger').isVisible());
      await snap('priceMobile');await axe('compare');
      await jump('#mapp-giao');await snap('mpickup');
      await go();
      await page.locator('#hamburger').click({timeout:3000});await wait(440);
      check('menu',await page.locator('#drawer').getAttribute('aria-hidden')); await snap('menu');
      await page.keyboard.press('Escape');await wait(400);
      check('escape',await page.locator('#drawer').getAttribute('aria-hidden'));
      await page.locator('#toggle-dark-mobile').click({timeout:3500});await wait(430);await snap('night');await axe('night');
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
      await viewport(390); await go(path); await inspect(name); await snap(name); await axe(name);
      await viewport(1366,880); await inspect('wide'+name); await snap('wide'+name);
    }
    await viewport(375,812);
    for (let path of ["dat-xe.html","du-toan-chi-phi.html","khu-vuc-phuc-vu.html","chon-xe.html","thue-xe-theo-nhom.html","thue-xe-doanh-nghiep.html","thue-xe-14-ngay.html","giao-xe-khach-san.html","chi-duong-nhan-xe.html","coc-va-hoan-coc.html","doi-lich-huy-xe.html","ho-tro-dang-thue.html","bien-ban-giao-nhan.html","anh-xe-thuc-te.html","bao-duong-xe-thue.html","en/hanoi-motorbike-rental.html"]) {
      await page.goto(url+path,{waitUntil:'domcontentloaded'});
      await wait(100);
      await inspect(path);
    }
    await go('blog/xe-ga-hay-xe-so/');
    check('articleFocus',await page.evaluate(()=>[...document.querySelectorAll('table')].map(t=>[t.scrollWidth>t.clientWidth,t.tabIndex])));
  } catch (e){check('exception',e.message)}
  try {
// Build an offline review copy from the same Jekyll output, without registering the production worker.
const read = p => fs.readFileSync('_site/'+p,'utf8');
const asset = (p,mime) => 'data:'+mime+';base64,'+fs.readFileSync('_site/'+p).toString('base64');
for (let [source,output] of [['index.html','Motoopen-Long-Bien.html']]) {
 let html=read(source).replace(/<link\b[^>]*>/gi,t=>{
   if(!t.includes('rel="stylesheet"'))return t.includes('rel="canonical"')?t:'';
   const path=t.match(/href="\/chothuexemayhanoi\/([^"]+)/)[1];
   let css=read(path).replace(/url\(["']?[^()]*?([\w-]+\.woff2)["']?\)/g,(m,file)=>{
     const filename='assets/vendor/fontawesome/'+file;
     return fs.existsSync('_site/'+filename)?'url('+asset(filename,'font/woff2')+')':m;
   });
   return '<style>'+css+'</style>';
 }).replace(/<script\b[^>]*?src="\/chothuexemayhanoi\/([^"]+)"[^>]*><\/script>/g,(tag,p)=>{
   if (p.endsWith('pwa.js')||p.includes('motoai'))return '';
   return '<script>'+read(p).replace(/<\/script/gi,'<\\/script')+'</script>';
 }).replace(/(?:https:\/\/i.postimg.cc\/brsmsj5N\/IMG_5215.jpg|\/chothuexemayhanoi\/assets\/images\/brand\/motoopen-logo-128.jpg)/g,()=>asset('assets/images/brand/motoopen-logo-128.jpg','image/jpeg'))
 .replace(/\/chothuexemayhanoi\/(assets\/images\/[\w\-./]+\.webp)/g,(t,p)=>asset(p,'image/webp'))
 .replace(/src="\/chothuexemayhanoi\/assets\/images\/vehicles\/(IMG_\d+).jpeg"/g,(t,p)=>'src="'+asset('assets/images/vehicles/'+p+'-320.webp','image/webp')+'"')
 .replace(/href="\/chothuexemayhanoi\//g,'href="https://motoopen.github.io/chothuexemayhanoi/')
 .replace('<head>', '<head><style>body.long-bien .bottom-appbar nav{padding-right:0!important}</style>')
 .replace('index,follow,max-snippet:-1,max-image-preview:large,max-video-preview:-1','noindex,nofollow');
 fs.writeFileSync('screens/'+output,html);
}

  const offline=await browser.newPage({viewport:{width:390,height:844},serviceWorkers:'block'});
  offline.on('pageerror',e=>check('preview-error',e.message));
  await offline.goto(require('url').pathToFileURL(process.cwd()+'/screens/Motoopen-Long-Bien.html').href,{waitUntil:'load'});
  await offline.waitForTimeout(400);
  await offline.locator('[data-plan=week]').click({timeout:2500});
  check('preview',await offline.evaluate(()=>[document.querySelector('#hminiPrice').textContent, document.querySelector('.lb-photo img').naturalWidth, document.documentElement.scrollWidth, document.fonts.check('900 14px "Font Awesome 6 Free"')]));
  await wait(350);await offline.screenshot({path:'screens/offline.jpg',quality:90});
  } catch(e) {check('portable',e.message)}
  fs.writeFileSync('screens/results.json',JSON.stringify(report,null,2));
  console.log(JSON.stringify(report));
  await browser.close();
})().catch(e=>{console.error(e);process.exit(1)});