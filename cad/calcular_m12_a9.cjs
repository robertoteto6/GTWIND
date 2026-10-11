/* Fresh calculations, independent of the A8 histories. */
'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {MultiFlow}=require('./flujo3d_a9.js');
const out=path.resolve(__dirname,'../outputs/simulacion-m12-a9-20261009');
const config=JSON.parse(fs.readFileSync(path.join(out,'parametros-resueltos.json')));
const selected=id=>config.casos.find(c=>c.id===id).settings;
function calculate(id,settings){
 const f=new MultiFlow(settings);let maxMass=0,maxResidual=0,allConverged=true;
 while(f.step()){
  allConverged=allConverged&&f.metrics.pressureConverged;
  maxResidual=Math.max(maxResidual,f.metrics.pressureRelativeResidual);
  if(f.steps%20===0)maxMass=Math.max(maxMass,f.diagnostics().massRelativeError);
 }
 const metrics=f.diagnostics();maxMass=Math.max(maxMass,metrics.massRelativeError);
 assert.ok(allConverged&&maxMass<1e-5&&maxResidual<2e-5,id+' balance/residuo');
 const p=metrics.particles;assert.equal(p.emitted,p.active+p.depositedCar+p.depositedWall+p.exited);
 const traces=[...f.completed,...f.particles].map(p=>({id:p.id,nozzleId:p.nozzleId,
  event:p.event||'activa',trail_mm:p.trail.map(v=>v.map(x=>x*1000)),t_s:p.trailTimes})).sort((a,b)=>a.id-b.id);
 console.log(JSON.stringify({calculo:id,pasos:metrics.steps,error_balance:metrics.massRelativeError}));
 return{id,settings,metrics,maxMass,maxResidual,allConverged,traces};
}
const results=[];
for(const withCar of [false,true]){
 const settings=selected('A9-M12-K2-U030-'+(withCar?'COCHE':'VACIA'));
 results.push(calculate('A9-M12-K2-U030-'+(withCar?'COCHE':'VACIA'),settings));
}
const sensitivity=[];
for(const nx of [24,32,48]){
 const settings={...structuredClone(selected('A9-M12-K2-U030-COCHE')),nx,duration:.3,warmup:.1};
 const r=calculate('SENSIBILIDAD-NX'+nx,settings);
 sensitivity.push({nx,metrics:r.metrics,maxMass:r.maxMass,maxResidual:r.maxResidual});
}
const ideal=calculate('TRAZADOR-IDEAL',{
 ...structuredClone(selected('A9-M12-K2-U030-COCHE')),droplet:0,duration:.3,warmup:.1});
const baseline=calculate('CAMARA-VACIA-SIN-FUENTES',{
 ...structuredClone(selected('A9-M12-K2-U030-VACIA')),jets:[],duration:.3,warmup:.1});
const delta=Math.abs(sensitivity[2].metrics.pressureForceN[0]-sensitivity[1].metrics.pressureForceN[0])/
 Math.max(1e-12,Math.abs(sensitivity[2].metrics.pressureForceN[0]));
const report={revision:'A9-C3',mecanica:'C3-M12',results,sensitivity,ideal,baseline,
 cambio_relativo_Fx_32_48:delta,convergencia_malla_demostrada:false,validacion_fisica:false,
 alcances:{caudales_impuestos:'N4 K2, aire seco a presión igual en las puntas',
  gotas:'Supuesto monodisperso 10 µm; trazador ideal 0 µm por separado',
  muestreo:'36 muestras/s por boquilla, sin densidad óptica ni masa depositada',
  dominio:'Caja registrada M12 y coche supuesto; sin plenums, rejilla, mástiles, luces ni soportes'}};
fs.writeFileSync(path.join(out,'resultados-numericos.json'),JSON.stringify(report,null,2)+'\n');
