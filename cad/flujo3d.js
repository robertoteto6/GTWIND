/* GTWIND A5: exploratory 3-D incompressible MAC solver, SI units.
 * Physical viscosity + first-order semi-Lagrangian advection, pressure PCG.
 * No turbulence closure, vorticity confinement, or invented streamline curves.
 * Geometry is voxelised. Wall-normal impermeability is exact on blocked faces;
 * tangential zero-velocity ghost values approximate stationary no-slip walls.
 * The unresolved nozzle is a conservative regularised volume/momentum source.
 */
'use strict';
(function(root){
const finite=(x,name,lo,hi)=>{if(typeof x!=='number'||!Number.isFinite(x)||x<lo||x>hi)throw Error(name+': valor fuera de rango');return x};
const PROFILE=[[0,.27,.19,.30],[.12,.44,.17,.38],[.28,.46,.17,.43],[.43,.46,.17,.94],[.60,.46,.17,.96],[.77,.48,.17,.58],[.95,.46,.17,.48],[1,.39,.19,.44]];
function validate(s){
  if(!s||typeof s!=='object')throw Error('Configuración inválida');for(const k of ['withCar','wing'])if(typeof s[k]!=='boolean')throw Error(k+': se espera un booleano');
  ['chamber','car'].forEach(k=>{if(!Array.isArray(s[k])||s[k].length!==3)throw Error(k+': se esperan tres medidas');s[k].forEach(x=>finite(x,k,1,1000))});
  for(const [k,lo,hi] of [['u',.05,1],['v',.01,2],['rho',.1,10],['mu',1e-7,.001],['nx',20,96],['front',0,1000],['offset',-500,500],['base',0,100],['yaw',-30,30],['jetyaw',-60,60],['jetpitch',-60,60],['diameter',1,6],['droplet',0,30],['duration',.1,10],['warmup',0,3]])finite(s[k],k,lo,hi);
  for(const [key,lo,hi] of [['dtScale',.25,1],['sourceRadiusMM',5,50]])if(s[key]!==undefined)finite(s[key],key,lo,hi);
  if(!Number.isInteger(s.nx))throw Error('nx debe ser entero');
  if(!Array.isArray(s.nozzle)||s.nozzle.length!==3)throw Error('Posición de boquilla incompleta');
  s.nozzle.forEach((x,i)=>finite(x,'boquilla',0,s.chamber[i]));
  const t=s.yaw*Math.PI/180,lr=s.car[0]*Math.abs(Math.cos(t))+s.car[1]*Math.abs(Math.sin(t)),wr=s.car[1]*Math.abs(Math.cos(t))+s.car[0]*Math.abs(Math.sin(t)),cx=s.front+s.car[0]/2,cy=s.chamber[1]/2+s.offset;
  if(s.withCar&&(cx-lr/2<0||cx+lr/2>s.chamber[0]||cy-wr/2<0||cy+wr/2>s.chamber[1]||s.base+s.car[2]>s.chamber[2]))throw Error('El coche girado sale de la cámara. Corrige posición, giro o medidas.');
  if(s.profile){if(!Array.isArray(s.profile)||s.profile.length<2||s.profile.length>256)throw Error('Perfil incompleto');let previous=-1;for(const row of s.profile){if(!Array.isArray(row)||row.length!==4)throw Error('Sección de perfil inválida');row.forEach(x=>finite(x,'perfil',0,1));if(row[0]<=previous||row[1]>.5||row[2]>=row[3])throw Error('Perfil inválido');previous=row[0]}if(s.profile[0][0]!==0||previous!==1)throw Error('El perfil debe cubrir 0–1');}
  if(s.mesh){if(!Array.isArray(s.mesh.triangles)||s.mesh.triangles.length<36||s.mesh.triangles.length>180000||s.mesh.triangles.length%9)throw Error('Malla inválida');if(s.mesh.closureChecked!==true)throw Error('La malla debe superar la comprobación de cierre STL');s.mesh.triangles.forEach((x,i)=>finite(x,'vértice STL',0,s.car[i%3]+1e-6));}
}
function parseSTL(buffer,scale=1){
  finite(scale,'Escala STL',.0001,1000);const view=new DataView(buffer),values=[];
  const count=buffer.byteLength>=84?view.getUint32(80,true):0;
  if(count>0&&84+50*count===buffer.byteLength){if(count>20000)throw Error('Máximo 20.000 triángulos; simplifica la malla antes de importarla.');for(let i=0;i<count;i++)for(let j=0;j<9;j++)values.push(view.getFloat32(84+i*50+12+j*4,true)*scale)}
  else{const text=new TextDecoder().decode(buffer);const rx=/vertex\s+([^\s]+)\s+([^\s]+)\s+([^\s]+)/gi;let m;while((m=rx.exec(text))){values.push(Number(m[1])*scale,Number(m[2])*scale,Number(m[3])*scale);if(values.length>180000)throw Error('Máximo 20.000 triángulos.')}}
  if(!values.length||values.length%9)throw Error('STL sin triángulos completos.');
  const low=[Infinity,Infinity,Infinity],high=[-Infinity,-Infinity,-Infinity];values.forEach((x,i)=>{finite(x,'vértice',-100000,100000);low[i%3]=Math.min(low[i%3],x);high[i%3]=Math.max(high[i%3],x)});
  const dims=low.map((x,i)=>high[i]-x);dims.forEach(x=>finite(x,'Dimensión STL en mm',1,1000));
  const tolerance=Math.max(...dims)*1e-7,edges=new Map();const key=(i)=>[0,1,2].map(j=>Math.round((values[i+j]-low[j])/tolerance)).join(',');
  for(let i=0;i<values.length;i+=9){const keys=[key(i),key(i+3),key(i+6)];if(new Set(keys).size!==3)throw Error('STL con triángulos degenerados.');const a=values.slice(i,i+3),b=values.slice(i+3,i+6),c=values.slice(i+6,i+9),ab=b.map((x,j)=>x-a[j]),ac=c.map((x,j)=>x-a[j]);if(Math.hypot(ab[1]*ac[2]-ab[2]*ac[1],ab[2]*ac[0]-ab[0]*ac[2],ab[0]*ac[1]-ab[1]*ac[0])<tolerance*tolerance)throw Error('STL con caras de área nula.');for(let j=0;j<3;j++){const e=[keys[j],keys[(j+1)%3]].sort().join('|');edges.set(e,(edges.get(e)||0)+1)}}
  if([...edges.values()].some(n=>n!==2))throw Error('El STL no es cerrado o tiene aristas no manifold. Repara la malla.');
  return{triangles:values.map((x,i)=>x-low[i%3]),dimensions:dims,triangleCount:values.length/9,closureChecked:true};
}
function meshContains(triangles,x,y,z){
  // Parity ray in +x with tiny deterministic displacement to avoid shared edges.
  y+=1.357e-8;z+=2.791e-8;const hits=[];
  for(let i=0;i<triangles.length;i+=9){const ax=triangles[i],ay=triangles[i+1],az=triangles[i+2],by=triangles[i+4]-ay,bz=triangles[i+5]-az,cy=triangles[i+7]-ay,cz=triangles[i+8]-az,det=by*cz-bz*cy;if(Math.abs(det)<1e-14)continue;const yy=y-ay,zz=z-az,u=(yy*cz-zz*cy)/det,v=(by*zz-bz*yy)/det;if(u<0||v<0||u+v>1)continue;const hit=ax+u*(triangles[i+3]-ax)+v*(triangles[i+6]-ax);if(hit>=x)hits.push(hit)}
  hits.sort((a,b)=>a-b);let n=0,last=-Infinity;for(const hit of hits)if(hit-last>1e-7){n++;last=hit}return n%2===1;
}
function bodyContains(s,world){
  if(!s.withCar)return false;const t=s.yaw*Math.PI/180,dx=world[0]*1000-(s.front+s.car[0]/2),dy=world[1]*1000-(s.chamber[1]/2+s.offset),x=Math.cos(t)*dx+Math.sin(t)*dy+s.car[0]/2,y=-Math.sin(t)*dx+Math.cos(t)*dy,z=world[2]*1000-s.base,[L,W,H]=s.car;
  if(x<0||x>L||Math.abs(y)>W/2||z<0||z>H)return false;
  if(s.mesh)return meshContains(s.mesh.triangles,x,y+W/2,z);
  const p=s.profile||PROFILE,xx=x/L;let row=p[p.length-1];for(let i=1;i<p.length;i++)if(xx<=p[i][0]){const a=p[i-1],b=p[i],f=(xx-a[0])/(b[0]-a[0]);row=a.map((v,j)=>v+(b[j]-v)*f);break}
  if(Math.abs(y)<=row[1]*W&&z>=row[2]*H&&z<=row[3]*H)return true;
  // Wheels, approximate mirrors, and optional stationary rear wing.
  for(const wheelX of [.20,.78])if((x-wheelX*L)**2+(z-.22*H)**2<=(.22*H)**2&&Math.abs(y)>=.34*W&&Math.abs(y)<=.49*W)return true;
  if(x>=.35*L&&x<=.40*L&&Math.abs(y)>=.42*W&&z>=.59*H&&z<=.69*H)return true;
  if(s.wing&&((x>=.88*L&&x<=.96*L&&Math.abs(y)<=.47*W&&z>=.93*H)||(x>=.90*L&&x<=.92*L&&Math.abs(y)>=.25*W&&Math.abs(y)<=.29*W&&z>=.50*H&&z<=.94*H)))return true;
  return false;
}
class Flow {
  constructor(settings){
    validate(settings);this.s=JSON.parse(JSON.stringify(settings));this.nx=settings.nx;this.ny=Math.max(6,Math.ceil(this.nx*settings.chamber[1]/settings.chamber[0]));this.nz=Math.max(6,Math.ceil(this.nx*settings.chamber[2]/settings.chamber[0]));const [nx,ny,nz]=[this.nx,this.ny,this.nz];this.n=nx*ny*nz;if(this.n>200000)throw Error('Malla demasiado grande para el navegador.');this.size=settings.chamber.map(x=>x/1000);this.h=this.size.map((x,i)=>x/[nx,ny,nz][i]);this.solid=new Uint8Array(this.n);this.featureWarnings=[];this.time=0;this.steps=0;this.seed=1731;this.particles=[];this.completed=[];this.slipReMax=0;this.counts={emitted:0,depositedCar:0,depositedWall:0,exited:0};this.emissionCredit=0;this.nu=settings.mu/settings.rho;
    for(let k=0;k<nz;k++)for(let j=0;j<ny;j++)for(let i=0;i<nx;i++)this.solid[this.idx(i,j,k)]=bodyContains(this.s,[(i+.5)*this.h[0],(j+.5)*this.h[1],(k+.5)*this.h[2]])?1:0;
    if(settings.withCar&&settings.wing&&!settings.mesh){let bladeCells=0;const t=settings.yaw*Math.PI/180,[L,W,H]=settings.car;for(let k=0;k<nz;k++)for(let j=0;j<ny;j++)for(let i=0;i<nx;i++){if(!this.solid[this.idx(i,j,k)])continue;const dx=(i+.5)*this.h[0]*1000-(settings.front+L/2),dy=(j+.5)*this.h[1]*1000-(settings.chamber[1]/2+settings.offset),x=Math.cos(t)*dx+Math.sin(t)*dy+L/2,y=-Math.sin(t)*dx+Math.cos(t)*dy,z=(k+.5)*this.h[2]*1000-settings.base;if(x>=.88*L&&x<=.96*L&&Math.abs(y)<=.47*W&&z>=.93*H&&z<=H)bladeCells++}if(!bladeCells)this.featureWarnings.push('La placa del ala no ocupa celdas a esta resolución: su efecto no está calculado.');}
    // Seal disconnected fluid pockets: pressure must have a route to the outlet.
    const visited=new Uint8Array(this.n),queue=new Int32Array(this.n);let head=0,tail=0;for(let k=0;k<nz;k++)for(let j=0;j<ny;j++){const id=this.idx(nx-1,j,k);if(!this.solid[id]){queue[tail++]=id;visited[id]=1}}
    while(head<tail){const id=queue[head++],i=id%nx,j=Math.floor(id/nx)%ny,k=Math.floor(id/(nx*ny));for(const [a,b,c] of [[i-1,j,k],[i+1,j,k],[i,j-1,k],[i,j+1,k],[i,j,k-1],[i,j,k+1]])if(a>=0&&a<nx&&b>=0&&b<ny&&c>=0&&c<nz){const q=this.idx(a,b,c);if(!this.solid[q]&&!visited[q]){visited[q]=1;queue[tail++]=q}}}
    if(settings.withCar&&!this.solid.some(v=>v))throw Error('La geometría no ocupa celdas: aumenta resolución o revisa su tamaño.');
    this.sealed=0;for(let id=0;id<this.n;id++)if(!this.solid[id]&&!visited[id]){this.solid[id]=1;this.sealed++}
    if(tail===0)throw Error('No hay paso de aire hasta la salida.');
    this.faces=[{dims:[nx+1,ny,nz],offset:[0,.5,.5]},{dims:[nx,ny+1,nz],offset:[.5,0,.5]},{dims:[nx,ny,nz+1],offset:[.5,.5,0]}].map((f,axis)=>{const len=f.dims.reduce((a,b)=>a*b,1);return{...f,axis,data:new Float32Array(len),temp:new Float32Array(len),mask:new Uint8Array(len)}});
    this.edges=new Int32Array(this.n*6).fill(-1);this.diag=new Float64Array(this.n);this.pressure=new Float64Array(this.n);this.r=new Float64Array(this.n);this.z=new Float64Array(this.n);this.d=new Float64Array(this.n);this.ad=new Float64Array(this.n);this.b=new Float64Array(this.n);
    for(let k=0;k<nz;k++)for(let j=0;j<ny;j++)for(let i=0;i<nx;i++){const id=this.idx(i,j,k);if(this.solid[id])continue;for(let axis=0;axis<3;axis++)for(let side=0;side<2;side++){const pos=[i,j,k];pos[axis]+=side?1:-1;const w=1/this.h[axis]**2;if(pos[axis]>=0&&pos[axis]<[nx,ny,nz][axis]){const q=this.idx(...pos);if(!this.solid[q]){this.edges[id*6+2*axis+side]=q;this.diag[id]+=w}}else if(axis===0&&side===1){this.edges[id*6+1]=-2;this.diag[id]+=2*w}}}
    for(const f of this.faces){const [a,b,c]=f.dims;for(let k=0;k<c;k++)for(let j=0;j<b;j++)for(let i=0;i<a;i++){const pos=[i,j,k],left=pos.slice();left[f.axis]--;const valid=p=>p.every((v,q)=>v>=0&&v<[nx,ny,nz][q])&&!this.solid[this.idx(...p)];const id=this.fi(f,i,j,k);const normalBoundary=pos[f.axis]===0||pos[f.axis]===[nx,ny,nz][f.axis];f.mask[id]=(valid(pos)&&valid(left))||(f.axis===0&&normalBoundary&&(valid(pos)||valid(left)))?1:0;f.data[id]=f.axis===0&&f.mask[id]?settings.u:0}}
    const alpha=settings.jetyaw*Math.PI/180,beta=settings.jetpitch*Math.PI/180;this.jetDirection=[Math.cos(beta)*Math.cos(alpha),Math.cos(beta)*Math.sin(alpha),Math.sin(beta)];this.nozzle=settings.nozzle.map(x=>x/1000);if(this.isSolid(...this.nozzle))throw Error('La boquilla está dentro de un sólido de la malla. Mueve la punta o aumenta la resolución.');
    this.source=new Float64Array(this.n);this.qJet=settings.v*Math.PI*(settings.diameter/1000)**2/4;this.volume=this.h.reduce((a,b)=>a*b,1);let weight=0;const radius=settings.sourceRadiusMM!==undefined?settings.sourceRadiusMM/1000:1.6*Math.max(...this.h);this.sourceRadiusMM=radius*1000;
    for(let k=0;k<nz;k++)for(let j=0;j<ny;j++)for(let i=0;i<nx;i++){const id=this.idx(i,j,k);if(this.solid[id])continue;const rr=[i,j,k].reduce((sum,v,a)=>sum+(((v+.5)*this.h[a]-this.nozzle[a])/radius)**2,0);if(rr<1){this.source[id]=Math.exp(-3*rr);weight+=this.source[id]}}
    if(weight===0)throw Error('La fuente de aire no tiene celdas fluidas disponibles.');for(let id=0;id<this.n;id++)this.source[id]*=this.qJet/(this.volume*weight);
    this.boundaries();this.metrics={};this.project(.01);this.diagnostics();
  }
  idx(i,j,k){return i+this.nx*(j+this.ny*k)}
  fi(f,i,j,k){return i+f.dims[0]*(j+f.dims[1]*k)}
  isSolid(x,y,z){const p=[x,y,z].map((v,a)=>Math.floor(v/this.h[a]));return p.some((v,a)=>v<0||v>=[this.nx,this.ny,this.nz][a])||!!this.solid[this.idx(...p)]}
  boundaries(){const f=this.faces[0];for(let k=0;k<this.nz;k++)for(let j=0;j<this.ny;j++){const id=this.fi(f,0,j,k);f.data[id]=f.mask[id]?this.s.u:0}for(const f of this.faces)for(let id=0;id<f.data.length;id++)if(!f.mask[id])f.data[id]=0}
  sampleFace(f,x,y,z,data=f.data){const q=[x,y,z].map((v,a)=>v/this.h[a]-f.offset[a]),base=q.map(Math.floor),frac=q.map((v,a)=>v-base[a]);let value=0;
    for(let dz=0;dz<2;dz++)for(let dy=0;dy<2;dy++)for(let dx=0;dx<2;dx++){const p=[base[0]+dx,base[1]+dy,base[2]+dz];let sign=1;for(let a=0;a<3;a++){if(p[a]<0||p[a]>=f.dims[a]){if(a===0){p[a]=Math.max(0,Math.min(f.dims[a]-1,p[a]))}else{sign=-sign;p[a]=Math.max(0,Math.min(f.dims[a]-1,p[a]))}}}const w=(dx?frac[0]:1-frac[0])*(dy?frac[1]:1-frac[1])*(dz?frac[2]:1-frac[2]);value+=w*sign*data[this.fi(f,...p)]}return value;
  }
  velocity(x,y,z){return this.faces.map(f=>this.sampleFace(f,x,y,z))}
  multiply(input,output){const weights=this.h.map(x=>1/x**2);for(let id=0;id<this.n;id++){if(this.solid[id]){output[id]=0;continue}let v=this.diag[id]*input[id];for(let side=0;side<6;side++){const q=this.edges[id*6+side];if(q>=0)v-=weights[side>>1]*input[q]}output[id]=v}}
  divergence(id){const i=id%this.nx,j=Math.floor(id/this.nx)%this.ny,k=Math.floor(id/(this.nx*this.ny));let div=0;for(const f of this.faces){const p=[i,j,k],right=p.slice();right[f.axis]++;div+=(f.data[this.fi(f,...right)]-f.data[this.fi(f,...p)])/this.h[f.axis]}return div}
  project(dt){
    const {n,pressure:p,r,z,d,ad,b}=this;for(let id=0;id<n;id++)b[id]=this.solid[id]?0:(this.source[id]-this.divergence(id))/dt;
    this.multiply(p,ad);let rz=0,bnorm=0;for(let id=0;id<n;id++){r[id]=b[id]-ad[id];z[id]=this.diag[id]?r[id]/this.diag[id]:0;d[id]=z[id];rz+=r[id]*z[id];bnorm+=b[id]*b[id]}
    const threshold=Math.max(1e-18,bnorm*1e-10);let residual=r.reduce((sum,v)=>sum+v*v,0),iteration=0;
    while(residual>threshold&&iteration<240){this.multiply(d,ad);let denom=0;for(let id=0;id<n;id++)denom+=d[id]*ad[id];if(!(denom>1e-30))break;const alpha=rz/denom;residual=0;let next=0;for(let id=0;id<n;id++){p[id]+=alpha*d[id];r[id]-=alpha*ad[id];z[id]=this.diag[id]?r[id]/this.diag[id]:0;next+=r[id]*z[id];residual+=r[id]*r[id]}const beta=rz?next/rz:0;for(let id=0;id<n;id++)d[id]=z[id]+beta*d[id];rz=next;iteration++}
    for(const f of this.faces){const [a,b,c]=f.dims;for(let k=0;k<c;k++)for(let j=0;j<b;j++)for(let i=0;i<a;i++){const id=this.fi(f,i,j,k);if(!f.mask[id])continue;const right=[i,j,k],left=right.slice();left[f.axis]--;if(f.axis===0&&i===0)continue;const grad=f.axis===0&&i===this.nx?-2*p[this.idx(...left)]/this.h[0]:(p[this.idx(...right)]-p[this.idx(...left)])/this.h[f.axis];f.data[id]-=dt*grad}}
    this.boundaries();this.metrics.pressureRelativeResidual=bnorm?Math.sqrt(residual/bnorm):Math.sqrt(residual);this.metrics.pressureIterations=iteration;this.metrics.pressureConverged=residual<=threshold;
  }
  advect(dt){for(const f of this.faces){const [a,b,c]=f.dims;for(let k=0;k<c;k++)for(let j=0;j<b;j++)for(let i=0;i<a;i++){const id=this.fi(f,i,j,k);if(!f.mask[id]){f.temp[id]=0;continue}if(f.axis===0&&i===0){f.temp[id]=this.s.u;continue}const pos=[i,j,k].map((v,q)=>(v+f.offset[q])*this.h[q]),vel=this.velocity(...pos),mid=pos.map((v,q)=>Math.max(0,Math.min(this.size[q],v-.5*dt*vel[q]))),vm=this.velocity(...mid),back=pos.map((v,q)=>Math.max(0,Math.min(this.size[q],v-dt*vm[q])));let value=this.sampleFace(f,...back);let lap=0;for(let axis=0;axis<3;axis++)for(const sign of [-1,1]){const q=[i,j,k];q[axis]+=sign;let neighbor;if(q[axis]<0||q[axis]>=f.dims[axis])neighbor=axis===0?f.data[id]:-f.data[id];else{const qid=this.fi(f,...q);neighbor=f.mask[qid]?f.data[qid]:-f.data[id]}lap+=(neighbor-f.data[id])/this.h[axis]**2}value+=dt*this.nu*lap;const left=[i,j,k],right=left.slice();left[f.axis]--;const getSource=p=>p.every((v,q)=>v>=0&&v<[this.nx,this.ny,this.nz][q])?this.source[this.idx(...p)]:0;const rate=.5*(getSource(left)+getSource(right));value+=dt*rate*(this.s.v*this.jetDirection[f.axis]-value);f.temp[id]=value}}
    for(const f of this.faces){const old=f.data;f.data=f.temp;f.temp=old}this.boundaries();
  }
  random(){this.seed=(1664525*this.seed+1013904223)>>>0;return this.seed/4294967296}
  emit(dt){
    const end=Math.min(this.time+dt,this.s.warmup+this.s.duration);
    while(this.s.warmup+(this.counts.emitted+1)/180<=end+1e-12){
      const birthTime=this.s.warmup+(this.counts.emitted+1)/180;
      const radius=this.s.diameter/2000*Math.sqrt(this.random()),angle=2*Math.PI*this.random(),dir=this.jetDirection,ref=Math.abs(dir[2])<.9?[0,0,1]:[0,1,0],cross=[dir[1]*ref[2]-dir[2]*ref[1],dir[2]*ref[0]-dir[0]*ref[2],dir[0]*ref[1]-dir[1]*ref[0]],norm=Math.hypot(...cross),a=cross.map(v=>v/norm),b=[dir[1]*a[2]-dir[2]*a[1],dir[2]*a[0]-dir[0]*a[2],dir[0]*a[1]-dir[1]*a[0]],pos=this.nozzle.map((v,i)=>v+radius*(Math.cos(angle)*a[i]+Math.sin(angle)*b[i]));
      this.counts.emitted++;
      if(this.isSolid(...pos)){const outside=pos.some((v,i)=>v<0||v>=this.size[i]);if(outside)this.counts.depositedWall++;else this.counts.depositedCar++;this.completed.push({id:this.counts.emitted,event:outside?'pared':'coche',trail:[pos.slice()],trailTimes:[birthTime]});continue}
      this.particles.push({id:this.counts.emitted,birthTime,pos,vel:dir.map(v=>v*this.s.v),age:0,trail:[pos.slice()],trailTimes:[birthTime]});
    }
  }
  static dropletStep(pos,vel,air,diameter,mu,rho,dt){const tau=1000*(diameter*1e-6)**2/(18*mu);if(diameter===0)return{pos:pos.map((v,i)=>v+dt*air[i]),vel:air.slice()};const gravity=9.80665*(1-rho/1000),eq=air.map((v,i)=>v-(i===2?gravity*tau:0)),factor=-Math.expm1(-dt/tau);return{pos:pos.map((v,i)=>v+eq[i]*dt+(vel[i]-eq[i])*tau*factor),vel:vel.map((v,i)=>eq[i]+(v-eq[i])*(1-factor))}}
  moveParticles(stepDt){const alive=[];for(const p of this.particles){const start=Math.max(this.time,p.birthTime??this.time),dt=Math.max(0,this.time+stepDt-start);const air=this.velocity(...p.pos),mid=p.pos.map((v,i)=>Math.max(0,Math.min(this.size[i],v+.5*dt*air[i]))),airMid=this.velocity(...mid),next=Flow.dropletStep(p.pos,p.vel,airMid,this.s.droplet,this.s.mu,this.s.rho,dt),distance=Math.hypot(...next.pos.map((v,i)=>v-p.pos[i])),samples=Math.max(1,Math.ceil(distance/(.3*Math.min(...this.h))));this.slipReMax=Math.max(this.slipReMax,this.s.rho*Math.hypot(...p.vel.map((v,i)=>v-air[i]))*this.s.droplet*1e-6/this.s.mu);let removed=false,event=null,contact=null,contactTime=0;for(let n=1;n<=samples;n++){const q=p.pos.map((v,i)=>v+(next.pos[i]-v)*n/samples);if(q[0]>=this.size[0]){this.counts.exited++;removed=true;event='sortie';contact=q;contactTime=start+dt*n/samples;break}if(q.some((v,i)=>v<0||v>=this.size[i])){this.counts.depositedWall++;removed=true;event='paroi';contact=q;contactTime=start+dt*n/samples;break}if(this.isSolid(...q)){this.counts.depositedCar++;removed=true;event='coche';contact=q;contactTime=start+dt*n/samples;break}}if(removed){p.trail.push(contact);p.trailTimes.push(contactTime);this.completed.push({id:p.id,event:event==='sortie'?'salida':event==='paroi'?'pared':'coche',trail:p.trail,trailTimes:p.trailTimes})}else{p.pos=next.pos;p.vel=next.vel;p.age+=dt;if(p.trail.length===0||p.age-p.trailTime>.04||p.trailTime===undefined){p.trail.push(p.pos.slice());p.trailTimes.push(start+dt);p.trailTime=p.age;if(p.trail.length>80){p.trail.shift();p.trailTimes.shift()}}alive.push(p)}}this.particles=alive}
  diagnostics(){let qIn=0,qOut=0,error=0,maxSpeed=0,maxDiv=0,pressureForce=[0,0,0],pressureMax=-Infinity,pressureMin=Infinity,vorticityMax=0;const fx=this.faces[0];for(let k=0;k<this.nz;k++)for(let j=0;j<this.ny;j++){qIn+=fx.data[this.fi(fx,0,j,k)]*this.h[1]*this.h[2];qOut+=fx.data[this.fi(fx,this.nx,j,k)]*this.h[1]*this.h[2]}
    let fluid=0;for(let id=0;id<this.n;id++)if(!this.solid[id]){fluid++;const div=this.divergence(id)-this.source[id];error+=div*div;maxDiv=Math.max(maxDiv,Math.abs(div));const p=this.pressure[id]*this.s.rho;pressureMax=Math.max(pressureMax,p);pressureMin=Math.min(pressureMin,p);const i=id%this.nx,j=Math.floor(id/this.nx)%this.ny,k=Math.floor(id/(this.nx*this.ny));for(let side=0;side<6;side++)if(this.edges[id*6+side]===-1){const axis=side>>1,q=[i,j,k];q[axis]+=side%2?1:-1;if(q.every((v,a)=>v>=0&&v<[this.nx,this.ny,this.nz][a])&&this.solid[this.idx(...q)])pressureForce[axis]+=(side%2?1:-1)*p*this.volume/this.h[axis]}}
    for(const f of this.faces)for(const value of f.data){if(!Number.isFinite(value))throw Error('Campo no finito; se ha detenido la simulación.');maxSpeed=Math.max(maxSpeed,Math.abs(value))}
    // Central-difference curl is diagnostic, without artificial confinement.
    for(let k=1;k<this.nz-1;k+=2)for(let j=1;j<this.ny-1;j+=2)for(let i=1;i<this.nx-1;i+=2){if(this.solid[this.idx(i,j,k)])continue;const point=[i,j,k].map((v,a)=>(v+.5)*this.h[a]),der=[];for(let axis=0;axis<3;axis++){const a=point.slice(),b=point.slice();a[axis]+=this.h[axis];b[axis]-=this.h[axis];const va=this.velocity(...a),vb=this.velocity(...b);der[axis]=va.map((v,q)=>(v-vb[q])/(2*this.h[axis]))}vorticityMax=Math.max(vorticityMax,Math.hypot(der[1][2]-der[2][1],der[2][0]-der[0][2],der[0][1]-der[1][0]))}
    Object.assign(this.metrics,{time:this.time,steps:this.steps,grid:[this.nx,this.ny,this.nz],spacingMM:this.h.map(x=>x*1000),fluidCells:fluid,solidCells:this.n-fluid,sealedCells:this.sealed,qIn,qOut,qJet:this.qJet,massRelativeError:Math.abs(qOut-qIn-this.qJet)/(qIn+this.qJet),divergenceRMS:Math.sqrt(error/fluid),divergenceMax:maxDiv,maxComponentSpeed:maxSpeed,pressureRangePa:[pressureMin,pressureMax],pressureForceN:pressureForce,vorticityMax,particles:{...this.counts,active:this.particles.length},reynolds:this.s.rho*this.s.u*this.s.car[0]/1000/this.s.mu,dt:this.lastDt||0,particleSlipReMax:this.slipReMax,geometryWarnings:this.featureWarnings,vorticityRangeScope:'Máximo muestreado cada dos celdas; escala visual saturada',sourceRadiusMM:this.sourceRadiusMM,dtScale:this.s.dtScale??1,physicalValidation:false});return this.metrics;
  }
  step(){let speed=Math.max(this.s.u,this.s.v,.05);for(const f of this.faces)for(const v of f.data)speed=Math.max(speed,Math.abs(v));const dt=Math.min((this.s.dtScale??1)*Math.min(.02,.40*Math.min(...this.h)/speed,.12/(this.nu*this.h.reduce((sum,x)=>sum+1/x**2,0))),this.s.warmup+this.s.duration-this.time);if(dt<=1e-9)return false;if(this.steps>=5000)throw Error('Límite de 5.000 pasos: reduce duración o velocidad.');this.lastDt=dt;this.advect(dt);this.project(dt);this.emit(dt);this.moveParticles(dt);this.time+=dt;this.steps++;return true}
  snapshot(){this.diagnostics();const cells=new Float32Array(this.n*4);for(let k=0;k<this.nz;k++)for(let j=0;j<this.ny;j++)for(let i=0;i<this.nx;i++){const id=this.idx(i,j,k);if(this.solid[id])continue;const point=[i,j,k].map((v,a)=>(v+.5)*this.h[a]),v=this.velocity(...point);cells.set([...v,this.pressure[id]*this.s.rho],id*4)}return{metrics:{...this.metrics},solid:this.solid.slice(),cells,particles:this.particles.map(p=>({id:p.id,pos:p.pos.slice(),trail:p.trail.map(v=>v.slice()),trailTimes:p.trailTimes.slice()})),settings:this.s}}
}
root.GTWIND_FLOW={Flow,parseSTL,bodyContains,meshContains,validate,PROFILE};if(typeof module!=='undefined'&&module.exports)module.exports=root.GTWIND_FLOW;
})(typeof globalThis!=='undefined'?globalThis:this);
