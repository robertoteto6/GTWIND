/* Pure inspection of already computed fields and trajectories; SI internally. */
'use strict';
(function(root){
  const axes={side:1,top:2,front:0};
  function plane(data,view,requestedMM){
    const axis=axes[view];if(axis===undefined)return null;
    const cells=data.metrics.grid[axis],spacingMM=data.settings.chamber[axis]/cells;
    const requested=Number.isFinite(requestedMM)?requestedMM:data.settings.nozzle[axis];
    const index=Math.max(0,Math.min(cells-1,Math.floor(requested/spacingMM)));
    return {axis,index,cells,spacingMM,centerMM:(index+.5)*spacingMM};
  }
  function clipSegment(a,b,axis,center,halfWidth){
    let lo=0,hi=1;
    if(axis!==null&&axis!==undefined){
      const d=b[axis]-a[axis],min=center-halfWidth,max=center+halfWidth;
      if(Math.abs(d)<1e-15){if(a[axis]<min||a[axis]>max)return null}
      else{const t0=(min-a[axis])/d,t1=(max-a[axis])/d;lo=Math.max(0,Math.min(t0,t1));hi=Math.min(1,Math.max(t0,t1));if(lo>hi)return null}
    }
    return {a:a.map((v,i)=>v+(b[i]-v)*lo),b:a.map((v,i)=>v+(b[i]-v)*hi),lo,hi};
  }
  function traces(data,completed,options={}){
    const time=data.metrics.time,filter=options.filter||'all',band=options.band||null,entries=[],seen=new Set();
    const inBand=p=>!band||Math.abs(p[band.axis]-band.center)<=band.halfWidth+1e-12;
    const add=(trace,event,active)=>{
      if(seen.has(trace.id)||filter!=='all'&&filter!==event)return;seen.add(trace.id);
      const points=trace.trail.slice(),times=trace.trailTimes.slice();
      if(active){if(times[0]>time+1e-9)return;points.push(trace.pos);times.push(time)}
      else if(times.at(-1)>time+1e-9)return;
      const segments=[];for(let i=1;i<points.length;i++){
        if(times[i]>time+1e-9)break;
        const clipped=clipSegment(points[i-1],points[i],band?.axis,band?.center,band?.halfWidth);if(!clipped)continue;
        const dt=times[i]-times[i-1];segments.push({...clipped,timeA:times[i-1]+dt*clipped.lo,timeB:times[i-1]+dt*clipped.hi});
      }
      const point=points.at(-1),visiblePoint=inBand(point)?point:null;
      if(segments.length||visiblePoint)entries.push({id:trace.id,event,segments,point:visiblePoint,pointTime:times.at(-1)});
    };
    for(const p of data.particles)add(p,'activa',true);
    if(options.showCompleted!==false)for(const p of completed)add(p,p.event,false);
    return entries;
  }
  function cellValue(data,i,j,k,mode){
    if(!data.cells)return null;
    const g=data.metrics.grid,idx=(x,y,z)=>x+g[0]*(y+g[1]*z),id=idx(i,j,k);
    if(data.solid[id])return null;
    if(mode==='pressure')return data.cells[id*4+3];
    if(mode==='speed')return Math.hypot(...data.cells.subarray(id*4,id*4+3));
    if(mode!=='vorticity')return null;
    const point=[i,j,k],h=data.settings.chamber.map((v,a)=>v/1000/g[a]);
    const derivative=(axis,component)=>{
      const lo=point.slice(),hi=point.slice();lo[axis]--;hi[axis]++;
      const fluid=p=>p.every((v,a)=>v>=0&&v<g[a])&&!data.solid[idx(...p)];
      const left=fluid(lo),right=fluid(hi),center=data.cells[id*4+component];
      if(left&&right)return (data.cells[idx(...hi)*4+component]-data.cells[idx(...lo)*4+component])/(2*h[axis]);
      if(right)return (data.cells[idx(...hi)*4+component]-center)/h[axis];
      if(left)return (center-data.cells[idx(...lo)*4+component])/h[axis];
      return null;
    };
    const d=[derivative(1,2),derivative(2,1),derivative(2,0),derivative(0,2),derivative(0,1),derivative(1,0)];
    return d.some(v=>v===null)?null:Math.hypot(d[0]-d[1],d[2]-d[3],d[4]-d[5]);
  }
  function slice(data,cut,mode){
    const horizontal=cut.axis===0?1:0,vertical=cut.axis===2?1:2,g=data.metrics.grid,values=[];let max=0,missing=0;
    for(let row=0;row<g[vertical];row++)for(let col=0;col<g[horizontal];col++){
      const p=[0,0,0];p[cut.axis]=cut.index;p[horizontal]=col;p[vertical]=row;
      const id=p[0]+g[0]*(p[1]+g[1]*p[2]),value=cellValue(data,...p,mode);
      if(value!==null)max=Math.max(max,Math.abs(value));else if(!data.solid[id]&&data.cells&&mode!=='none')missing++;
      values.push({col,row,solid:!!data.solid[id],value});
    }
    return {horizontal,vertical,columns:g[horizontal],rows:g[vertical],values,max,missing};
  }
  root.GTWIND_INSPECT={plane,clipSegment,traces,cellValue,slice};
  if(typeof module!=='undefined'&&module.exports)module.exports=root.GTWIND_INSPECT;
})(typeof globalThis!=='undefined'?globalThis:this);
