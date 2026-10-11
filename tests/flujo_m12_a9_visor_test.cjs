'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const {createRequire}=require('node:module'),{pathToFileURL}=require('node:url');
const req=process.env.GTWIND_NODE_PACKAGES?createRequire(path.join(process.env.GTWIND_NODE_PACKAGES,'..','package.json')):require;
let chromium;
try{({chromium}=req('playwright'))}
catch(error){
 const bundled=path.join(require('node:os').homedir(),'.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
 if(!fs.existsSync(bundled))throw error;
 ({chromium}=require(bundled));
}
const out=path.resolve(__dirname,'../outputs/simulacion-m12-a9-20261009');
(async()=>{
 const browser=await chromium.launch({headless:true,executablePath:process.env.GTWIND_CHROME||'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'});
 const errors=[],requests=[];
 try{
  const page=await browser.newPage({acceptDownloads:true});page.on('pageerror',e=>errors.push(e.message));
  page.on('request',r=>{if(/^https?:/.test(r.url()))requests.push(r.url())});
  await page.goto(pathToFileURL(path.join(out,'visor-m12.html')).href);
  assert.equal(await page.locator('#nozzles tr').count(),5);
  assert.equal(await page.evaluate(()=>A9_STATE().current.metrics.sources.length),5);
  for(const width of [320,390,768,1360]){
   await page.setViewportSize({width,height:1000});
   await page.waitForTimeout(100);
   assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),'overflow '+width);
   for(const view of ['top','side','iso'])await page.click('[data-view='+view+']');
   await page.locator('#time').evaluate(el=>{el.value=.5;el.dispatchEvent(new Event('input',{bubbles:true}))});
   assert.equal(await page.locator('#time-label').textContent(),'0.50 s');
  }
  await page.setViewportSize({width:1360,height:1000});
  const downloadPromise=page.waitForEvent('download');await page.click('#download');const download=await downloadPromise;
  const file=await download.path(),data=JSON.parse(fs.readFileSync(file));
  assert.equal(data.mecanica,'C3-M12');assert.equal(data.validacion_fisica,false);
  assert.equal(data.settings.jets.length,5);assert.ok(data.fuentes.length>0);
  assert.ok(Object.values(data.medidas).every(v=>v===null));
  for(const [id,value] of [['loss','K8'],['speed','0.2'],['car','VACIA'],['grid','24'],['drop','0']])await page.selectOption('#'+id,value);
  assert.equal(await page.evaluate(()=>A9_STATE().current),null);
  assert.ok(await page.locator('#download').isDisabled());
  await page.click('#calculate');await page.waitForFunction(()=>A9_STATE().current!==null,{},{timeout:60000});
  const result=await page.evaluate(()=>A9_STATE().current);
  assert.equal(result.settings.withCar,false);assert.equal(result.settings.nx,24);assert.equal(result.settings.droplet,0);
  assert.equal(result.settings.u,.2);assert.ok(result.metrics.massRelativeError<1e-5);
  assert.equal(result.metrics.sources.length,5);
  const ids=new Set(result.traces.map(t=>t.nozzleId));assert.equal(ids.size,5);
  await page.click('#calculate');await page.click('#cancel');
  assert.equal(await page.evaluate(()=>A9_STATE().current),null);
  assert.ok(await page.locator('#download').isDisabled());
  assert.deepEqual(errors,[]);assert.deepEqual(requests,[]);
  for(const href of await page.locator('a[href]').evaluateAll(nodes=>nodes.map(n=>n.getAttribute('href'))))assert.ok(fs.existsSync(path.resolve(out,href)),href);
  await page.reload();
  assert.equal(await page.evaluate(()=>A9_STATE().current.metrics.sources.length),5);
  await page.waitForTimeout(150);
  await page.screenshot({path:path.join(out,'visor-preview.png'),fullPage:true});
  const verification={revision:'A9-C3',resultado:'superado',anchos:[320,390,768,1360],
   calculo_worker_verificado:true,exportacion_verificada:true,invalida_al_cambiar:true,
   errores:errors,solicitudes_red:requests};
  fs.writeFileSync(path.join(out,'verificacion-visor.json'),JSON.stringify(verification,null,2)+'\n');console.log(JSON.stringify(verification));
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
