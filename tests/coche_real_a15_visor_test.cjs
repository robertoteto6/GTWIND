const assert=require('node:assert/strict');const path=require('node:path');const os=require('node:os');const {pathToFileURL}=require('node:url');
let playwright;try{playwright=require('playwright')}catch{playwright=require(path.join(process.env.GTWIND_NODE_PACKAGES||path.join(os.homedir(),'.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules'),'playwright'))}
(async()=>{const browser=await playwright.chromium.launch({executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless:true});try{
  for(const colorScheme of ['light','dark']){
    const page=await browser.newPage({colorScheme,viewport:{width:1280,height:900}});const errors=[];const network=[];
    page.on('pageerror',e=>errors.push(e.message));page.on('console',m=>{if(m.type()==='error')errors.push(m.text())});page.on('request',r=>{if(/^https?:/.test(r.url()))network.push(r.url())});
    await page.goto(pathToFileURL(path.resolve(process.argv[2])).href);
    assert.equal(await page.title(),'A15 · Coche real sobre E1S1');
    assert.match(await page.locator('#status').textContent(),/aprobado|fallido|pendiente/);
    const approved=await page.evaluate(()=>window.A15.resultado==='aprobado');
    if(approved){
      assert.equal(await page.locator('#failed').isVisible(),false);
      const variants=await page.evaluate(()=>window.A15.comparacion.variantes.map(v=>v.id));
      assert.deepEqual(variants,['M12S','M12R','CELDAS','CELDAR']);
      const pairs=await page.evaluate(()=>Object.keys(window.A15.comparacion.parejas));
      assert.deepEqual(pairs,['M12','CELDA']);
      assert.equal(await page.locator('#pairs tbody tr').count(),pairs.length);
      assert.equal(await page.locator('#published tbody tr').count(),await page.evaluate(()=>window.A15.publicado.length));
      assert.match(await page.locator('#order').textContent(),/El orden (se mantiene|cambia)\./);
      // The changed-class count of the table is the one of the payload, outlet by outlet.
      for(const support of pairs){const p=await page.evaluate(s=>window.A15.comparacion.parejas[s],support);
        assert.equal(p.salidas.filter(o=>o.cambia_de_clase).length,p.cambian_de_clase);assert.equal(p.salidas.length,p.puntos);}
      assert.equal(await page.locator('#table tbody tr').count(),variants.length);
      assert.equal(await page.locator('#changes li').count(),variants.length);
      assert.equal(await page.locator('#legend .key').count(),8);
      // The tables repeat every drawn outlet: no figure is gated behind the drawing.
      const shown=await page.locator('#table tbody tr').first().textContent();
      const occupied=await page.evaluate(()=>window.A15.comparacion.variantes[0].seccion_ocupada_en_nacimiento);
      assert.ok(shown.includes((occupied*100).toLocaleString('es-ES',{maximumFractionDigits:0})+' %'),'Sección ocupada del control ausente de la tabla');
      for(const id of variants)for(const kind of ['todas','activa','sonda']){
        await page.selectOption('#variant',id);await page.selectOption('#kind',kind);
        const expected=await page.evaluate(([id,kind])=>window.A15.trazas[id].filter(t=>kind==='todas'?t.tipo!=='sonda':t.tipo===kind).length,[id,kind]);
        assert.ok(expected>0,'Sin puntos que dibujar: '+id+' '+kind);
        for(const view of ['side','top']){
          assert.equal(await page.locator('#'+view+' path.trace').count(),expected,'Trazas sin dibujar: '+id+' '+kind+' '+view);
          assert.equal(await page.locator('#'+view+' polygon.car').count(),1);assert.equal(await page.locator('#'+view+' polygon.other').count(),1);
          const car=await page.evaluate(id=>window.A15.coche_de[id],id);
          assert.equal(await page.locator('#'+view+' polygon.car').getAttribute('points'),await page.evaluate(([car,view])=>window.A15.siluetas[car][view==='side'?'perfil':'planta'].map(p=>p[0]*2.5+','+(view==='side'?(210-p[1])*2.5:p[1]*2.5)).join(' '),[car,view]),'Silueta de otro coche: '+id);
          assert.equal(await page.locator('#'+view+' path.ghost').count(),expected,'Trazas del otro coche sin dibujar: '+id);}
        assert.equal(await page.locator('#outlets tbody tr').count(),await page.evaluate(id=>window.A15.trazas[id].length,id));
        assert.ok((await page.locator('#outlets-title').textContent()).endsWith(id));
        assert.equal(await page.locator('#side .support').count(),await page.evaluate(id=>window.A15.dibujo[id].soportes.length,id),'Soportes sin dibujar: '+id);}
      assert.ok(await page.evaluate(()=>window.A15.dibujo.M12R.soportes.length===3&&window.A15.dibujo.CELDAR.soportes.length===0&&window.A15.coche_de.M12R==='MALLA'&&window.A15.coche_de.M12S==='SUPUESTO'));
      // Every drawn path stays inside the 400 × 240 × 210 mm exterior.
      const inside=await page.evaluate(()=>Object.values(window.A15.trazas).flat().every(t=>t.camino_mm.every(p=>p[0]>=-1&&p[0]<=401&&p[1]>=0&&p[1]<=240&&p[2]>=0&&p[2]<=210)));
      assert.ok(inside,'Recorrido fuera del exterior');
    }else{
      assert.equal(await page.locator('#results').isVisible(),false);assert.equal(await page.locator('#failed').isVisible(),true);
      assert.ok((await page.locator('#error').textContent()).length>0);}
    assert.equal(errors.length,0,errors.join('\n'));assert.equal(network.length,0,'El visor debe funcionar sin red');
    await page.setViewportSize({width:390,height:844});
    assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth+1),'Desborde horizontal en móvil');
    await page.close();}
  console.log('Visor A15: estado, perfil y planta con los dos coches, soportes, tablas, modos claro/oscuro, móvil y funcionamiento local comprobados.');
}finally{await browser.close()}})().catch(e=>{console.error(e);process.exit(1)});
