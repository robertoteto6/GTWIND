'use strict';
const assert=require('node:assert/strict');const fs=require('node:fs');const path=require('node:path');
const {createRequire}=require('node:module');const {pathToFileURL}=require('node:url');
const req=process.env.GTWIND_NODE_PACKAGES?createRequire(path.join(process.env.GTWIND_NODE_PACKAGES,'..','package.json')):require;
const {chromium}=req('playwright');const root=path.resolve(__dirname,'..');
const cfg=JSON.parse(fs.readFileSync(path.join(root,process.argv[2]||'data/c3-minimal.json')));
const expected=cfg.revision==='C3-M8'?{pieces:79,screws:138,nuts:138,frames:0}:cfg.revision==='C3-M7'?{pieces:73,screws:126,nuts:126,frames:0}:cfg.revision==='C3-M6'?{pieces:64,screws:113,nuts:113,frames:0}:cfg.revision==='C3-M5'?{pieces:65,screws:97,nuts:97,frames:0}:cfg.revision==='C3-M4'?{pieces:65,screws:78,nuts:78,frames:0}:{pieces:69,screws:58,nuts:58,frames:0};
const out=path.join(root,cfg.salida);const errors=[],network=[];
(async()=>{
 const browser=await chromium.launch({headless:true,...(process.env.GTWIND_CHROME?{executablePath:process.env.GTWIND_CHROME}:{})});
 try{
  const p=await browser.newPage({viewport:{width:1360,height:1000}});
  p.on('pageerror',e=>errors.push(e.message));p.on('request',r=>{if(/^https?:/.test(r.url()))network.push(r.url());});
  await p.goto(pathToFileURL(path.join(out,'visor-vitrina.html')).href);
  await p.waitForFunction(()=>document.querySelector('#status').textContent.startsWith('Arrastra'));
  assert.match(await p.locator('h1').textContent(),new RegExp('sin marcos '+cfg.revision));
  const counts=await p.evaluate(()=>({pieces:geometry.filter(x=>!x.name.startsWith('ref_')).length,
    screws:geometry.filter(x=>x.name.startsWith('ref_fijacion_')&&x.name.endsWith('_tornillo')).length,
    nuts:geometry.filter(x=>x.name.startsWith('ref_fijacion_')&&x.name.endsWith('_tuerca')).length,
    frames:geometry.filter(x=>/^(marco_lateral_|brida_techo_)/.test(x.name)).length}));
  assert.deepEqual(counts,expected);
  assert.equal(await p.locator('#reservation').isChecked(),false);
  const read=()=>p.evaluate(()=>{
    const c=document.querySelector('canvas'),g=c.getContext('webgl');window.dispatchEvent(new Event('resize'));
    const a=new Uint8Array(c.width*c.height*4);g.readPixels(0,0,c.width,c.height,g.RGBA,g.UNSIGNED_BYTE,a);
    let hash=2166136261,dark=0;for(let i=0;i<a.length;i+=4){hash=Math.imul(hash^a[i],16777619);hash=Math.imul(hash^a[i+1],16777619);
      if(a[i]<150&&a[i+1]<150&&a[i+2]<150)dark++;}return {hash:hash>>>0,dark:dark/(a.length/4)};});
  const initial=await read();assert.ok(initial.dark>.02);
  await p.screenshot({path:path.join(out,'visor-preview.png')});
  await p.locator('canvas').screenshot({path:path.join(out,'vista-minimal.png')});
  await p.locator('#lift').check();const raised=await read();assert.notEqual(raised.hash,initial.hash);
  await p.screenshot({path:path.join(out,'visor-cubierta-preview.png')});
  await p.locator('canvas').screenshot({path:path.join(out,'vista-cubierta-levantada.png')});
  await p.locator('#lift').uncheck();assert.equal((await read()).hash,initial.hash);
  await p.locator('#reservation').check();assert.notEqual((await read()).hash,initial.hash);
  await p.locator('#reservation').uncheck();assert.equal((await read()).hash,initial.hash);
  await p.locator('#mode').selectOption('upper');assert.match(await p.locator('#status').textContent(),/Apoyo enterrado/);
  await p.locator('#mode').selectOption('inside');assert.match(await p.locator('#status').textContent(),/Apoyos ocultos/);
  await p.screenshot({path:path.join(out,'visor-interior-preview.png')});
  if(['C3-M5','C3-M6','C3-M7','C3-M8'].includes(cfg.revision)){
    await p.locator('#mode').selectOption('services');assert.match(await p.locator('#status').textContent(),/cables y tubos/);
    const servicePixels=await read();assert.notEqual(servicePixels.hash,initial.hash);assert.ok(servicePixels.dark>.01);
    await p.screenshot({path:path.join(out,'visor-servicios-preview.png')});
    await p.locator('canvas').screenshot({path:path.join(out,'vista-servicios.png')});
  }
  if(['C3-M6','C3-M7','C3-M8'].includes(cfg.revision)){
    await p.locator('#mode').selectOption('modules');assert.match(await p.locator('#status').textContent(),/anclajes en la base/);
    const closed=await read();assert.notEqual(closed.hash,initial.hash);assert.ok(closed.dark>.01);
    await p.locator('#moduleCaps').uncheck();const opened=await read();assert.notEqual(opened.hash,closed.hash);
    await p.screenshot({path:path.join(out,'visor-modulos-preview.png')});
    await p.locator('canvas').screenshot({path:path.join(out,'vista-modulos.png')});
    await p.locator('#moduleCaps').check();assert.equal((await read()).hash,closed.hash);
  }
  if(['C3-M7','C3-M8'].includes(cfg.revision)){
    await p.locator('#mode').selectOption('retention');assert.match(await p.locator('#status').textContent(),/retenedores de bordes/);
    const attached=await read();assert.notEqual(attached.hash,initial.hash);assert.ok(attached.dark>.01);
    assert.equal(await p.evaluate(()=>geometry.filter(x=>/^(retenedor_led_|tapa_guia_)/.test(x.name)).length),9);
    await p.screenshot({path:path.join(out,'visor-retencion-preview.png')});
    await p.locator('canvas').screenshot({path:path.join(out,'vista-retencion.png')});
    await p.locator('#retentionCaps').uncheck();const open=await read();assert.notEqual(open.hash,attached.hash);
    await p.locator('canvas').screenshot({path:path.join(out,'vista-retencion-abierta.png')});
    await p.locator('#retentionCaps').check();assert.equal((await read()).hash,attached.hash);
  }
  if(cfg.revision==='C3-M8'){
    await p.locator('#mode').selectOption('organisation');assert.match(await p.locator('#status').textContent(),/tres peines/);
    const closed=await read();assert.ok(closed.dark>.01);
    assert.equal(await p.evaluate(()=>geometry.filter(x=>/^(peine_|tapa_peine_)/.test(x.name)).length),6);
    assert.equal(await p.evaluate(()=>geometry.filter(x=>x.name.startsWith('ref_organizacion_')).length),13);
    await p.screenshot({path:path.join(out,'visor-organizacion-preview.png')});
    await p.locator('canvas').screenshot({path:path.join(out,'vista-organizacion.png')});
    await p.locator('#combCaps').uncheck();assert.notEqual((await read()).hash,closed.hash);
    await p.locator('canvas').screenshot({path:path.join(out,'vista-peines-abiertos.png')});
    await p.locator('#combCaps').check();assert.equal((await read()).hash,closed.hash);
    assert.equal(await p.locator('a[href="organizacion-interior.svg"]').count(),1);
    const plan=await browser.newPage({viewport:{width:900,height:650}});
    await plan.goto(pathToFileURL(path.join(out,'organizacion-interior.svg')).href);
    assert.match(await plan.locator('svg').textContent(),/Conectores, arnés/);
    assert.equal(await plan.locator('text').filter({hasText:/^C-[FR][1-4]$/}).count(),8);
    assert.equal(await plan.locator('text').filter({hasText:/^T[1-5]$/}).count(),5);
    await plan.screenshot({path:path.join(out,'plano-organizacion-preview.png')});await plan.close();
  }
  await p.locator('#mode').selectOption('structure');await p.locator('#glass').uncheck();await p.locator('#reset').click();
  for(const width of [390,768,1360]){await p.setViewportSize({width,height:844});assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth),width);}
  assert.deepEqual(errors,[]);assert.deepEqual(network,[]);
  const report={revision:cfg.revision,errores_navegador:errors,piezas_y_herrajes:counts,fraccion_pixels_geometria:initial.dark,
    cambios_reales_webgl_cubierta_y_reserva:true,restauracion_imagen_comprobada:true,
    tapas_interiores_interactivas_comprobadas:['C3-M6','C3-M7','C3-M8'].includes(cfg.revision),
    sujeciones_interactivas_comprobadas:['C3-M7','C3-M8'].includes(cfg.revision),
    peines_interactivos_comprobados:cfg.revision==='C3-M8',plano_organizacion_comprobado:cfg.revision==='C3-M8',
    modos_comprobados:cfg.revision==='C3-M8'?['all','upper','inside','services','modules','retention','organisation','structure']:cfg.revision==='C3-M7'?['all','upper','inside','services','modules','retention','structure']:cfg.revision==='C3-M6'?['all','upper','inside','services','modules','structure']:cfg.revision==='C3-M5'?['all','upper','inside','services','structure']:['all','upper','inside','structure'],sin_desbordamiento_px:[390,768,1360],solicitudes_red:network,ensayos_fisicos:0};
  fs.writeFileSync(path.join(out,'verificacion-visor.json'),JSON.stringify(report,null,2)+'\n');console.log(JSON.stringify(report));
 }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
