'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const {createRequire}=require('node:module'),{pathToFileURL}=require('node:url');
const req=process.env.GTWIND_NODE_PACKAGES?createRequire(path.join(process.env.GTWIND_NODE_PACKAGES,'..','package.json')):require;
const {chromium}=req('playwright');
const root=path.resolve(__dirname,'..'),cfg=JSON.parse(fs.readFileSync(path.join(root,'data/supervision-grove-q2.json'))),out=path.join(root,cfg.salida);
const analysis=JSON.parse(fs.readFileSync(path.join(out,'analisis-supervision.json')));
(async()=>{
 const browser=await chromium.launch({headless:true,executablePath:process.env.GTWIND_CHROME||'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'});
 const errors=[],requests=[];
 try{
  const page=await browser.newPage();page.on('pageerror',e=>errors.push(e.message));
  page.on('request',r=>{if(/^https?:/.test(r.url()))requests.push(r.url());});
  await page.goto(pathToFileURL(path.join(out,'visor-supervision.html')).href);
  for(const width of [320,390,768,1360]){
   await page.setViewportSize({width,height:1000});
   assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),`overflow ${width}`);
   for(let i=0;i<analysis.escenarios.length;i++){
    await page.selectOption('#scenario',String(i));
    const scenario=analysis.escenarios[i];
    assert.equal(await page.locator('#trace tr').count(),scenario.traza.length);
    for(let j=0;j<scenario.traza.length;j++){
     await page.locator('#step').evaluate((el,v)=>{el.value=v;el.dispatchEvent(new Event('input',{bubbles:true}));},j);
     const row=scenario.traza[j];
     assert.equal(await page.locator('#enable').textContent(),row.en_modelado?'ALTO':'BAJO');
     assert.equal(await page.locator('#state').textContent(),row.estado.replaceAll('_',' '));
     assert.equal(await page.locator('#trace .current').count(),1);
    }
   }
  }
  await page.selectOption('#scenario','0');await page.click('#next');
  assert.equal(await page.locator('#step').inputValue(),'1');
  assert.equal(await page.locator('#pending li').count(),7);
  const unknown=analysis.escenarios.findIndex(s=>s.id==='fault_desconocido');
  await page.selectOption('#scenario',String(unknown));assert.match(await page.locator('#trace').textContent(),/\?/);
  for(const href of await page.locator('a[href]').evaluateAll(nodes=>nodes.map(n=>n.getAttribute('href'))))
   assert.ok(fs.existsSync(path.resolve(out,href)),href);
  await page.selectOption('#scenario',String(analysis.escenarios.findIndex(s=>s.id==='rearme_manual')));
  await page.screenshot({path:path.join(out,'vista-supervision.png'),fullPage:true});
  assert.deepEqual(errors,[]);assert.deepEqual(requests,[]);
  const report={revision:'C3-Q2',resultado:'superado',anchos:[320,390,768,1360],
   escenarios:analysis.escenarios.length,todos_los_pasos_comparados:true,errores:errors,solicitudes_red:requests};
  fs.writeFileSync(path.join(out,'verificacion-visor.json'),JSON.stringify(report,null,2)+'\n');
  console.log(JSON.stringify(report));
 }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
