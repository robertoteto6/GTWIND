const {createRequire}=require('module');
const path=require('path'), fs=require('fs'), assert=require('assert');
const req=process.env.GTWIND_NODE_PACKAGES?createRequire(path.join(process.env.GTWIND_NODE_PACKAGES,'..','package.json')):require;
const {chromium}=req('playwright');
const root=path.resolve(__dirname,'..'),out=path.join(root,'outputs/c3-niebla-20261007');
(async()=>{
  const browser=await chromium.launch({headless:true,executablePath:process.env.GTWIND_CHROME||'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'});
  try{
    const page=await browser.newPage(),errors=[];
    page.on('pageerror',e=>errors.push(e.message));
    await page.goto('file://'+path.join(out,'visor-niebla.html'));
    assert.equal(await page.locator('#n3-rows tr').count(),5);
    const original=await page.locator('#n3-summary').innerText();
    await page.selectOption('#n3-variante','actual');
    assert.notEqual(await page.locator('#n3-summary').innerText(),original);
    await page.selectOption('#n3-entrada','2');
    assert((await page.locator('#n3-budget').innerText()).includes('Entrada'));
    await page.selectOption('#n3-presion','0');
    assert((await page.locator('#n3-summary').innerText()).includes('sin flujo'));
    assert((await page.locator('#n3-rows').innerText()).includes('0,000'));
    await page.selectOption('#n3-presion','objetivo');
    await page.selectOption('#n3-variante','redondeado');
    await page.selectOption('#n3-entrada','4');
    const widths=[320,390,768,1360];
    for(const width of widths){
      await page.setViewportSize({width,height:980});
      await page.waitForFunction(()=>{const el=document.querySelector('#n3-front');return Math.abs(el.getBoundingClientRect().width-el.viewBox.baseVal.width)<1});
      assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),`Overflow at ${width}`);
      const svg=await page.locator('#n3-front').evaluate(el=>({width:el.getBoundingClientRect().width,viewBox:el.viewBox.baseVal.width,circles:el.querySelectorAll('circle').length}));
      assert(Math.abs(svg.width-svg.viewBox)<1);assert.equal(svg.circles,5);
      await page.screenshot({path:path.join(out,`visor-${width}.png`),fullPage:true});
    }
    // Every combination must render; all figures come from the checked solver.
    for(const variant of ['actual','redondeado','equilibrado'])for(const inlet of ['2','4','6'])for(const loss of ['sin_locales','K2','K8']){
      await page.selectOption('#n3-variante',variant);await page.selectOption('#n3-entrada',inlet);await page.selectOption('#n3-perdidas',loss);
      assert.equal(await page.locator('#n3-rows tr').count(),5);
      assert(!(await page.locator('#n3-summary').innerText()).match(/NaN|undefined/));
    }
    assert.deepEqual(errors,[]);
    fs.writeFileSync(path.join(out,'verificacion-visor.json'),JSON.stringify({revision:'C3-N3',anchos:widths,combinaciones:27,errores:errors,pruebas_superadas:true},null,2)+'\n');
    console.log('N3: interfaz, 27 combinaciones y cuatro anchuras comprobadas');
  }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exit(1)});
