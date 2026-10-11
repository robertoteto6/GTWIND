const assert=require('node:assert/strict');const path=require('node:path');const os=require('node:os');const {pathToFileURL}=require('node:url');
let playwright;try{playwright=require('playwright')}catch{playwright=require(path.join(process.env.GTWIND_NODE_PACKAGES||path.join(os.homedir(),'.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules'),'playwright'))}
(async()=>{const browser=await playwright.chromium.launch({executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless:true});try{
  for(const colorScheme of ['light','dark']){
    const page=await browser.newPage({colorScheme,viewport:{width:1280,height:900}});const errors=[];const network=[];
    page.on('pageerror',e=>errors.push(e.message));page.on('console',m=>{if(m.type()==='error')errors.push(m.text())});page.on('request',r=>{if(/^https?:/.test(r.url()))network.push(r.url())});
    await page.goto(pathToFileURL(path.resolve(process.argv[2])).href);
    assert.equal(await page.title(),'A13 · Revisión del circuito de aire');
    assert.match(await page.locator('#status').textContent(),/aprobado|fallido|pendiente/);
    const approved=await page.evaluate(()=>window.A13.resultado==='aprobado');
    if(approved){
      assert.equal(await page.locator('#failed').isVisible(),false);
      const variants=await page.evaluate(()=>window.A13.comparacion.variantes.map(v=>v.id));
      assert.deepEqual(variants,['REF','E1','S1','E1S1']);
      for(const id of ['chart-pressure','chart-backflow','chart-lower'])assert.equal(await page.locator('#'+id+' path.bar').count(),variants.length);
      assert.equal(await page.locator('#chart-path path[fill="none"]').count(),variants.length);
      assert.equal(await page.locator('#legend .key').count(),variants.length);
      assert.equal(await page.locator('#table tbody tr').count(),variants.length);
      assert.equal(await page.locator('#areas tbody tr').count(),variants.length);
      assert.equal(await page.locator('#changes li').count(),variants.length-1);
      // The table repeats every plotted value: charts never gate a number behind hover.
      const shown=await page.locator('#table tbody tr').first().textContent();
      const reference=await page.evaluate(()=>window.A13.comparacion.variantes[0].presion_necesaria_pa);
      assert.ok(shown.includes(Number(reference.toPrecision(3)).toLocaleString('es-ES')),'Presión de control ausente de la tabla');
      const inked=id=>page.evaluate(id=>{const c=document.getElementById(id);const d=c.getContext('2d').getImageData(0,0,c.width,c.height).data;let n=0;for(let i=3;i<d.length;i+=4)if(d[i])n++;return n},id);
      for(const option of await page.locator('#variant option').evaluateAll(o=>o.map(x=>x.value)))for(const plane of ['medio','lateral']){
        await page.selectOption('#variant',option);await page.selectOption('#plane',plane);
        assert.ok(await inked('field-ref')>2000&&await inked('field-var')>2000,'Corte sin dibujar: '+option+' '+plane);
        assert.ok((await page.locator('#title-var').textContent()).startsWith(option));}
      await page.locator('#chart-pressure path.bar').first().hover();assert.equal(await page.locator('#tip').isVisible(),true);
      assert.match(await page.locator('#tip').textContent(),/Pa/);
      await page.locator('#chart-path rect.hit').focus();await page.keyboard.press('ArrowRight');
      assert.equal(await page.locator('#tip .row').count(),variants.length);
    }else{
      assert.equal(await page.locator('#results').isVisible(),false);assert.equal(await page.locator('#failed').isVisible(),true);
      assert.ok((await page.locator('#error').textContent()).length>0);}
    assert.equal(errors.length,0,errors.join('\n'));assert.equal(network.length,0,'El visor debe funcionar sin red');
    await page.setViewportSize({width:390,height:844});
    assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth+1),'Desborde horizontal en móvil');
    await page.close();}
  console.log('Visor A13: estado, gráficos, cortes, tabla, teclado, modos claro/oscuro, móvil y funcionamiento local comprobados.');
}finally{await browser.close()}})().catch(e=>{console.error(e);process.exit(1)});
