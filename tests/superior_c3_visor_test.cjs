'use strict';
const assert=require('node:assert/strict');const fs=require('node:fs');const path=require('node:path');
const {createRequire}=require('node:module');const {pathToFileURL}=require('node:url');
const req=process.env.GTWIND_NODE_PACKAGES?createRequire(path.join(process.env.GTWIND_NODE_PACKAGES,'..','package.json')):require;
const {chromium}=req('playwright');const root=path.resolve(__dirname,'..');
const out=path.join(root,'outputs/c3-superior-20261004');const errors=[];
(async()=>{
 const b=await chromium.launch({headless:true,...(process.env.GTWIND_CHROME?{executablePath:process.env.GTWIND_CHROME}:{})});
 try{
  const p=await b.newPage({viewport:{width:1360,height:1000}});p.on('pageerror',e=>errors.push(e.message));
  await p.goto(pathToFileURL(path.join(out,'visor-vitrina.html')).href);
  await p.waitForFunction(()=>document.querySelector('#status').textContent.startsWith('Arrastra'));
  assert.match(await p.locator('h1').textContent(),/C3-M2/);
  const counts=await p.evaluate(()=>({pieces:geometry.filter(x=>!x.name.startsWith('ref_')).length,
    screws:geometry.filter(x=>x.name.startsWith('ref_fijacion_')&&x.name.endsWith('_tornillo')).length,
    nuts:geometry.filter(x=>x.name.startsWith('ref_fijacion_')&&x.name.endsWith('_tuerca')).length}));
  assert.deepEqual(counts,{pieces:77,screws:70,nuts:70});
  const pixels=await p.evaluate(()=>{const c=document.querySelector('canvas'),g=c.getContext('webgl');window.dispatchEvent(new Event('resize'));
    const a=new Uint8Array(c.width*c.height*4);g.readPixels(0,0,c.width,c.height,g.RGBA,g.UNSIGNED_BYTE,a);
    let dark=0;for(let i=0;i<a.length;i+=4)if(a[i]<150&&a[i+1]<150&&a[i+2]<150)dark++;return dark/(a.length/4);});
  assert.ok(pixels>.02);
  await p.screenshot({path:path.join(out,'visor-preview.png')});
  await p.locator('#mode').selectOption('inside');
  assert.match(await p.locator('#status').textContent(),/Puentes y herrajes/);
  await p.screenshot({path:path.join(out,'visor-interior-preview.png')});
  await p.locator('#mode').selectOption('upper');
  assert.match(await p.locator('#status').textContent(),/12 tornillos y 8 bridas/);
  const upper=await p.evaluate(()=>geometry.filter(o=>/^(marco_lateral_|brida_techo_|ref_fijacion_marco_|ref_fijacion_techo_)/.test(o.name)).length);
  assert.equal(upper,62);
  await p.screenshot({path:path.join(out,'visor-superior-preview.png')});
  await p.locator('#mode').selectOption('structure');await p.locator('#glass').uncheck();await p.locator('#reset').click();
  for(const width of [390,768,1360]){await p.setViewportSize({width,height:844});assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth),width);}
  assert.deepEqual(errors,[]);
  const report={revision:'C3-M2',errores_navegador:errors,piezas_y_herrajes:counts,fraccion_pixels_geometria:pixels,
    modos_comprobados:['all','inside','upper','structure'],sin_desbordamiento_px:[390,768,1360],ensayos_fisicos:0};
  fs.writeFileSync(path.join(out,'verificacion-visor.json'),JSON.stringify(report,null,2)+'\n');console.log(JSON.stringify(report));
 }finally{await b.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
