/* Browser acceptance: parity with the Python report and real UI actions.
 * Requires Playwright; no browser or package installation is performed.
 * GTWIND_NODE_PACKAGES may point to a supplied node_modules directory.
 * GTWIND_CHROME may point to an existing Chrome executable.
 */
'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { createRequire } = require('node:module');
const { pathToFileURL } = require('node:url');
const packageRequire = process.env.GTWIND_NODE_PACKAGES
  ? createRequire(path.join(process.env.GTWIND_NODE_PACKAGES, '..', 'package.json'))
  : require;
const { chromium } = packageRequire('playwright');
const root = path.resolve(__dirname, '..');
const output = process.env.GTWIND_AERO_OUTPUT || path.join(root, 'outputs', 'aerodinamica-20261004');
const report = JSON.parse(fs.readFileSync(path.join(output, 'analisis-aerodinamica.json')));
const errors = [];
const near = (actual, expected, name) => {
  assert.ok(Number.isFinite(actual), name + ': finite result');
  assert.ok(Math.abs(actual - expected) < 1e-8 * Math.max(1, Math.abs(expected)),
    `${name}: ${actual} versus ${expected}`);
};

(async () => {
  const browser = await chromium.launch({ headless: true,
    ...(process.env.GTWIND_CHROME ? { executablePath: process.env.GTWIND_CHROME } : {}) });
  try {
    const context = await browser.newContext({ viewport: { width: 1440, height: 1100 }, acceptDownloads: true });
    const page = await context.newPage();
    page.on('pageerror', e => errors.push(e.message));
    await page.goto(pathToFileURL(path.join(output, 'calculador-aerodinamica.html')).href);
    await page.waitForFunction(() => window.GTWIND_AERO);
    const result = () => page.evaluate(() => window.GTWIND_AERO.results);
    const set = (control, value) => page.locator('#' + control + '-number').fill(String(value));
    const compare = async expected => {
      const actual = (await result()).resultados;
      const mappings = {
        caudal_camara_m3_h: expected.flujo.caudal_objetivo_m3_h,
        reynolds_coche: expected.flujo.reynolds_longitud,
        presion_dinamica_pa: expected.flujo.presion_dinamica_pa,
        tiempo_longitud_nominal_s: expected.flujo.transito_longitud_ideal_s,
        caudal_una_boquilla_l_min: expected.chorro.caudal_ideal_l_min,
        relacion_velocidades: expected.chorro.relacion_velocidades,
        relacion_momento_local_igual_densidad: expected.chorro.relacion_momento_local,
        ocupacion_envolvente_con_base_pct: expected.geometria.ocupacion_envolvente_pct,
      };
      for (let i=0;i<3;i++) near(actual.velocidad_vectorial_salida_m_s[i], expected.chorro.velocidad_vectorial_salida_m_s[i], 'jet vector');
      near(actual.diferencia_vectorial_velocidad_m_s,expected.chorro.diferencia_vectorial_velocidad_m_s,'relative jet velocity');
      assert.equal(actual.apuntado.cruza_envolvente,expected.chorro.apuntado.cruza_envolvente);
      for(let i=0;i<3;i++) near(actual.apuntado.extremo_eje_local_mm[i],expected.chorro.apuntado.extremo_eje_local_mm[i],'ray endpoint');
      for (const [key, value] of Object.entries(mappings)) near(actual[key], value, key);
      for (let i = 0; i < 3; i++) near(actual.envolvente_girada_mm[i], expected.geometria.envolvente_rotada_mm[i], 'rotated dimension');
      near(actual.holguras_mm.antes, expected.geometria.holguras_mm.entrada, 'front clearance');
      near(actual.holguras_mm.despues, expected.geometria.holguras_mm.salida, 'rear clearance');
      assert.equal(actual.fuerza_aerodinamica_n, null);
      assert.equal(actual.supera_reserva_cad, expected.geometria.supera_reserva_cad);
    };
    await compare(report.caso_base);
    for (const candidate of report.escenarios) {
      await set('u', candidate.ajustes.velocidad_camara_m_s);
      await set('yaw', candidate.ajustes.yaw_grados);
      await set('v', candidate.ajustes.velocidad_salida_m_s);
      await compare(candidate);
    }
    for (const item of report.preajustes) {
      await page.locator('#reset').click();
      await page.locator('[data-preset="' + item.preajuste.id + '"]').click();
      await compare(item.analisis);
      assert.equal((await result()).configuracion.preajuste, item.preajuste.id);
    }
    for (const candidate of report.orientaciones_boquilla || []) {
      await page.locator('#reset').click();
      await set('jetyaw',candidate.ajustes.boquilla_yaw_grados);
      await set('jetpitch',candidate.ajustes.boquilla_pitch_grados);
      await compare(candidate);
    }
    await page.locator('#reset').click();
    await page.locator('#run-name').fill('<img src=x onerror=alert(1)> Centro');
    await page.locator('#run-notes').fill('Datos sintéticos de prueba, sin ensayo físico.');
    await page.locator('#run-evidence').fill('Pendiente');
    await page.locator('#save-run').click();
    await set('jetyaw',15);
    await set('jetpitch',-15);
    await page.locator('#run-name').fill('Boquilla inclinada');
    await page.locator('#save-run').click();
    assert.equal(await page.locator('.run-card').count(),2);
    assert.equal(await page.locator('.run-card img').count(),0);
    assert.match(await page.locator('.run-card').first().textContent(),/sin validación automática/);
    await page.reload();
    await page.waitForFunction(()=>window.GTWIND_AERO);
    assert.equal(await page.locator('.run-card').count(),2);
    near((await result()).ajustes.boquilla_yaw_grados,15,'direction persistence');
    await page.locator('[data-restore-run="0"]').click();
    near((await result()).ajustes.boquilla_yaw_grados,0,'snapshot restore');
    await page.locator('#reset').click();
    assert.equal(await page.locator('.run-card').count(),2,'reset preserves notebook');
    const notebookDownload=page.waitForEvent('download');
    await page.locator('#download-runs').click();
    const notebookFile=await notebookDownload;
    const saved=JSON.parse(fs.readFileSync(await notebookFile.path(),'utf8'));
    assert.equal(saved.configuraciones.length,2);
    assert.equal(saved.configuraciones[1].results.ajustes.boquilla_pitch_grados,-15);
    assert.equal(saved.configuraciones[0].results.ajustes.boquilla_pitch_grados,0);
    assert.equal(saved.cfd_realizado,false);
    await page.locator('[data-remove-run="1"]').click();
    assert.equal(await page.locator('.run-card').count(),1);
    await page.evaluate(()=>{window.originalStorageSetItem=Storage.prototype.setItem;Storage.prototype.setItem=function(){throw new Error('Synthetic quota failure')}});
    await page.locator('#save-run').click();
    assert.match(await page.locator('#notebook-status').textContent(),/No se pudo guardar/);
    assert.equal(await page.locator('.run-card').count(),2,'failed persistence retains session');
    await page.evaluate(()=>{Storage.prototype.setItem=window.originalStorageSetItem});
    await page.locator('[data-remove-run="1"]').click();
    await page.locator('#reset').click();
    await set('nozzlez', 70);
    assert.match(await page.locator('#warnings').textContent(), /nominal/);
    assert.doesNotMatch(await page.locator('#warnings').textContent(), /requiere.*fabric|otro montaje|guía móvil/i);
    await set('u', .8);
    assert.equal(await page.locator('#u').inputValue(), '0.8');
    near((await result()).resultados.caudal_camara_m3_h, report.caso_base.flujo.caudal_objetivo_m3_h / .3 * .8, 'manual speed');
    await page.locator('#reset').click();
    await page.locator('#measure-details summary').click();
    await page.locator('#use-measured').check();
    await page.locator('#measured-l').fill('260');
    assert.match((await result()).coche.tipo_dimensiones, /Estimación/);
    await page.locator('#measured-w').fill('125');
    await page.locator('#measured-h').fill('70');
    await page.locator('#measurement-source').fill('Datos sintéticos de aceptación; sin medición física');
    assert.deepEqual((await result()).coche.dimensiones_utilizadas_mm, [260, 125, 70]);
    near((await result()).resultados.reynolds_coche, 5171.270718232044, 'declared dimensions');
    await page.reload();
    await page.waitForFunction(() => window.GTWIND_AERO);
    assert.deepEqual((await result()).coche.dimensiones_utilizadas_mm, [260, 125, 70]);
    await page.locator('#measure-details summary').click();
    await page.locator('#measured-w').fill('500');
    assert.match(await page.locator('#warnings').textContent(), /sale de la cámara/);
    await page.locator('#reset').click();
    await set('nozzlex', 100);
    assert.equal((await result()).resultados.tiempo_nominal_boquilla_plano_frontal_s, null);
    assert.match(await page.locator('#warnings').textContent(), /después del plano frontal/);
    await page.locator('#reset').click();
    const downloadEvent = page.waitForEvent('download');
    await page.locator('#download').click();
    const download = await downloadEvent;
    const exported = JSON.parse(fs.readFileSync(await download.path(), 'utf8'));
    assert.equal(exported.coche.id, 'GT18-006');
    assert.equal(exported.resultados.fuerza_aerodinamica_n, null);
    near(exported.resultados.caudal_camara_m3_h, report.caso_base.flujo.caudal_objetivo_m3_h, 'exported flow');
    await page.evaluate(() => window.scrollTo(0, 0));
    await page.screenshot({ path: path.join(output, 'vista-calculador.png') });
    for (const width of [360, 390, 768, 1440]) {
      await page.setViewportSize({ width, height: 844 });
      await page.evaluate(async () => { window.scrollTo(0, 0); await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))); });
      assert.equal(await page.evaluate(() => document.documentElement.scrollWidth), width, 'responsive overflow');
      if (width === 390) await page.screenshot({ path: path.join(output, 'vista-movil.png') });
    }
    assert.deepEqual(errors, [], 'browser errors');
    const verification = { fecha: '2026-10-04', revision: report.revision,
      escenarios_con_paridad_python: report.escenarios.length,
      preajustes_con_paridad_python: report.preajustes.length,
      orientaciones_con_paridad_python: (report.orientaciones_boquilla||[]).length,
      comparativa_persistencia_exportacion_recuperacion: true,
      medidas_parciales_sin_falsa_validacion: true, persistencia: true,
      avisos_camara_y_reserva: true, exportacion_json: true,
      anchos_sin_desbordamiento_px: [360, 390, 768, 1440],
      errores_navegador: errors, ensayos_fisicos_realizados: 0, cfd_realizado: false };
    fs.writeFileSync(path.join(output, 'verificacion-visor.json'), JSON.stringify(verification, null, 2) + '\n');
    console.log(JSON.stringify(verification));
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
