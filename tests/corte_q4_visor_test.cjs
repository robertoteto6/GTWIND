'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const {createRequire}=require('node:module'),{pathToFileURL}=require('node:url');
const req=process.env.GTWIND_NODE_PACKAGES?createRequire(path.join(process.env.GTWIND_NODE_PACKAGES,'..','package.json')):require;
const {chromium}=req('playwright'),root=path.resolve(__dirname,'..');
const config=JSON.parse(fs.readFileSync(path.join(root,'data/corte-independiente-q4.json')));
const out=path.join(root,config.salida),report=JSON.parse(fs.readFileSync(path.join(out,'analisis-corte.json')));
(async()=>{
 const browser=await chromium.launch({headless:true,executablePath:process.env.GTWIND_CHROME||'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'});
 const errors=[],requests=[];
 try{
  const page=await browser.newPage();page.on('pageerror',e=>errors.push(e.message));
  page.on('request',r=>{if(/^https?:/.test(r.url()))requests.push(r.url());});
  await page.goto(pathToFileURL(path.join(out,'visor-corte.html')).href);
  let comparisons=0;
  for(const width of [320,390,768,1360]){
   await page.setViewportSize({width,height:1000});
   assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),`overflow ${width}`);
   for(let n=0;n<report.escenarios.length;n++){
    await page.selectOption('#scenario',String(n));const scenario=report.escenarios[n];
    assert.equal(await page.locator('#trace tr').count(),scenario.traza.length);
    for(let step=0;step<scenario.traza.length;step++){
     await page.locator('#step').evaluate((el,v)=>{el.value=v;el.dispatchEvent(new Event('input',{bubbles:true}));},step);
     const row=scenario.traza[step];
     assert.equal(await page.locator('#enable').textContent(),row.en_modelado?'ALTO':'BAJO');
     assert.equal(await page.locator('#latch').textContent(),row.enclavado?'CORTE MEMORIZADO':'PERMISO MEMORIZADO');
     assert.equal(await page.locator('#watchdog').textContent(),row.wdo_n===null?'?':row.wdo_n?'ALTO':'BAJO');
     assert.equal(await page.locator('#trace .current').count(),1);comparisons++;
    }
   }
  }
  await page.selectOption('#scenario','0');await page.click('#next');
  assert.equal(await page.locator('#step').inputValue(),'1');
  assert.equal(await page.locator('#pending li').count(),report.pendientes.length);
  for(const href of await page.locator('a[href]').evaluateAll(nodes=>nodes.map(n=>n.getAttribute('href'))))
   assert.ok(fs.existsSync(path.resolve(out,href)),href);
  assert.deepEqual(errors,[]);assert.deepEqual(requests,[]);
  const result={revision:'C3-Q4',resultado:'superado',anchos:[320,390,768,1360],escenarios:report.escenarios.length,
   pasos_comparados:comparisons,errores:errors,solicitudes_red:requests};
  fs.writeFileSync(path.join(out,'verificacion-visor.json'),JSON.stringify(result,null,2)+'\n');console.log(JSON.stringify(result));
 }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
