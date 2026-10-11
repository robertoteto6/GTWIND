'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const {createRequire}=require('node:module'),{pathToFileURL}=require('node:url');
const req=process.env.GTWIND_NODE_PACKAGES?createRequire(path.join(process.env.GTWIND_NODE_PACKAGES,'..','package.json')):require;
let chromium;
try{({chromium}=req('playwright'))}catch(error){
 const p=path.join(require('node:os').homedir(),'.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
 if(!fs.existsSync(p))throw error;({chromium}=require(p));
}
const out=path.resolve(__dirname,'../outputs/orientacion-trazas-a11-20261009');
(async()=>{
 const browser=await chromium.launch({headless:true,executablePath:process.env.GTWIND_CHROME||'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'});
 const errors=[],requests=[];
 try{
  const page=await browser.newPage({acceptDownloads:true});page.on('pageerror',e=>errors.push(e.message));
  page.on('request',r=>{if(/^https?:/.test(r.url()))requests.push(r.url())});
  await page.goto(pathToFileURL(path.join(out,'visor-comparacion.html')).href);
  assert.equal(await page.locator('#comparison tr').count(),7);
  assert.equal(await page.locator('#layout option').count(),7);
  assert.equal(await page.evaluate(()=>A11_STATE().current.metrics.sources.length),5);
  const hash=()=>page.locator('canvas').evaluate(c=>{
   const data=c.getContext('2d').getImageData(0,0,c.width,c.height).data;
   let v=2166136261;for(let i=0;i<data.length;i+=4)v=Math.imul(v^data[i],16777619);return v>>>0;
  });
  const candidates=await page.evaluate(()=>A11_STATE().decision.candidatos_a_estudiar);
  for(const width of [320,390,768,1360]){
   await page.setViewportSize({width,height:1000});await page.waitForTimeout(100);
   assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),'overflow '+width);
   const views=new Set();for(const view of ['side','top','iso']){await page.click('[data-view='+view+']');views.add(await hash())}
   assert.equal(views.size,3);
   await page.selectOption('#layout',candidates[0]);
   assert.equal(await page.evaluate(()=>A11_STATE().current.alternativa),candidates[0]);
   assert.equal(await page.locator('#condition option').count(),6);
   const condition=candidates[0]+'-nx-48';await page.selectOption('#condition',condition);
   assert.equal(await page.evaluate(()=>A11_STATE().current.settings.nx),48);
  }
  await page.locator('#time').evaluate(el=>{el.value=.5;el.dispatchEvent(new Event('input',{bubbles:true}))});
  assert.equal(await page.locator('#time-label').textContent(),'0.50 s');
  const downloadPromise=page.waitForEvent('download');await page.click('#download');const download=await downloadPromise;
  const data=JSON.parse(fs.readFileSync(await download.path()));
  assert.equal(data.revision,'A11-C3');assert.equal(data.validacion_fisica,false);assert.equal(data.settings.jets.length,5);
  assert.ok(Object.values(data.medidas).every(v=>v===null));assert.ok(data.fuentes.length>0);
  for(const href of await page.locator('a[href]').evaluateAll(nodes=>nodes.map(n=>n.getAttribute('href'))))assert.ok(fs.existsSync(path.resolve(out,href)),href);
  await page.selectOption('#layout','REF');await page.click('[data-view=side]');
  await page.screenshot({path:path.join(out,'referencia.png'),fullPage:true});
  await page.selectOption('#layout',candidates[0]);
  await page.screenshot({path:path.join(out,'candidato.png'),fullPage:true});
  assert.deepEqual(errors,[]);assert.deepEqual(requests,[]);
  fs.writeFileSync(path.join(out,'verificacion-visor.json'),JSON.stringify({revision:'A11-C3',resultado:'superado',
   anchos:[320,390,768,1360],vistas:3,alternativas:7,seleccion_sensibilidad_verificada:true,
   descarga_verificada:true,errores:errors,solicitudes_red:requests},null,2)+'\n');
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
