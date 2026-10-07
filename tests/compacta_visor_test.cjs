/* C3 acceptance: actual WebGL viewer and parity of all 34 aero conditions. */
'use strict';
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const {createRequire}=require('node:module');
const {pathToFileURL}=require('node:url');
const req=process.env.GTWIND_NODE_PACKAGES?createRequire(path.join(process.env.GTWIND_NODE_PACKAGES,'..','package.json')):require;
const {chromium}=req('playwright');
const root=path.resolve(__dirname,'..'),out=path.join(root,'outputs/c3-compacta-20261004');
const aero=JSON.parse(fs.readFileSync(path.join(out,'aerodinamica/analisis-aerodinamica.json')));
const errors=[];
const near=(a,b)=>assert.ok(Math.abs(a-b)<1e-7*Math.max(1,Math.abs(b)),`${a} versus ${b}`);
(async()=>{
  const browser=await chromium.launch({headless:true,...(process.env.GTWIND_CHROME?{executablePath:process.env.GTWIND_CHROME}:{})});
  try{
    const ctx=await browser.newContext({viewport:{width:1360,height:1000},acceptDownloads:true});
    const page=await ctx.newPage();page.on('pageerror',e=>errors.push(e.message));
    await page.goto(pathToFileURL(path.join(out,'visor-vitrina.html')).href);
    await page.waitForFunction(()=>document.querySelector('#status').textContent.startsWith('Arrastra'));
    assert.match(await page.locator('h1').textContent(),/C3-D1/);
    assert.match(await page.locator('main').textContent(),/400 × 240 × 210/);
    // Capture proves geometry reached WebGL; inspect pixels inside canvas.
    const pixels=await page.evaluate(()=>{
      const c=document.querySelector('canvas'),gl=c.getContext('webgl');
      // Resize dispatch renders immediately; readPixels within the same task.
      window.dispatchEvent(new Event('resize'));
      const p=new Uint8Array(c.width*c.height*4);gl.readPixels(0,0,c.width,c.height,gl.RGBA,gl.UNSIGNED_BYTE,p);
      let dark=0;for(let i=0;i<p.length;i+=4)if(p[i]<150&&p[i+1]<150&&p[i+2]<150)dark++;
      return {dark,total:p.length/4};
    });
    assert.ok(pixels.dark/pixels.total>.02,'visible 3D geometry');
    await page.screenshot({path:path.join(out,'visor-preview.png')});
    await page.locator('#mode').selectOption('inside');
    assert.match(await page.locator('#status').textContent(),/Interior/);
    await page.screenshot({path:path.join(out,'visor-interior-preview.png')});
    await page.locator('#mode').selectOption('structure');
    await page.locator('#glass').uncheck();await page.locator('#reset').click();
    for(const width of [390,768,1360]){
      await page.setViewportSize({width,height:844});
      assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth),width);
    }
    await page.setViewportSize({width:1360,height:1050});
    await page.goto(pathToFileURL(path.join(out,'aerodinamica/calculador-aerodinamica.html')).href);
    await page.waitForFunction(()=>window.GTWIND_AERO);
    const result=()=>page.evaluate(()=>window.GTWIND_AERO.results);
    const compare=async expected=>{
      const a=(await result()).resultados;
      near(a.caudal_camara_m3_h,expected.flujo.caudal_objetivo_m3_h);
      near(a.reynolds_coche,expected.flujo.reynolds_longitud);
      near(a.holguras_mm.antes,expected.geometria.holguras_mm.entrada);
      near(a.holguras_mm.despues,expected.geometria.holguras_mm.salida);
      near(a.holguras_mm.lado_izquierdo,expected.geometria.holguras_mm.lateral_izquierda);
      near(a.ocupacion_envolvente_con_base_pct,expected.geometria.ocupacion_envolvente_pct);
      near(a.distancia_boquilla_plano_frontal_mm,expected.flujo.distancia_boquilla_frente_envolvente_mm);
      assert.equal(a.fuerza_aerodinamica_n,null);
      assert.equal(a.supera_reserva_cad,expected.geometria.supera_reserva_cad);
    };
    await compare(aero.caso_base);
    assert.equal(await page.locator('#front-number').inputValue(),'30');
    assert.equal(await page.locator('#nozzlex-number').inputValue(),'20');
    assert.match(await page.locator('.status-line').textContent(),/350 × 208 × 110/);
    assert.match(await page.locator('#top-view').textContent(),/Guías x = 20/);
    assert.equal(await page.locator('#top-view').getAttribute('viewBox'),'0 0 430 266');
    const set=(id,v)=>page.locator('#'+id+'-number').fill(String(v));
    for(const c of aero.escenarios){
      await set('u',c.ajustes.velocidad_camara_m_s);
      await set('yaw',c.ajustes.yaw_grados);
      await set('v',c.ajustes.velocidad_salida_m_s);
      await compare(c);
    }
    for(const p of aero.preajustes){
      await page.locator('#reset').click();
      await page.locator(`[data-preset="${p.preajuste.id}"]`).click();
      await compare(p.analisis);
      assert.equal(await page.locator('#nozzlex-number').inputValue(),'20');
    }
    await page.locator('#reset').click();
    const event=page.waitForEvent('download');await page.locator('#download').click();
    const download=await event;
    const saved=JSON.parse(fs.readFileSync(await download.path(),'utf8'));
    assert.equal(saved.revision,'A2-C3');near(saved.resultados.caudal_camara_m3_h,24.7104);
    await page.reload();await page.waitForFunction(()=>window.GTWIND_AERO);await compare(aero.caso_base);
    await page.evaluate(()=>window.scrollTo(0,0));
    await page.screenshot({path:path.join(out,'aerodinamica/vista-calculador.png')});
    for(const width of [390,768,1360]){
      await page.setViewportSize({width,height:844});
      await page.evaluate(()=>window.scrollTo(0,0));
      assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth),width);
      if(width===390)await page.screenshot({path:path.join(out,'aerodinamica/vista-movil.png')});
    }
    assert.deepEqual(errors,[]);
    const report={revision:'C3-D1/A2-C3',errores_navegador:errors,webgl_geometria_visible:pixels,
      modos_3d_comprobados:['all','inside','structure'],sin_desbordamiento_px:[390,768,1360],
      escenarios_paridad_python:27,preajustes_paridad_python:7,
      punta_guia_mm:20,frente_coche_mm:30,exportacion_y_persistencia:true,ensayos_fisicos:0};
    fs.writeFileSync(path.join(out,'verificacion-visor.json'),JSON.stringify(report,null,2)+'\n');
    console.log(JSON.stringify(report));
  }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
