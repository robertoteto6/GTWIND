const assert=require('node:assert/strict');const path=require('node:path');const os=require('node:os');const {pathToFileURL}=require('node:url');
let playwright;try{playwright=require('playwright')}catch{playwright=require(path.join(process.env.GTWIND_NODE_PACKAGES||path.join(os.homedir(),'.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules'),'playwright'))}
(async()=>{const browser=await playwright.chromium.launch({executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless:true});try{
  for(const colorScheme of ['light','dark']){
    const page=await browser.newPage({colorScheme,viewport:{width:1280,height:900}});const errors=[];const network=[];
    page.on('pageerror',e=>errors.push(e.message));page.on('console',m=>{if(m.type()==='error')errors.push(m.text())});page.on('request',r=>{if(/^https?:/.test(r.url()))network.push(r.url())});
    await page.goto(pathToFileURL(path.resolve(process.argv[2])).href);
    assert.equal(await page.title(),'A14 · Peine de trazas');
    assert.match(await page.locator('#status').textContent(),/aprobado|fallido|pendiente/);
    const approved=await page.evaluate(()=>window.A14.resultado==='aprobado');
    if(approved){
      assert.equal(await page.locator('#failed').isVisible(),false);
      const variants=await page.evaluate(()=>window.A14.comparacion.variantes.map(v=>v.id));
      assert.deepEqual(variants,['M12','FINO','PANAL','CELDA']);
      assert.equal(await page.locator('#table tbody tr').count(),variants.length);
      assert.equal(await page.locator('#changes li').count(),variants.length);
      assert.equal(await page.locator('#legend .key').count(),8);
      // The tables repeat every drawn outlet: no figure is gated behind the drawing.
      const shown=await page.locator('#table tbody tr').first().textContent();
      const occupied=await page.evaluate(()=>window.A14.comparacion.variantes[0].seccion_ocupada_en_nacimiento);
      assert.ok(shown.includes((occupied*100).toLocaleString('es-ES',{maximumFractionDigits:0})+' %'),'Sección ocupada del control ausente de la tabla');
      for(const id of variants)for(const kind of ['todas','activa','sonda']){
        await page.selectOption('#variant',id);await page.selectOption('#kind',kind);
        const expected=await page.evaluate(([id,kind])=>window.A14.trazas[id].filter(t=>kind==='todas'?t.tipo!=='sonda':t.tipo===kind).length,[id,kind]);
        assert.ok(expected>0,'Sin puntos que dibujar: '+id+' '+kind);
        for(const view of ['side','top']){
          assert.equal(await page.locator('#'+view+' path.trace').count(),expected,'Trazas sin dibujar: '+id+' '+kind+' '+view);
          assert.equal(await page.locator('#'+view+' polygon').first().isVisible(),true);}
        assert.equal(await page.locator('#outlets tbody tr').count(),await page.evaluate(id=>window.A14.trazas[id].length,id));
        assert.ok((await page.locator('#outlets-title').textContent()).endsWith(id));
        assert.equal(await page.locator('#side .support').count(),await page.evaluate(id=>window.A14.dibujo[id].soportes.length,id),'Soportes sin dibujar: '+id);}
      assert.ok(await page.evaluate(()=>window.A14.dibujo.M12.soportes.length===3&&window.A14.dibujo.CELDA.soportes.length===0));
      // Every drawn path stays inside the 400 × 240 × 210 mm exterior.
      const inside=await page.evaluate(()=>Object.values(window.A14.trazas).flat().every(t=>t.camino_mm.every(p=>p[0]>=-1&&p[0]<=401&&p[1]>=0&&p[1]<=240&&p[2]>=0&&p[2]<=210)));
      assert.ok(inside,'Recorrido fuera del exterior');
    }else{
      assert.equal(await page.locator('#results').isVisible(),false);assert.equal(await page.locator('#failed').isVisible(),true);
      assert.ok((await page.locator('#error').textContent()).length>0);}
    assert.equal(errors.length,0,errors.join('\n'));assert.equal(network.length,0,'El visor debe funcionar sin red');
    await page.setViewportSize({width:390,height:844});
    assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth+1),'Desborde horizontal en móvil');
    await page.close();}
  console.log('Visor A14: estado, perfil y planta, soportes, tablas, modos claro/oscuro, móvil y funcionamiento local comprobados.');
}finally{await browser.close()}})().catch(e=>{console.error(e);process.exit(1)});
