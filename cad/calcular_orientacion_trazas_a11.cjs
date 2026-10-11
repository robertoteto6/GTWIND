/* A11 compares proposed positions. Historical solvers and M12 stay immutable. */
'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {MultiFlow}=require('./flujo3d_a11.js');
const {bodyContains}=require('./flujo3d.js');
function sectionDistance(point,s){
 const x=(point[0]-s.front)/s.car[0];
 if(x<0||x>1)return Infinity;
 let row=s.profile.at(-1);
 for(let i=1;i<s.profile.length;i++)if(x<=s.profile[i][0]){
  const a=s.profile[i-1],b=s.profile[i],t=(x-a[0])/(b[0]-a[0]);
  row=a.map((v,j)=>v+t*(b[j]-v));break;
 }
 const y=Math.abs(point[1]-(s.chamber[1]/2+s.offset)),z=point[2]-s.base;
 return Math.hypot(Math.max(0,y-row[1]*s.car[1]),
  Math.max(0,row[2]*s.car[2]-z,z-row[3]*s.car[2]));
}
function summarize(traces,settings,metrics,method){
 const end=settings.warmup+settings.duration;
 const sources=metrics.sources.map(j=>{
  const all=traces.filter(t=>t.nozzleId===j.id);
  const eligible=all.filter(t=>t.t_s[0]<=end-method.edad_minima_cohorte_s+1e-10);
  const bins=new Set();
  for(const tr of eligible)for(const p of tr.trail_mm){
   if(sectionDistance(p,settings)<=method.banda_seccion_mm &&
      !bodyContains(settings,p.map(v=>v/1000))){
    const bin=Math.min(method.divisiones_longitud-1,
     Math.floor((p[0]-settings.front)/settings.car[0]*method.divisiones_longitud));
    if(bin>=0)bins.add(bin);
   }
  }
  const maxXs=eligible.map(t=>Math.max(...t.trail_mm.map(p=>p[0])));
  return {id:j.id,muestras:j.particles,cohorte:eligible.length,
   llegan_mitad:maxXs.filter(x=>x>=settings.front+.5*settings.car[0]).length,
   llegan_zona_trasera:maxXs.filter(x=>x>=settings.front+.9*settings.car[0]).length,
   tramos_proximos:[...bins].sort((a,b)=>a-b),
   alcance_medio_fraccion:maxXs.reduce((a,x)=>a+Math.max(0,Math.min(1,(x-settings.front)/settings.car[0])),0)/eligible.length};
 });
 return {sources,contactos_totales:sources.reduce((a,j)=>a+j.muestras.car,0),
  contactos_pared:sources.reduce((a,j)=>a+j.muestras.wall,0),
  proximidad:'Tramos con muestras exteriores a <=15 mm de la sección YZ del cuerpo supuesto; '
   +'sin ruedas, espejos ni ala en la distancia. No expresa densidad ni visibilidad.',
  cohorte:'Muestras nacidas al menos 1 s antes del fin, incluso si contactaron antes; no se cuentan sólo supervivientes.'};
}
function calculate(c){
 const f=new MultiFlow(c.settings);let maxMass=0,maxResidual=0,allConverged=true;
 while(f.step()){
  allConverged=allConverged&&f.metrics.pressureConverged;
  maxResidual=Math.max(maxResidual,f.metrics.pressureRelativeResidual);
  if(f.steps%20===0)maxMass=Math.max(maxMass,f.diagnostics().massRelativeError);
 }
 const metrics=structuredClone(f.diagnostics());
 maxMass=Math.max(maxMass,metrics.massRelativeError);
 assert.ok(allConverged&&maxMass<1e-5&&maxResidual<2e-5,c.id+' balance/residuo');
 metrics.studyRevision='A11-C3';
 metrics.mechanicalRevision=c.alternativa==='REF'?'C3-M12':'Posiciones propuestas sobre caja M12; CAD pendiente';
 for(const j of metrics.sources){
  const p=j.particles;assert.equal(p.emitted,p.active+p.car+p.wall+p.exited);
  assert.ok(Math.abs(j.q_m3_s-j.integrated_q_m3_s)<1e-17);
 }
 const traces=[...f.completed,...f.particles].map(p=>({id:p.id,nozzleId:p.nozzleId,
  event:p.event||'activa',trail_mm:p.trail.map(v=>v.map(x=>x*1000)),t_s:p.trailTimes})).sort((a,b)=>a.id-b.id);
 const r={...c,metrics,maxMass,maxResidual,allConverged,traces};
 console.log(JSON.stringify({calculo:c.id,contactos:metrics.particles.depositedCar,revision:'A11-C3'}));
 return r;
}
function rank(results,alternatives){
 const byId=new Map(alternatives.map(a=>[a.id,a]));
 return results.filter(r=>r.grupo==='principal'&&!byId.get(r.alternativa).control).sort((a,b)=>{
  const aa=a.summary.sources[1],bb=b.summary.sources[1];
  return bb.tramos_proximos.length-aa.tramos_proximos.length ||
   bb.llegan_zona_trasera-aa.llegan_zona_trasera ||
   a.summary.contactos_totales-b.summary.contactos_totales ||
   byId.get(a.alternativa).elevacion_t2_mm-byId.get(b.alternativa).elevacion_t2_mm ||
   Math.abs(byId.get(a.alternativa).inclinacion_t2_grados)-Math.abs(byId.get(b.alternativa).inclinacion_t2_grados);
 }).map(r=>r.alternativa);
}
function main(){
 const out=path.resolve(__dirname,'../outputs/orientacion-trazas-a11-20261009');
 const c=JSON.parse(fs.readFileSync(path.join(out,'campana-calculos.json')));
 const results=c.casos.map(calculate);
 for(const r of results)r.summary=summarize(r.traces,r.settings,r.metrics,c.metodo);
 const order=rank(results,c.alternativas),finalists=order.slice(0,2);
 const principal=id=>results.find(r=>r.alternativa===id&&r.grupo==='principal');
 for(const id of ['REF','H10',...finalists]){
  const p=principal(id);
  const variations=[...c.metodo.sensibilidad_mallas.map(nx=>({nx})),
   ...c.metodo.sensibilidad_velocidades_m_s.map(u=>({u})),{sourceRadiusMM:c.metodo.sensibilidad_radio_mm}];
  for(const v of variations){
   const tag=Object.entries(v).map(([k,x])=>k+'-'+x).join('-');
   const r=calculate({...p,id:id+'-'+tag,grupo:'sensibilidad',settings:{...structuredClone(p.settings),...v}});
   r.summary=summarize(r.traces,r.settings,r.metrics,c.metodo);results.push(r);
  }
 }
 const report={revision:'A11-C3',mecanica_referencia:'C3-M12',results,orden_exploratorio:order,
  finalistas:finalists,criterio_orden:'Tramos próximos de T2, llegada a zona trasera, contactos totales y menor elevación/giro; sólo cribado a U=0,30, nx=32, radio=12.',
  convergencia_malla_demostrada:false,validacion_fisica:false,visibilidad_predicha:false,
  diseno_seleccionado:null,cad_candidato_validado:false,niebla:'OFF',fabricacion_liberada:false};
 fs.writeFileSync(path.join(out,'resultados-comparacion.json'),JSON.stringify(report,null,2)+'\n');
}
module.exports={sectionDistance,summarize,rank};
if(require.main===module)main();
