'use strict';
const assert = require('node:assert/strict'), fs = require('node:fs'), path = require('node:path');
const {createRequire} = require('node:module'), {pathToFileURL} = require('node:url');
const req = process.env.GTWIND_NODE_PACKAGES ? createRequire(path.join(process.env.GTWIND_NODE_PACKAGES, '..', 'package.json')) : require;
const {chromium} = req('playwright');
const root = path.resolve(__dirname, '..'), cfg = JSON.parse(fs.readFileSync(path.join(root, 'data/c3-niebla-cad.json'))), out = path.join(root, cfg.salida);
(async () => {
  const browser = await chromium.launch({headless: true, executablePath: process.env.GTWIND_CHROME || '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'});
  const errors = [], network = [];
  try {
    const page = await browser.newPage({viewport: {width: 1360, height: 1000}});
    page.on('pageerror', e => errors.push(e.message));
    page.on('request', r => {if (/^https?:/.test(r.url())) network.push(r.url());});
    await page.goto(pathToFileURL(path.join(out, 'visor-vitrina.html')).href);
    assert.match(await page.locator('h1').textContent(), /C3-M12/);
    assert.equal(await page.locator('tbody tr').count(), 5);
    for (const href of await page.locator('a[href]').evaluateAll(nodes => nodes.map(n => n.getAttribute('href')))) {
      assert.ok(fs.existsSync(path.resolve(out, href)), href);
    }
    const pixels = () => page.evaluate(() => {
      window.dispatchEvent(new Event('resize'));
      const canvas = document.querySelector('canvas'), gl = canvas.getContext('webgl');
      const data = new Uint8Array(canvas.width * canvas.height * 4);
      gl.readPixels(0, 0, canvas.width, canvas.height, gl.RGBA, gl.UNSIGNED_BYTE, data);
      let hash = 2166136261, colored = 0;
      for (let i = 0; i < data.length; i += 4) {
        hash = Math.imul(hash ^ data[i], 16777619);
        hash = Math.imul(hash ^ data[i + 1], 16777619);
        if (data[i + 1] > data[i] * 1.2 && data[i + 2] > data[i] * 1.2) colored++;
      }
      return {hash: hash >>> 0, colored};
    });
    const initial = await pixels();
    assert.ok(initial.colored > 100);
    await page.screenshot({path: path.join(out, 'vista-entrada.png'), fullPage: true});
    await page.locator('#context').uncheck();
    assert.notEqual((await pixels()).hash, initial.hash);
    await page.locator('#context').check();
    assert.equal((await pixels()).hash, initial.hash);
    await page.selectOption('#mode', 'nozzles');
    const hashes = new Set();
    for (const nozzle of ['all', 'T1', 'T2', 'T3', 'T4', 'T5']) {
      await page.selectOption('#nozzle', nozzle);
      const state = await pixels();
      assert.ok(state.colored > 100, nozzle);
      hashes.add(state.hash);
      if (nozzle === 'T1') await page.screenshot({path: path.join(out, 'vista-boquilla-T1.png'), fullPage: true});
    }
    assert.equal(hashes.size, 6);
    await page.selectOption('#mode', 'all');
    assert.notEqual((await pixels()).hash, initial.hash);
    await page.screenshot({path: path.join(out, 'visor-preview.png'), fullPage: true});
    await page.locator('#glass').check();
    const glass = await pixels();
    await page.locator('#glass').uncheck();
    assert.notEqual((await pixels()).hash, glass.hash);
    await page.selectOption('#mode', 'routes');
    assert.ok((await pixels()).colored > 100);
    const canvas = page.locator('canvas'), bounds = await canvas.boundingBox();
    const before = await pixels();
    await page.mouse.move(bounds.x + bounds.width / 2, bounds.y + bounds.height / 2);
    await page.mouse.down(); await page.mouse.move(bounds.x + bounds.width / 2 + 100, bounds.y + bounds.height / 2 + 35); await page.mouse.up();
    assert.notEqual((await pixels()).hash, before.hash);
    await page.click('#reset');
    assert.equal((await pixels()).hash, before.hash);
    const widths = [320, 390, 768, 1360];
    for (const width of widths) {
      await page.setViewportSize({width, height: 1050});
      assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), width);
      for (const mode of ['inlet', 'nozzles', 'all', 'routes']) {
        await page.selectOption('#mode', mode);
        assert.ok((await pixels()).colored > 20, `${width}/${mode}`);
      }
      await page.selectOption('#mode', 'inlet');
      if (width === 390) await page.screenshot({path: path.join(out, 'visor-390.png'), fullPage: true});
    }
    assert.deepEqual(errors, []); assert.deepEqual(network, []);
    const report = {revision: cfg.revision, webgl_verificado: true, vistas: 4, cortes_boquillas: 5, anchos: widths,
      controles_verificados: ['vista', 'boquilla', 'contexto', 'vidrio', 'giro', 'restablecer'], errores: errors, solicitudes_red: network};
    fs.writeFileSync(path.join(out, 'verificacion-visor.json'), JSON.stringify(report, null, 2) + '\n');
    console.log(JSON.stringify(report));
  } finally {await browser.close();}
})().catch(e => {console.error(e); process.exitCode = 1;});
