/* A11: simultaneous, conservative sources on the existing exploratory MAC solver.
 * M12 registration is supplied by simulacion_m12_a9.py. Historical Flow is intact.
 * All flow fields use SI; settings use mm at the input boundary.
 */
'use strict';
(function(root){
const base=typeof module!=='undefined'&&module.exports?require('./flujo3d.js'):root.GTWIND_FLOW;
function validateDirection(d){
  if(!Array.isArray(d)||d.length!==3||d.some(v=>typeof v!=='number'||!Number.isFinite(v))||
     Math.abs(Math.hypot(...d)-1)>1e-10||d[0]<=0)throw Error('Dirección propuesta inválida');
  if(Math.acos(Math.min(1,d[0]))>Math.PI/6+1e-10)throw Error('Orientación fuera de estudio ±30°');
}
function diskOffset(direction,radius,angle){
  validateDirection(direction);
  const ref=Math.abs(direction[2])<.9?[0,0,1]:[0,1,0];
  const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
  const normal=cross(ref,direction),norm=Math.hypot(...normal),a=normal.map(v=>v/norm),b=cross(direction,a);
  return a.map((v,i)=>radius*(Math.cos(angle)*v+Math.sin(angle)*b[i]));
}
function validateJets(settings){
  if(!Array.isArray(settings.jets)||settings.jets.length>5)throw Error('Se esperan hasta cinco fuentes');
  let previous=0;
  for(const jet of settings.jets){
    const index=Number(String(jet.id).slice(1));
    if(!/^T[1-5]$/.test(jet.id)||index<=previous)throw Error('Orden de fuentes T1–T5 inválido');
    previous=index;
    if(jet.diameter!==2)throw Error('La punta M12 tiene interior de 2 mm; la cola no es la punta');
    if(typeof jet.v!=='number'||!Number.isFinite(jet.v)||jet.v<=0||jet.v>2)throw Error('Velocidad de fuente inválida');
    if(!Array.isArray(jet.point)||jet.point.length!==3||jet.point.some((v,a)=>typeof v!=='number'||!Number.isFinite(v)||v<=0||v>=settings.chamber[a]))throw Error('Punta fuera de cámara');
    validateDirection(jet.direction);
  }
}
class MultiFlow extends base.Flow {
  constructor(settings){
    validateJets(settings);
    super(settings);
    this.jets=structuredClone(settings.jets);
    this.byId=new Map();this.owner=new Map();
    this.source.fill(0);
    this.sourceMomentum=Array.from({length:3},()=>new Float64Array(this.n));
    this.qJet=0;
    const radius=this.sourceRadiusMM/1000;
    for(const jet of this.jets){
      jet.position=jet.point.map(v=>v/1000);
      if(this.isSolid(...jet.position))throw Error('Punta '+jet.id+' dentro de sólido voxelizado');
      jet.q=jet.v*Math.PI*(jet.diameter/1000)**2/4;
      jet.emitted=0;
      const weights=new Float64Array(this.n);let total=0;
      for(let k=0;k<this.nz;k++)for(let j=0;j<this.ny;j++)for(let i=0;i<this.nx;i++){
        const id=this.idx(i,j,k);if(this.solid[id])continue;
        const rr=[i,j,k].reduce((sum,v,a)=>sum+(((v+.5)*this.h[a]-jet.position[a])/radius)**2,0);
        if(rr<1){weights[id]=Math.exp(-3*rr);total+=weights[id]}
      }
      if(!(total>0))throw Error('Fuente '+jet.id+' sin celdas fluidas: aumentar radio o resolución');
      let integrated=0;
      for(let id=0;id<this.n;id++){
        const rate=weights[id]*jet.q/(this.volume*total);
        this.source[id]+=rate;integrated+=rate*this.volume;
        for(let axis=0;axis<3;axis++)this.sourceMomentum[axis][id]+=rate*jet.v*jet.direction[axis];
      }
      jet.integratedQ=integrated;
      this.qJet+=jet.q;this.byId.set(jet.id,jet);
    }
    // Recompute from an unprojected uniform field with the new combined source.
    this.pressure.fill(0);
    for(const f of this.faces)for(let id=0;id<f.data.length;id++)f.data[id]=f.axis===0&&f.mask[id]?settings.u:0;
    this.boundaries();this.project(.01);this.diagnostics();
  }
  advect(dt){
    for(const f of this.faces){
      const [a,b,c]=f.dims;
      for(let k=0;k<c;k++)for(let j=0;j<b;j++)for(let i=0;i<a;i++){
        const id=this.fi(f,i,j,k);
        if(!f.mask[id]){f.temp[id]=0;continue}
        if(f.axis===0&&i===0){f.temp[id]=this.s.u;continue}
        const pos=[i,j,k].map((v,q)=>(v+f.offset[q])*this.h[q]),vel=this.velocity(...pos);
        const mid=pos.map((v,q)=>Math.max(0,Math.min(this.size[q],v-.5*dt*vel[q]))),vm=this.velocity(...mid);
        const back=pos.map((v,q)=>Math.max(0,Math.min(this.size[q],v-dt*vm[q])));
        let value=this.sampleFace(f,...back),lap=0;
        for(let axis=0;axis<3;axis++)for(const sign of [-1,1]){
          const q=[i,j,k];q[axis]+=sign;let neighbor;
          if(q[axis]<0||q[axis]>=f.dims[axis])neighbor=axis===0?f.data[id]:-f.data[id];
          else{const qid=this.fi(f,...q);neighbor=f.mask[qid]?f.data[qid]:-f.data[id]}
          lap+=(neighbor-f.data[id])/this.h[axis]**2;
        }
        value+=dt*this.nu*lap;
        const left=[i,j,k],right=left.slice();left[f.axis]--;
        const sample=(p,field)=>p.every((v,q)=>v>=0&&v<[this.nx,this.ny,this.nz][q])?field[this.idx(...p)]:0;
        const rate=.5*(sample(left,this.source)+sample(right,this.source));
        const momentum=.5*(sample(left,this.sourceMomentum[f.axis])+sample(right,this.sourceMomentum[f.axis]));
        // Linear sum of the five rates and momenta, including overlapping kernels.
        f.temp[id]=value+dt*(momentum-rate*value);
      }
    }
    for(const f of this.faces){const old=f.data;f.data=f.temp;f.temp=old}
    this.boundaries();
  }
  emit(dt){
    const end=Math.min(this.time+dt,this.s.warmup+this.s.duration);
    // 36 samples/s/source: numerical samples, independent of physical droplet density.
    for(const jet of this.jets)while(this.s.warmup+(jet.emitted+1)/36<=end+1e-12){
      const birthTime=this.s.warmup+(jet.emitted+1)/36;
      const radius=jet.diameter/2000*Math.sqrt(this.random()),angle=2*Math.PI*this.random();
      const offset=diskOffset(jet.direction,radius,angle);
      const pos=jet.position.map((v,i)=>v+offset[i]);
      const id=++this.counts.emitted;jet.emitted++;this.owner.set(id,jet.id);
      if(this.isSolid(...pos)){
        this.counts.depositedCar++;
        this.completed.push({id,nozzleId:jet.id,event:'coche',trail:[pos],trailTimes:[birthTime]});continue;
      }
      this.particles.push({id,nozzleId:jet.id,birthTime,pos,vel:jet.direction.map(v=>v*jet.v),age:0,trail:[pos.slice()],trailTimes:[birthTime]});
    }
  }
  moveParticles(dt){
    super.moveParticles(dt);
    for(const p of this.completed)p.nozzleId=this.owner.get(p.id);
  }
  diagnostics(){
    const m=super.diagnostics();
    if(this.jets)m.sources=this.jets.map(j=>{
      const ended=this.completed.filter(p=>p.nozzleId===j.id);
      const particles={emitted:j.emitted,active:this.particles.filter(p=>p.nozzleId===j.id).length,
        car:ended.filter(p=>p.event==='coche').length,wall:ended.filter(p=>p.event==='pared').length,
        exited:ended.filter(p=>p.event==='salida').length};
      return{id:j.id,q_m3_s:j.q,integrated_q_m3_s:j.integratedQ,v_m_s:j.v,point_mm:j.point,direction:j.direction,particles};
    });
    m.mechanicalRevision='Orientaciones propuestas sobre caja M12; CAD pendiente';m.studyRevision='A11-C3';m.coupling='N4 → cámara; sin realimentación de presión';
    return m;
  }
  snapshot(){
    const s=super.snapshot();
    s.particles.forEach(p=>p.nozzleId=this.owner.get(p.id));
    return s;
  }
}
root.GTWIND_A11={MultiFlow,validateJets,validateDirection,diskOffset};
if(typeof module!=='undefined'&&module.exports)module.exports=root.GTWIND_A11;
})(typeof globalThis!=='undefined'?globalThis:this);
