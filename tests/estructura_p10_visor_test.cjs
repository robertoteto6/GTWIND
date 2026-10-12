'use strict';
const assert = require('node:assert/strict'), fs = require('node:fs'), path = require('node:path');
const {createRequire} = require('node:module'), {pathToFileURL} = require('node:url');
const req = process.env.GTWIND_NODE_PACKAGES ? createRequire(path.join(process.env.GTWIND_NODE_PACKAGES, '..', 'package.json')) : require;
let chromium;
try { ({chromium}=req('playwright')); } catch (error) {
  const bundled=path.join(require('node:os').homedir(),'.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
  if(!fs.existsSync(bundled))throw error;
  ({chromium}=require(bundled));
}
const root = path.resolve(__dirname, '..'), cfg = JSON.parse(fs.readFileSync(path.join(root, 'data/estructura-parametrica-p10.json'))), out = path.join(root, cfg.salida);
(async () => {
  const browser = await chromium.launch({headless:true, executablePath:process.env.GTWIND_CHROME || '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'});
  const errors = [], requests = [];
  try {
    const page = await browser.newPage({viewport:{width:1360,height:1050}});
    page.on('pageerror', e => errors.push(e.message));
    page.on('request', r => {if (/^https?:/.test(r.url())) requests.push(r.url());});
    await page.goto(pathToFileURL(path.join(out, 'visor-conjunto.html')).href);
    assert.match(await page.locator('h1').textContent(), /C3-P10/);
    for (const link of await page.locator('a[href]').evaluateAll(nodes => nodes.map(n => n.getAttribute('href')))) {
      assert.ok(fs.existsSync(path.resolve(out, link)), link);
    }
    const pixels = () => page.evaluate(() => {
      window.dispatchEvent(new Event('resize'));
      const canvas = document.querySelector('canvas'), gl = canvas.getContext('webgl');
      const data = new Uint8Array(canvas.width*canvas.height*4);
      gl.readPixels(0,0,canvas.width,canvas.height,gl.RGBA,gl.UNSIGNED_BYTE,data);
      let hash=2166136261, colored=0;
      for(let i=0;i<data.length;i+=4){hash=Math.imul(hash^data[i],16777619);if(data[i+1]>data[i]*1.2&&data[i+2]>data[i]*1.2)colored++;}
      return {hash:hash>>>0,colored};
    });
    for (const width of [320,390,768,1360]) {
      await page.setViewportSize({width,height:1050});
      assert.ok(await page.evaluate(() => document.documentElement.scrollWidth<=innerWidth+1), width);
      const hashes = new Set();
      for (const mode of ['all','inside','structure','candidate','services','frame','floor','air','masts','supports','module']) {
        await page.selectOption('#mode', mode);
        const state = await pixels();
        if (['candidate','services','frame','floor','air','masts','supports','module'].includes(mode)) assert.ok(state.colored > 100, `${width}/${mode}`);
        hashes.add(state.hash);
      }
      assert.equal(hashes.size,11);
    }
    await page.setViewportSize({width:1360,height:1050});
    await page.selectOption('#mode','services');
    await page.screenshot({path:path.join(out,'vista-conjunto.png'),fullPage:true});
    for (const mode of ['frame','floor','air','masts','supports','module']) {
      await page.selectOption('#mode',mode); await pixels();
      await page.screenshot({path:path.join(out,`vista-${mode}.png`),fullPage:true});
    }
    await page.selectOption('#mode','services');
    const start = await pixels(), bounds = await page.locator('canvas').boundingBox();
    await page.mouse.move(bounds.x+100,bounds.y+100);await page.mouse.down();await page.mouse.move(bounds.x+160,bounds.y+130);await page.mouse.up();
    assert.notEqual((await pixels()).hash,start.hash);
    await page.click('#reset');assert.equal((await pixels()).hash,start.hash);
    assert.deepEqual(errors,[]);assert.deepEqual(requests,[]);
    const report={revision:cfg.revision,webgl_verificado:true,vistas:11,anchos:[320,390,768,1360],errores:errors,solicitudes_red:requests};
    fs.writeFileSync(path.join(out,'verificacion-visor.json'),JSON.stringify(report,null,2)+'\n');
    console.log(JSON.stringify(report));
  } finally {await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
