/* Result interchange and paired numerical comparisons. No physical certification. */
'use strict';
(function(root){
  const flow=typeof module!=='undefined'&&module.exports?require('./flujo3d.js'):root.GTWIND_FLOW;
  const num=(v,name)=>{if(typeof v!=='number'||!Number.isFinite(v))throw Error(name+': número no finito');return v};
  const vector=(v,n,name)=>{if(!Array.isArray(v)||v.length!==n)throw Error(name+': dimensiones inválidas');v.forEach(x=>num(x,name));return v};
  function validateResult(r){
    if(!r||r.proyecto!=='GTWIND'||!['done','cancelled','error'].includes(r.estado_ejecucion))throw Error('No es un resultado GTWIND terminado o parcial.');
    flow.validate(r.settings);
    const s=r.settings,m=r.diagnostico,c=r.campo;
    if(!m||!c)throw Error('Falta campo o diagnóstico.');
    const grid=[s.nx,Math.max(6,Math.ceil(s.nx*s.chamber[1]/s.chamber[0])),Math.max(6,Math.ceil(s.nx*s.chamber[2]/s.chamber[0]))];
    vector(c.grid,3,'Malla');vector(m.grid,3,'Malla de diagnóstico');
    if(grid.some((v,i)=>v!==c.grid[i]||v!==m.grid[i]))throw Error('La malla no corresponde a los ajustes.');
    const n=grid.reduce((a,b)=>a*b,1);if(n>200000||!Array.isArray(c.solid)||c.solid.length!==n||!Array.isArray(c.values)||c.values.length!==4*n)throw Error('Tamaño de campo inválido.');
    if(c.solid.some(v=>v!==0&&v!==1))throw Error('Máscara de sólidos inválida.');c.values.forEach(v=>{num(v,'Campo');if(!Number.isFinite(Math.fround(v)))throw Error('Campo fuera de rango Float32.');});
    for(const key of ['time','steps','massRelativeError','pressureRelativeResidual','maxComponentSpeed','particleSlipReMax','vorticityMax'])if(num(m[key],key)<0)throw Error('Diagnóstico negativo.');
    if(m.time>s.warmup+s.duration+1e-7||r.estado_ejecucion==='done'&&Math.abs(m.time-s.warmup-s.duration)>1e-7)throw Error('Tiempo final incoherente.');
    vector(m.spacingMM,3,'Celdas');if(m.spacingMM.some((v,i)=>Math.abs(v-s.chamber[i]/grid[i])>1e-6))throw Error('Tamaño de celda incoherente.');
    if(m.sourceRadiusMM!==undefined&&(num(m.sourceRadiusMM,'Radio de fuente')<=0||Math.abs(m.sourceRadiusMM-(s.sourceRadiusMM??1.6*Math.max(...m.spacingMM)))>1e-6))throw Error('Radio de fuente incoherente.');
    vector(m.pressureForceN,3,'Carga');vector(m.pressureRangePa,2,'Presión');if(typeof m.pressureConverged!=='boolean')throw Error('Estado de presión inválido.');
    const p=m.particles;if(!p)throw Error('Falta recuento de muestras.');for(const key of ['emitted','active','depositedCar','depositedWall','exited'])if(!Number.isInteger(p[key])||p[key]<0||p[key]>1800)throw Error('Recuento de muestras inválido.');
    if(p.emitted!==p.active+p.depositedCar+p.depositedWall+p.exited)throw Error('Recuento de muestras no conserva el total.');
    if(!Array.isArray(r.particulas_activas)||r.particulas_activas.length!==p.active||!Array.isArray(r.trazas_finalizadas)||r.trazas_finalizadas.length>p.emitted-p.active)throw Error('Trazas incompletas o incoherentes.');
    for(const active of r.particulas_activas)vector(active.pos,3,'Posición activa');
    if(m.geometryWarnings!==undefined&&(!Array.isArray(m.geometryWarnings)||m.geometryWarnings.some(v=>typeof v!=='string'||v.length>1000)))throw Error('Avisos de geometría inválidos.');
    const ids=new Set();for(const trace of [...r.particulas_activas,...r.trazas_finalizadas]){
      if(!Number.isInteger(trace.id)||trace.id<1||trace.id>p.emitted||ids.has(trace.id))throw Error('Identificador de muestra inválido.');ids.add(trace.id);
      if(!Array.isArray(trace.trail)||trace.trail.length<1||trace.trail.length>81||!Array.isArray(trace.trailTimes)||trace.trailTimes.length!==trace.trail.length)throw Error('Recorrido inválido.');
      let prev=-1;trace.trail.forEach((point,i)=>{vector(point,3,'Punto');if(point.some(v=>Math.abs(v)>2))throw Error('Punto fuera de escala.');const t=num(trace.trailTimes[i],'Tiempo de traza');if(t<prev||t<0||t>m.time+1e-7)throw Error('Tiempo de traza incoherente.');prev=t});
      if(trace.pos)vector(trace.pos,3,'Posición');else if(!['coche','pared','salida'].includes(trace.event))throw Error('Contacto inválido.');
    }
    // Imported claims never confer experimental validation.
    r.validacion_fisica=false;m.physicalValidation=false;r.coeficientes={cd_validado:null,cl_validado:null};return r;
  }
  function sample(r,pointMM){
    const g=r.campo.grid,q=pointMM.map((v,i)=>v/(r.settings.chamber[i]/g[i])-.5),lo=q.map(Math.floor),f=q.map((v,i)=>v-lo[i]),out=[0,0,0,0];
    if(q.some((v,i)=>v<0||v>g[i]-1))return null;
    for(let z=0;z<2;z++)for(let y=0;y<2;y++)for(let x=0;x<2;x++){
      const w=(x?f[0]:1-f[0])*(y?f[1]:1-f[1])*(z?f[2]:1-f[2]);if(w<1e-12)continue;
      const p=[lo[0]+x,lo[1]+y,lo[2]+z],id=p[0]+g[0]*(p[1]+g[1]*p[2]);if(r.campo.solid[id])return null;
      for(let i=0;i<4;i++)out[i]+=w*r.campo.values[id*4+i];
    }return {velocity:out.slice(0,3),speed:Math.hypot(...out.slice(0,3)),pressure:out[3]};
  }
  function compare(a,b){
    const changed=[...new Set([...Object.keys(a.settings),...Object.keys(b.settings)])].filter(k=>JSON.stringify(a.settings[k])!==JSON.stringify(b.settings[k]));
    const sameTime=Math.abs(a.diagnostico.time-b.diagnostico.time)<1e-7,sameChamber=JSON.stringify(a.settings.chamber)===JSON.stringify(b.settings.chamber);
    const reasons=[];if(a.estado_ejecucion!=='done'||b.estado_ejecucion!=='done')reasons.push('Hay un resultado parcial.');if(!sameTime)reasons.push('Los tiempos finales son distintos.');if(!sameChamber)reasons.push('Las cámaras son distintas.');
    const fa=a.diagnostico.pressureForceN,fb=b.diagnostico.pressureForceN;
    const loads=fa.map((v,i)=>({a:v,b:fb[i],delta:fb[i]-v,relativePercent:Math.abs(v)>1e-10?100*(fb[i]-v)/Math.abs(v):null}));
    const probes=sameChamber?[.25,.5,.85].map(f=>{const pointMM=[a.settings.chamber[0]*f,a.settings.chamber[1]/2,a.settings.chamber[2]*.85],pa=sample(a,pointMM),pb=sample(b,pointMM);return{pointMM,a:pa,b:pb,speedDelta:pa&&pb?pb.speed-pa.speed:null}}):[];
    const sourceSame=Math.abs((a.diagnostico.sourceRadiusMM??1.6*Math.max(...a.diagnostico.spacingMM))-(b.diagnostico.sourceRadiusMM??1.6*Math.max(...b.diagnostico.spacingMM)))<1e-7;
    if(!sourceSame)reasons.push('El radio de la fuente cambia entre casos.');
    const summary=r=>{
      const settings={...r.settings};if(settings.mesh)settings.mesh={name:settings.mesh.name,source:settings.mesh.source,dimensions:settings.car,triangleCount:settings.mesh.triangles.length/9,closureChecked:true};
      return {revision:r.revision,phase:r.estado_ejecucion,time:r.diagnostico.time,grid:r.campo.grid,sourceRadiusMM:r.diagnostico.sourceRadiusMM??1.6*Math.max(...r.diagnostico.spacingMM),settings};
    };
    const particles=['depositedCar','depositedWall','exited','active'].map(key=>{
      const pa=a.diagnostico.particles,pb=b.diagnostico.particles,va=pa.emitted?100*pa[key]/pa.emitted:null,vb=pb.emitted?100*pb[key]/pb.emitted:null;
      return {event:key,countA:pa[key],countB:pb[key],emittedA:pa.emitted,emittedB:pb.emitted,percentA:va,percentB:vb,deltaPercentagePoints:va!==null&&vb!==null?vb-va:null};
    });
    return {changed,sameTime,sameChamber,sourceSame,paired:reasons.length===0,reasons,cases:{a:summary(a),b:summary(b)},loads,probes,particles,physicalValidation:false,meshConvergenceDemonstrated:false};
  }
  root.GTWIND_CASES={validateResult,sample,compare};if(typeof module!=='undefined'&&module.exports)module.exports=root.GTWIND_CASES;
})(typeof globalThis!=='undefined'?globalThis:this);
