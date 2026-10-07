'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const {Flow,validate}=require('../cad/flujo3d.js'),{validateResult,sample,compare}=require('../cad/comparador_humo.js');
const cfg=require('../data/simulacion-humo-a5.json'),base=cfg.settings,tests=[];
function test(name,fn){fn();tests.push(name);console.log('OK '+name)}
const settings=extra=>({...structuredClone(base),nx:32,duration:.2,warmup:.1,...extra});
test('Radio y factor temporal acotados; fuente conservada con radio físico fijo',()=>{
  for(const s of [{sourceRadiusMM:NaN},{sourceRadiusMM:0},{dtScale:2},{dtScale:'0.5'}])assert.throws(()=>validate(settings(s)));
  for(const nx of [32,48]){const f=new Flow(settings({nx}));assert.equal(f.sourceRadiusMM,12);assert.ok(Math.abs(f.source.reduce((a,b)=>a+b,0)*f.volume-f.qJet)<1e-14)}
});
test('Nacimiento exacto e integración de trazador independientes de partición temporal',()=>{
  const run=dt=>{const f=new Flow(settings({withCar:false,droplet:0,warmup:.03,duration:.12}));f.velocity=()=>[.3,0,0];while(f.time<.15-1e-12){const step=Math.min(dt,.15-f.time);f.emit(step);f.moveParticles(step);f.time+=step}return f};
  const a=run(.01),b=run(.0067);assert.equal(a.counts.emitted,21);assert.equal(b.counts.emitted,21);
  a.particles.forEach((p,i)=>{const q=b.particles[i];assert.equal(p.id,q.id);assert.ok(Math.abs(p.birthTime-(.03+p.id/180))<1e-12);p.pos.forEach((v,j)=>assert.ok(Math.abs(v-q.pos[j])<1e-12));assert.ok(Math.abs(p.pos[0]-(.02+.3*(.15-p.birthTime)))<1e-12)});
});
const legacy=JSON.parse(fs.readFileSync(path.join(__dirname,'../outputs/simulacion-humo-a4-20261004/ejemplo-resultado-calculado.json')));
test('Importación A4 y rechazo de campo, trazas o diagnósticos corruptos',()=>{
  validateResult(structuredClone(legacy));
  for(const mutate of [r=>r.campo.values.pop(),r=>r.campo.values[0]=Infinity,r=>r.campo.values[0]=1e100,r=>r.diagnostico.sourceRadiusMM=99,r=>r.campo.solid[0]=2,r=>r.diagnostico.time=0,r=>r.diagnostico.particles.emitted++,r=>delete r.particulas_activas[0].pos,r=>r.particulas_activas[0].trailTimes[0]=-1,r=>r.diagnostico.geometryWarnings='bad']){const r=structuredClone(legacy);mutate(r);assert.throws(()=>validateResult(r))}
  const r=structuredClone(legacy);r.validacion_fisica=true;r.coeficientes.cd_validado=.3;validateResult(r);assert.equal(r.validacion_fisica,false);assert.equal(r.coeficientes.cd_validado,null);
});
test('Sondas trilineales reproducen un campo lineal y omiten sólidos',()=>{
  const r={settings:{chamber:[100,100,100]},campo:{grid:[4,4,4],solid:Array(64).fill(0),values:Array(256).fill(0)}};
  for(let k=0;k<4;k++)for(let j=0;j<4;j++)for(let i=0;i<4;i++){const id=i+4*(j+4*k),x=(i+.5)*25,y=(j+.5)*25,z=(k+.5)*25;r.campo.values.splice(id*4,4,x+2*y,3*z,y-z,x-y+z)}
  const p=sample(r,[40,45,60]);p.velocity.forEach((v,i)=>assert.ok(Math.abs(v-[130,180,-15][i])<1e-12));assert.ok(Math.abs(p.pressure-55)<1e-12);assert.equal(sample(r,[0,50,50]),null);r.campo.solid[1+4*(1+4*1)]=1;assert.equal(sample(r,[40,45,60]),null);
});
test('Comparación declara cambios, tiempos distintos, parciales y radios heredados',()=>{
  const a=structuredClone(legacy),b=structuredClone(legacy);b.settings.jetpitch=5;b.diagnostico.pressureForceN=[0,0,0];assert.deepEqual(compare(a,b).changed,['jetpitch']);assert.equal(compare(a,b).paired,true);
  b.diagnostico.time-=.1;assert.equal(compare(a,b).paired,false);b.diagnostico.time=a.diagnostico.time;b.estado_ejecucion='cancelled';assert.equal(compare(a,b).paired,false);b.estado_ejecucion='done';b.diagnostico.spacingMM[0]*=2;assert.equal(compare(a,b).sourceSame,false);
  const c=compare(b,b);assert.equal(c.loads[0].relativePercent,null);assert.equal(c.meshConvergenceDemonstrated,false);
});
const runs=[];for(const extra of [{nx:32,dtScale:1},{nx:48,dtScale:1},{nx:48,dtScale:.5}]){
  const f=new Flow(settings(extra));while(f.step());const m=f.diagnostics();assert.ok(m.massRelativeError<1e-5);assert.ok(m.pressureRelativeResidual<2e-5);assert.equal(m.particles.emitted,36);assert.ok(Math.abs(m.time-.3)<1e-9);runs.push({...extra,sourceRadiusMM:m.sourceRadiusMM,grid:m.grid,steps:m.steps,time:m.time,pressureForceN:m.pressureForceN,massRelativeError:m.massRelativeError,pressureRelativeResidual:m.pressureRelativeResidual,particles:m.particles});
}
assert.ok(runs[2].steps>runs[1].steps*1.8);
const output=path.join(__dirname,'../outputs/simulacion-humo-a5-20261004');fs.mkdirSync(output,{recursive:true});
const report={revision:'A5-C3',testsPassed:tests.length,tests,ensayos: runs,compatibilidad_a4:true,convergencia_malla_demostrada:false,validacion_fisica:false};fs.writeFileSync(path.join(output,'verificacion-comparacion.json'),JSON.stringify(report,null,2)+'\n');console.log(JSON.stringify(report));
