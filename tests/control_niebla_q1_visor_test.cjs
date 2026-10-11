'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const {createRequire}=require('node:module'),{pathToFileURL}=require('node:url');
const req=process.env.GTWIND_NODE_PACKAGES?createRequire(path.join(process.env.GTWIND_NODE_PACKAGES,'..','package.json')):require;
const {chromium}=req('playwright');
const root=path.resolve(__dirname,'..'),cfg=JSON.parse(fs.readFileSync(path.join(root,'data/control-niebla-q1.json'))),out=path.join(root,cfg.salida);
(async()=>{
 const browser=await chromium.launch({headless:true,executablePath:process.env.GTWIND_CHROME||'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'});
 const errors=[],requests=[];
 try{
  const page=await browser.newPage();page.on('pageerror',e=>errors.push(e.message));
  page.on('request',r=>{if(/^https?:/.test(r.url()))requests.push(r.url());});
  await page.goto(pathToFileURL(path.join(out,'visor-control-niebla.html')).href);
  for(const width of [320,390,768,1360]){
   await page.setViewportSize({width,height:1000});
   assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),`overflow ${width}`);
  }
  const initial=await page.locator('#groveV').textContent();
  await page.selectOption('#voltage','5');assert.notEqual(await page.locator('#groveV').textContent(),initial);
  const route=await page.locator('#wire').textContent();await page.selectOption('#reserve','0');
  assert.notEqual(await page.locator('#wire').textContent(),route);
  await page.selectOption('#temp','20');await page.selectOption('#switch','tipico_25c');
  const start=await page.locator('#flow').innerHTML();await page.selectOption('#pressure','12');
  assert.notEqual(await page.locator('#flow').innerHTML(),start);
  const target=await page.locator('#target').textContent();await page.selectOption('#losses','K8');
  assert.notEqual(await page.locator('#target').textContent(),target);
  await page.selectOption('#pressure','0');assert.equal(await page.locator('#ratio').textContent(),'Sin flujo');
  assert.match(await page.locator('#total').textContent(),/^0,000/);
  assert.equal(await page.locator('#faults tr').count(),5);
  for(const href of await page.locator('a[href]').evaluateAll(nodes=>nodes.map(n=>n.getAttribute('href')))){
   assert.ok(fs.existsSync(path.resolve(out,href)),href);
  }
  await page.selectOption('#losses','K2');await page.selectOption('#pressure','6');
  await page.selectOption('#voltage','4.87');await page.selectOption('#reserve','25');
  await page.selectOption('#temp','60');await page.selectOption('#switch','max_ficha');
  await page.screenshot({path:path.join(out,'vista-control-niebla.png'),fullPage:true});
  assert.deepEqual(errors,[]);assert.deepEqual(requests,[]);
  const report={revision:'C3-Q1',resultado:'superado',anchos:[320,390,768,1360],
    escenarios_interactivos:true,presion_cero_verificada:true,errores:errors,solicitudes_red:requests};
  fs.writeFileSync(path.join(out,'verificacion-visor.json'),JSON.stringify(report,null,2)+'\n');
  console.log(JSON.stringify(report));
 }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
