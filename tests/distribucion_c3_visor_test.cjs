'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const {createRequire}=require('node:module'),{pathToFileURL}=require('node:url');
const req=process.env.GTWIND_NODE_PACKAGES?createRequire(path.join(process.env.GTWIND_NODE_PACKAGES,'..','package.json')):require;
const {chromium}=req('playwright');
const root=path.resolve(__dirname,'..'),cfg=JSON.parse(fs.readFileSync(path.join(root,'data/c3-distribucion.json')));
const out=path.join(root,cfg.salida);
(async()=>{
 const browser=await chromium.launch({headless:true,...(process.env.GTWIND_CHROME?{executablePath:process.env.GTWIND_CHROME}:{})});
 const errors=[],network=[];
 try{
  const page=await browser.newPage({viewport:{width:1360,height:1150}});
  page.on('pageerror',e=>errors.push(e.message));page.on('request',r=>{if(/^https?:/.test(r.url()))network.push(r.url());});
  await page.goto(pathToFileURL(path.join(out,'visor-vitrina.html')).href);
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
  assert.match(await page.locator('h1').textContent(),/C3-M9/);
  assert.equal(await page.locator('#details tbody tr').count(),10);
  const cat=JSON.parse(fs.readFileSync(path.join(out,'catalogo.json')));
  assert.equal(cat.piezas.length,79);assert.equal(cat.fijaciones.length,138);
  assert.equal(cfg.estetica.postes_laterales,0);assert.equal(cfg.estetica.bridas_visibles_techo,0);
  assert.ok(!(await page.locator('body').textContent()).includes('Piezas impresas M8'));
  const initial=await read();assert.ok(initial.green>40);
  await page.screenshot({path:path.join(out,'visor-preview.png')});
  for(const r of cfg.rutas){
   await page.locator('#route').selectOption(r.id);
   assert.equal(await page.locator('#details tbody tr').count(),1);
   const row=await page.locator('#details tbody tr').textContent();
   assert.ok(row.startsWith(r.id));assert.match(row,/Libre nominal/);
   assert.notEqual((await read()).hash,initial.hash);
  }
  await page.locator('#mode').selectOption('distributor');
  await page.locator('#route').selectOption('all');
  const closed=await read();
  await page.locator('#caps').uncheck();assert.notEqual((await read()).hash,closed.hash);
  await page.screenshot({path:path.join(out,'vista-distribuidor.png')});
  await page.locator('#caps').check();assert.equal((await read()).hash,closed.hash);
  await page.locator('#mode').selectOption('routes');
  await page.locator('#route').selectOption('T2');
  await page.screenshot({path:path.join(out,'vista-boquillas.png')});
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
   const px=await read();assert.ok(px.green>20);widths.push(width);
   if(width===390)await page.screenshot({path:path.join(out,'visor-movil-preview.png')});
  }
  assert.deepEqual(errors,[]);assert.deepEqual(network,[]);
  const report={revision:cfg.revision,rutas:10,seleccion_y_colores_verificados:true,
   webgl_verificado:true,controles_verificados:true,anchos:widths,errores:errors,solicitudes_red:network};
  fs.writeFileSync(path.join(out,'verificacion-visor.json'),JSON.stringify(report,null,2)+'\n');console.log(JSON.stringify(report));
 }finally{await browser.close();}
})().catch(error=>{console.error(error);process.exitCode=1;});
