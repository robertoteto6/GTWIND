'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const {createRequire}=require('node:module'),{pathToFileURL}=require('node:url');
const req=process.env.GTWIND_NODE_PACKAGES?createRequire(path.join(process.env.GTWIND_NODE_PACKAGES,'..','package.json')):require;
const {chromium}=req('playwright');
const root=path.resolve(__dirname,'..'),cfg=JSON.parse(fs.readFileSync(path.join(root,'data/humedo-p3.json'))),out=path.join(root,cfg.salida);
(async()=>{
 const browser=await chromium.launch({headless:true,executablePath:process.env.GTWIND_CHROME||'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'});
 const errors=[],requests=[];
 try{
  const page=await browser.newPage({viewport:{width:1360,height:1000}});
  page.on('pageerror',e=>errors.push(e.message));
  page.on('request',r=>{if(/^https?:/.test(r.url()))requests.push(r.url());});
  await page.goto(pathToFileURL(path.join(out,'visor-humedo.html')).href);
  assert.match(await page.locator('h1').textContent(),/C3-P3/);
  for(const href of await page.locator('a[href]').evaluateAll(nodes=>nodes.map(n=>n.getAttribute('href')))){
   if(!/^https?:/.test(href))assert.ok(fs.existsSync(path.resolve(out,href)),href);
  }
  const pixels=()=>page.evaluate(()=>{
   window.dispatchEvent(new Event('resize'));
   const canvas=document.querySelector('canvas'),gl=canvas.getContext('webgl');
   if(!gl)throw new Error('WebGL no disponible');
   const bytes=new Uint8Array(canvas.width*canvas.height*4);
   gl.readPixels(0,0,canvas.width,canvas.height,gl.RGBA,gl.UNSIGNED_BYTE,bytes);
   let hash=2166136261,colored=0;
   for(let i=0;i<bytes.length;i+=4){hash=Math.imul(hash^bytes[i],16777619);if(bytes[i+1]>bytes[i]*1.2&&bytes[i+2]>bytes[i]*1.2)colored++;}
   return {hash:hash>>>0,colored};
  });
  const level=async value=>{
   await page.locator('#level').evaluate((node,v)=>{node.value=v;node.dispatchEvent(new Event('input',{bubbles:true}));},String(value));
  };
  for(const width of [320,390,768,1360]){
   await page.setViewportSize({width,height:1000});
   assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),`overflow ${width}`);
   const hashes=new Set();
   for(const mode of ['cut','whole','routes']){
    await page.selectOption('#mode',mode);
    const state=await pixels();assert.ok(state.colored>100,`${width}/${mode}`);hashes.add(state.hash);
   }
   assert.equal(hashes.size,3);
   await page.selectOption('#mode','cut');
   await page.selectOption('#port','entrada_aire');
   const start=await pixels();
   await page.selectOption('#port','transductor');
   assert.notEqual((await pixels()).hash,start.hash);
   await page.selectOption('#port','all');
   const levelHashes=new Set();
   for(const [z,relation] of [[74.9,'por_debajo'],[75,'en_borde_inferior'],[75.1,'interseca_intervalo_z']]){
    await level(z);
    assert.equal(await page.locator('[data-port="entrada_aire"]').getAttribute('data-relation'),relation);
    assert.match(await page.locator('#status').textContent(),/nivel operativo pendiente/);
   }
   for(const z of [10,40,75]){await level(z);levelHashes.add((await pixels()).hash);}
   assert.equal(levelHashes.size,3);
  }
  await page.setViewportSize({width:1360,height:1000});
  await level(75);await page.selectOption('#mode','cut');
  const start=await pixels(),b=await page.locator('canvas').boundingBox();
  await page.mouse.move(b.x+100,b.y+100);await page.mouse.down();await page.mouse.move(b.x+170,b.y+140);await page.mouse.up();
  assert.notEqual((await pixels()).hash,start.hash);
  await page.click('#reset');assert.equal((await pixels()).hash,start.hash);
  await page.screenshot({path:path.join(out,'vista-humedo.png'),fullPage:true});
  assert.deepEqual(errors,[]);assert.deepEqual(requests,[]);
  const report={revision:cfg.revision,webgl_verificado:true,vistas:3,puertos:4,umbral_75mm_verificado:true,plano_visual_actualizado:true,anchos:[320,390,768,1360],errores:errors,solicitudes_red:requests};
  fs.writeFileSync(path.join(out,'verificacion-visor.json'),JSON.stringify(report,null,2)+'\n');console.log(JSON.stringify(report));
 }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
