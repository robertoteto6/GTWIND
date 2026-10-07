'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const {createRequire}=require('node:module'),{pathToFileURL}=require('node:url');
const req=process.env.GTWIND_NODE_PACKAGES?createRequire(path.join(process.env.GTWIND_NODE_PACKAGES,'..','package.json')):require;
const {chromium}=req('playwright');
const root=path.resolve(__dirname,'..'),cfg=JSON.parse(fs.readFileSync(path.join(root,'data/c3-recorridos.json')));
const out=path.join(root,cfg.salida);
(async()=>{
 const browser=await chromium.launch({headless:true,...(process.env.GTWIND_CHROME?{executablePath:process.env.GTWIND_CHROME}:{})});
 const errors=[],network=[];
 try{
  const page=await browser.newPage({viewport:{width:1360,height:1150}});
  page.on('pageerror',e=>errors.push(e.message));page.on('request',r=>{if(/^https?:/.test(r.url()))network.push(r.url());});
  await page.goto(pathToFileURL(path.join(out,'visor-recorridos.html')).href);
  await page.waitForFunction(()=>document.querySelector('#details table'));
  const read=()=>page.evaluate(()=>{
   window.dispatchEvent(new Event('resize'));const c=document.querySelector('canvas'),g=c.getContext('webgl');
   const a=new Uint8Array(c.width*c.height*4);g.readPixels(0,0,c.width,c.height,g.RGBA,g.UNSIGNED_BYTE,a);
   let hash=2166136261,red=0,green=0;
   for(let i=0;i<a.length;i+=4){hash=Math.imul(hash^a[i],16777619);hash=Math.imul(hash^a[i+1],16777619);
    if(a[i]>a[i+1]*1.5&&a[i]>a[i+2]*1.5)red++;
    if(a[i+1]>a[i]*1.5&&a[i+1]>a[i+2]*1.2)green++;}
   return {hash:hash>>>0,red,green};
  });
  assert.match(await page.locator('h1').textContent(),/C3-R1 sobre M8/);
  assert.equal(await page.locator('#details tbody tr').count(),9);
  const initial=await read();assert.ok(initial.red>40&&initial.green>40);
  await page.screenshot({path:path.join(out,'visor-preview.png')});
  for(const r of cfg.rutas){
   await page.locator('#route').selectOption(r.id);
   assert.equal(await page.locator('#details tbody tr').count(),1);
   const row=await page.locator('#details tbody tr').textContent();
   assert.ok(row.startsWith(r.id));assert.match(row,r.tipo==='cable'?/Libre nominal/:/Interferencias/);
   assert.notEqual((await read()).hash,initial.hash);
  }
  await page.locator('#route').selectOption('LED-1-1');
  await page.screenshot({path:path.join(out,'visor-luz-preview.png')});
  await page.locator('#route').selectOption('T2');
  await page.screenshot({path:path.join(out,'visor-tubo-preview.png')});
  await page.locator('#route').selectOption('all');assert.equal((await read()).hash,initial.hash);
  await page.locator('#glass').check();assert.notEqual((await read()).hash,initial.hash);
  await page.locator('#glass').uncheck();
  await page.locator('#mode').selectOption('structure');assert.notEqual((await read()).hash,initial.hash);
  await page.locator('#mode').selectOption('routes');
  const canvas=page.locator('canvas');await canvas.hover();await page.mouse.wheel(0,-180);
  assert.notEqual((await read()).hash,initial.hash);
  await page.locator('#reset').click();assert.equal((await read()).hash,initial.hash);
  const widths=[];
  for(const width of [390,768,1360]){
   await page.setViewportSize({width,height:1150});
   assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
   const px=await read();assert.ok(px.red>20&&px.green>20);widths.push(width);
   if(width===390)await page.screenshot({path:path.join(out,'visor-movil-preview.png')});
  }
  assert.deepEqual(errors,[]);assert.deepEqual(network,[]);
  const report={revision:cfg.revision,rutas:9,seleccion_y_colores_verificados:true,
   webgl_verificado:true,controles_verificados:true,anchos:widths,errores:errors,solicitudes_red:network};
  fs.writeFileSync(path.join(out,'verificacion-visor.json'),JSON.stringify(report,null,2)+'\n');console.log(JSON.stringify(report));
 }finally{await browser.close();}
})().catch(error=>{console.error(error);process.exitCode=1;});
