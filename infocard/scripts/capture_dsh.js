const path = require('path');
async function main(){
  const args = process.argv.slice(2);
  const htmlPath = args[0];
  const outputPath = args[1];
  const width = parseInt(args[2]) || 1080;
  const scale = parseFloat(args[3]) || 2;

  const { createRequire } = require('module');
  const req = createRequire(__filename);
  const { chromium } = req('playwright');

  const browser = await chromium.launch({ channel: 'chrome' });
  const context = await browser.newContext({ deviceScaleFactor: scale });
  const page = await context.newPage();

  await page.setViewportSize({ width, height: 3000 });
  const fileUrl = 'file://' + path.resolve(htmlPath);
  await page.goto(fileUrl, { waitUntil: 'networkidle' });
  await page.waitForTimeout(2000);

  await page.evaluate(() => {
    const body = document.body;
    const s = body.style;
    s.setProperty('display','block','important');
    s.setProperty('min-height','auto','important');
    s.setProperty('height','auto','important');
    s.setProperty('margin','0','important');
    s.setProperty('padding','0','important');
    window.scrollTo(0,0);
  });
  await page.waitForTimeout(300);

  const cardInfo = await page.evaluate(() => {
    const el = document.querySelector('.card') || document.body.children[0];
    if(!el) return null;
    const r = el.getBoundingClientRect();
    return { top:r.top, left:r.left, width:r.width, height:r.height };
  });

  if(cardInfo && cardInfo.width>50 && cardInfo.height>50){
    const vpW = Math.max(1, Math.ceil(cardInfo.width));
    const vpH = Math.max(1, Math.ceil(cardInfo.top) + Math.ceil(cardInfo.height));
    await page.setViewportSize({ width:vpW, height:vpH });
    await page.waitForTimeout(200);
    await page.screenshot({ path:path.resolve(outputPath), type:'png', fullPage:false });
  } else {
    await page.screenshot({ path:path.resolve(outputPath), type:'png', fullPage:true });
  }
  await browser.close();
  console.log('OK: ' + path.resolve(outputPath));
}
main().catch(e=>{ console.error(e.message); process.exit(1); });
