'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const {createRequire}=require('node:module'),{pathToFileURL}=require('node:url');
const req=process.env.GTWIND_NODE_PACKAGES?createRequire(path.join(process.env.GTWIND_NODE_PACKAGES,'..','package.json')):require;
const {chromium}=req('playwright');
const root=path.resolve(__dirname,'..'),cfg=JSON.parse(fs.readFileSync(path.join(root,'data/c3-integracion.json')));
const out=path.join(root,cfg.salida);
(async()=>{
 const browser=await chromium.launch({headless:true,...(process.env.GTWIND_CHROME?{executablePath:process.env.GTWIND_CHROME}:{})});
 const errors=[],network=[];
 try{
  const page=await browser.newPage({viewport:{width:1360,height:1000}});
  page.on('pageerror',e=>errors.push(e.message));page.on('request',r=>{if(/^https?:/.test(r.url()))network.push(r.url());});
  await page.goto(pathToFileURL(path.join(out,'visor-vitrina.html')).href);
  await page.waitForFunction(()=>document.querySelector('#details table'),{},{timeout:10000});
  const pixels=()=>page.evaluate(()=>{
   window.dispatchEvent(new Event('resize'));const c=document.querySelector('canvas'),g=c.getContext('webgl');
   const a=new Uint8Array(c.width*c.height*4);g.readPixels(0,0,c.width,c.height,g.RGBA,g.UNSIGNED_BYTE,a);
   let hash=2166136261,colored=0;
   for(let i=0;i<a.length;i+=4){hash=Math.imul(hash^a[i],16777619);hash=Math.imul(hash^a[i+1],16777619);
    if(a[i+1]>a[i]*1.3&&a[i+2]>a[i]*1.3)colored++;}
   return {hash:hash>>>0,colored};
  });
  assert.match(await page.locator('h1').textContent(),/C3-M10/);
  assert.match(await page.locator('#details').textContent(),/T5/);
  const initial=await pixels();assert.ok(initial.colored>60);
  await page.screenshot({path:path.join(out,'visor-preview.png')});
  for(const id of ['caps','frame']){
   const element=page.locator('#'+id),state=await element.isChecked();
   await element.setChecked(!state);assert.notEqual((await pixels()).hash,initial.hash,id);
   await element.setChecked(state);assert.equal((await pixels()).hash,initial.hash,id);
  }
  await page.locator('#mode').selectOption('module');
  assert.notEqual((await pixels()).hash,initial.hash);await page.screenshot({path:path.join(out,'vista-distribuidor.png')});
  await page.locator('#caps').uncheck();await page.locator('#frame').uncheck();
  await page.screenshot({path:path.join(out,'vista-interior.png')});
  await page.locator('#caps').check();await page.locator('#frame').check();
  await page.locator('#mode').selectOption('routes');assert.equal((await pixels()).hash,initial.hash);
  await page.locator('#route').selectOption('T5');assert.equal(await page.locator('#details tbody tr').count(),1);
  assert.notEqual((await pixels()).hash,initial.hash);await page.locator('#route').selectOption('all');
  assert.equal((await pixels()).hash,initial.hash);
  for(const width of [390,768,1360]){
   await page.setViewportSize({width,height:1000});
   assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
   assert.ok((await pixels()).colored>20);
  }
  assert.deepEqual(errors,[]);assert.deepEqual(network,[]);
  const report={revision:cfg.revision,webgl_verificado:true,controles:2,vista_modulo:true,seleccion_ruta:true,anchos:[390,768,1360],errores:errors,solicitudes_red:network};
  fs.writeFileSync(path.join(out,'verificacion-visor.json'),JSON.stringify(report,null,2)+'\n');console.log(JSON.stringify(report));
 }finally{await browser.close();}
})().catch(error=>{console.error(error);process.exitCode=1;});
