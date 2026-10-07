'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),{pathToFileURL}=require('node:url'),{createRequire}=require('node:module');
const req=process.env.GTWIND_NODE_PACKAGES?createRequire(path.join(process.env.GTWIND_NODE_PACKAGES,'..','package.json')):require,{chromium}=req('playwright');
const root=path.resolve(__dirname,'..'),output=path.join(root,'outputs/simulacion-humo-a6-20261004');
(async()=>{const browser=await chromium.launch({headless:true,executablePath:process.env.GTWIND_CHROME||'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'});try{
  const page=await browser.newPage({viewport:{width:1440,height:1200},acceptDownloads:true}),errors=[],network=[];page.on('pageerror',e=>errors.push(e.message));page.on('request',r=>{if(/^https?:/.test(r.url()))network.push(r.url())});
  await page.goto(pathToFileURL(path.join(output,'simulador-humo.html')).href);await page.waitForFunction(()=>GTWIND_LIBRARY?.persistent);
  const state=()=>page.evaluate(()=>({phase:GTWIND_SMOKE.phase,inspection:GTWIND_SMOKE.inspection,metrics:GTWIND_SMOKE.metrics}));
  await page.locator('#result-file').setInputFiles(path.join(output,'ejemplo-resultado-calculado.json'));await page.waitForFunction(()=>GTWIND_SMOKE.phase==='done');
  const original=await page.evaluate(()=>GTWIND_SMOKE.result());assert.ok((await state()).inspection.visibleCounts.salida>0);
  await page.selectOption('#trace-filter','salida');let inspected=(await state()).inspection;assert.equal(inspected.visibleTrajectories,original.diagnostico.particles.exited);assert.equal(inspected.visibleCounts.activa,0);
  await page.locator('#show-completed').uncheck();assert.equal((await state()).inspection.visibleTrajectories,0);await page.locator('#show-completed').check();
  await page.selectOption('#trace-filter','all');
  for(const [view,axis] of [['side',1],['top',2],['front',0]]){
    await page.locator(`[data-view=${view}]`).click();inspected=(await state()).inspection;assert.equal(inspected.cut.axis,axis);assert.equal(inspected.band.axis,axis);
    await page.locator('#slice-position').fill('0');assert.equal((await state()).inspection.cut.index,0);assert.equal((await state()).metrics.time,original.diagnostico.time);
    await page.locator('#slice-nozzle').click();assert.equal((await state()).inspection.cut.index,Math.floor(original.settings.nozzle[axis]/original.diagnostico.spacingMM[axis]));
    await page.locator('#slice-only').uncheck();assert.equal((await state()).inspection.band,null);assert.match(await page.locator('#caption').textContent(),/pueden estar fuera/);await page.locator('#slice-only').check();
    await page.selectOption('#slice-cells','3');assert.ok(Math.abs((await state()).inspection.band.halfWidth*2000-original.diagnostico.spacingMM[axis]*3)<1e-9);
  }
  await page.locator('[data-view=side]').click();await page.locator('#probe-x').fill('80');await page.locator('#probe-y').fill('104');await page.locator('#probe-z').fill('90');assert.ok((await state()).inspection.probe.value);assert.match(await page.locator('#probe-value').textContent(),/m\/s/);
  await page.locator('#probe-x').fill('150');await page.locator('#probe-z').fill('35');assert.equal((await state()).inspection.probe.value,null);assert.match(await page.locator('#probe-value').textContent(),/sólido/);
  await page.locator('#probe-x').fill('');assert.equal((await state()).inspection.probe.valid,false);await page.locator('#probe-x').fill('80');await page.locator('#probe-z').fill('90');
  await page.locator('#scene').click({position:{x:300,y:140}});assert.equal((await state()).inspection.probe.pointMM[1],Number((await state()).inspection.cut.centerMM.toFixed(3)));
  const event=page.waitForEvent('download');await page.locator('#download-inspection').click();const download=await event,report=JSON.parse(fs.readFileSync(await download.path(),'utf8'));await download.saveAs(path.join(output,'ejemplo-inspeccion-corte.json'));
  assert.equal(report.time,original.diagnostico.time);assert.equal(report.view,'side');assert.equal(report.validacion_fisica,false);assert.ok(report.recorridos_visibles.length>0);
  for(const trace of report.recorridos_visibles){for(const segment of trace.segments){assert.ok(segment.timeB<=report.time+1e-9);for(const p of [segment.a,segment.b])assert.ok(Math.abs(p[report.band.axis]-report.band.center)<=report.band.halfWidth+1e-10)}}
  assert.deepEqual(await page.evaluate(()=>GTWIND_SMOKE.result()),original);
  await page.selectOption('#trace-filter','salida');await page.selectOption('#field','pressure');await page.screenshot({path:path.join(output,'vista-corte-contactos.png'),fullPage:true});
  await page.locator('[data-view=front]').click();await page.screenshot({path:path.join(output,'vista-corte-frontal.png'),fullPage:true});
  for(const width of [360,390,768,1440]){await page.setViewportSize({width,height:1100});assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth),width);if(width===390)await page.screenshot({path:path.join(output,'vista-inspeccion-movil.png')})}
  // Real empty-chamber run verifies that future terminal events stay hidden during replay.
  await page.locator('#withCar').uncheck();await page.locator('#u').fill('.8');await page.locator('#v').fill('.8');await page.locator('#duration').fill('.65');await page.locator('#warmup').fill('.05');await page.selectOption('#nx','32');await page.locator('#run').click();await page.waitForFunction(()=>['done','error'].includes(GTWIND_SMOKE.phase),{},{timeout:60000});
  assert.equal((await state()).phase,'done');await page.locator('[data-view=iso]').click();assert.ok((await state()).inspection.visibleCounts.salida>0);const finalTime=(await state()).metrics.time;
  await page.locator('#timeline').fill('0');assert.equal((await state()).inspection.visibleCounts.salida,0);assert.ok((await state()).inspection.time<finalTime);
  const dl=page.waitForEvent('download');await page.locator('#download-inspection').click();const historic=JSON.parse(fs.readFileSync(await (await dl).path(),'utf8'));assert.equal(historic.time,(await state()).metrics.time);assert.ok(historic.time<finalTime);assert.equal(await page.evaluate(()=>GTWIND_SMOKE.result().diagnostico.time),finalTime);
  // Synthetic, explicitly labelled UI fixture exercises every terminal destination.
  const fixture=structuredClone(original);fixture.geometria={tipo:'Fixture sintético de aceptación; no representa un ensayo'};
  fixture.diagnostico.particles={emitted:4,active:1,depositedCar:1,depositedWall:1,exited:1};fixture.particulas_activas=[{id:1,pos:[.1,.104,.09],trail:[[.02,.104,.09]],trailTimes:[.1]}];
  fixture.trazas_finalizadas=[{id:2,event:'coche',trail:[[.02,.104,.09],[.1,.104,.07]],trailTimes:[.1,.4]},{id:3,event:'pared',trail:[[.02,.02,.02],[.02,0,.02]],trailTimes:[.1,.7]},{id:4,event:'salida',trail:[[.30,.104,.09],[.351,.104,.09]],trailTimes:[.1,1.2]}];
  await page.locator('#result-file').setInputFiles({name:'fixture-sintetico-no-ensayo.json',mimeType:'application/json',buffer:Buffer.from(JSON.stringify(fixture))});await page.waitForFunction(()=>GTWIND_SMOKE.metrics?.particles.emitted===4);
  for(const filter of ['activa','coche','pared','salida']){await page.selectOption('#trace-filter',filter);const s=(await state()).inspection;assert.equal(s.visibleTrajectories,1);assert.equal(s.visibleCounts[filter],1)}
  assert.deepEqual(errors,[]);assert.deepEqual(network,[]);const verification={revision:'A6-C3',recuperacion_resultados:true,cortes_tres_ejes:true,recorte_espacial:true,sonda_click_y_coordenadas:true,rechazo_sonda_solido:true,filtros_cuatro_destinos:true,eventos_futuros_ocultos:true,exportacion_instante_seleccionado:true,exportacion_calculo_final_intacta:true,anchos_sin_desbordamiento:[360,390,768,1440],errores_navegador:errors,sin_red:true,validacion_fisica:false};fs.writeFileSync(path.join(output,'verificacion-cortes-visor.json'),JSON.stringify(verification,null,2)+'\n');console.log(JSON.stringify(verification));
}finally{await browser.close()}})().catch(e=>{console.error(e);process.exitCode=1});
