const {chromium}=require('playwright-core');
(async()=>{
const browser=await chromium.launch({executablePath:'/usr/bin/google-chrome'});
const page=await browser.newPage({viewport:{width:390,height:844},serviceWorkers:'block'});
await page.goto('http://127.0.0.1:8383/chothuexemayhanoi/',{waitUntil:'domcontentloaded'});
await page.waitForTimeout(1000);
await page.screenshot({path:'screens/initial.jpg'});
await browser.close();
})().catch(e=>{console.error(e);process.exit(1)});