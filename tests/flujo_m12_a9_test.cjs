'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const {MultiFlow}=require('../cad/flujo3d_a9.js'),{Flow}=require('../cad/flujo3d.js');
const root=path.resolve(__dirname,'..'),out=path.join(root,'outputs/simulacion-m12-a9-20261009');
const report=JSON.parse(fs.readFileSync(path.join(out,'parametros-resueltos.json')));
const original=report.casos.find(c=>c.id==='A9-M12-K2-U030-COCHE').settings;
const settings=extra=>({...structuredClone(original),nx:24,warmup:0,duration:.15,...extra});
const near=(a,b,tol=1e-12)=>assert.ok(Math.abs(a-b)<=tol,`${a} != ${b}`);
let count=0;function test(name,f){f();count++;console.log('OK A9 '+name)}
test('Fuentes ordenadas, puntas y velocidades válidas',()=>{
 for(const value of [null,[],[null,2,3],[-1,4,5],[349,4,5]]){const s=settings();s.jets[0].point=value;assert.throws(()=>new MultiFlow(s))}
 for(const value of [NaN,Infinity,null,0,-1,true,'0.3']){const s=settings();s.jets[0].v=value;assert.throws(()=>new MultiFlow(s))}
 const s=settings();s.jets.reverse();assert.throws(()=>new MultiFlow(s),/Orden/);
 const d=settings();d.jets[0].diameter=1.8;assert.throws(()=>new MultiFlow(d),/cola/);
 const r=settings();r.jets[0].direction=[0,1,0];assert.throws(()=>new MultiFlow(r));
});
test('Cinco caudales conservados, superposición y momento sumados',()=>{
 const s=settings({withCar:false});s.jets[1].point=s.jets[0].point.slice();
 const f=new MultiFlow(s);
 near(f.source.reduce((a,b)=>a+b,0)*f.volume,f.qJet,1e-17);
 const separate=s.jets.map(j=>new MultiFlow({...s,jets:[j],nozzle:j.point,v:j.v}));
 for(let id=0;id<f.n;id++){
  near(f.source[id],separate.reduce((v,g)=>v+g.source[id],0));
  for(let axis=0;axis<3;axis++)near(f.sourceMomentum[axis][id],separate.reduce((v,g)=>v+g.sourceMomentum[axis][id],0));
 }
 for(const j of f.jets)near(j.q,j.integratedQ,1e-18);
 assert.ok(f.diagnostics().massRelativeError<1e-5);
});
test('Una fuente coincide con el campo del solver histórico',()=>{
 const jet=structuredClone(original.jets[0]);
 const s=settings({jets:[jet],nozzle:jet.point,v:jet.v});
 const a=new MultiFlow(s),b=new Flow(s);
 for(let step=0;step<8;step++){a.step();b.step()}
 for(let axis=0;axis<3;axis++)for(let i=0;i<a.faces[axis].data.length;i++)near(a.faces[axis].data[i],b.faces[axis].data[i],2e-7);
});
test('Control sin inyección conserva volumen y emisión nula',()=>{
 const f=new MultiFlow(settings({jets:[],withCar:false}));while(f.step());
 const m=f.diagnostics();assert.equal(m.qJet,0);assert.equal(m.particles.emitted,0);
 assert.equal(m.sources.length,0);assert.ok(m.massRelativeError<1e-5);
});
test('Cinco trazas reproducibles y contabilidad por boquilla',()=>{
 const run=()=>{const f=new MultiFlow(settings());while(f.step());return f};
 const a=run(),b=run(),m=a.diagnostics();assert.deepEqual(a.particles,b.particles);
 assert.deepEqual(a.completed,b.completed);
 for(const j of m.sources){const p=j.particles;assert.equal(p.emitted,5);assert.equal(p.emitted,p.active+p.car+p.wall+p.exited)}
 assert.equal(m.particles.emitted,m.sources.reduce((v,j)=>v+j.particles.emitted,0));
 assert.ok(m.massRelativeError<1e-5);assert.ok(m.pressureRelativeResidual<2e-5);
 assert.equal(m.physicalValidation,false);assert.equal(m.mechanicalRevision,'C3-M12');
 for(const p of [...a.snapshot().particles,...a.completed])assert.match(p.nozzleId,/^T[1-5]$/);
});
const result={revision:'A9-C3',resultado:'superado',pruebas:count,validacion_fisica:false};
fs.writeFileSync(path.join(out,'verificacion-pruebas.json'),JSON.stringify(result,null,2)+'\n');
console.log(JSON.stringify(result));
