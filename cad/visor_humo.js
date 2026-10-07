/* View controls only: never mutate the solver or its exported results. */
'use strict';
(function(){
  const positions={side:null,top:null,front:null},colors={activa:'#ecfffb',coche:'#efc281',pared:'#ff929c',salida:'#80bfff'};
  let inspection=null,transform=null,probeInitialized=false,visible=[];
  const current=()=>frames[frameIndex]||snapshot||preview;
  function polygon(ctx,points,color){ctx.fillStyle=color;ctx.beginPath();points.forEach((p,i)=>i?ctx.lineTo(...p):ctx.moveTo(...p));ctx.closePath();ctx.fill()}
  function body(ctx,data,h,project){
    const [nx,ny,nz]=data.metrics.grid,idx=(i,j,k)=>i+nx*(j+ny*k),blocks=[];
    for(let k=0;k<nz;k++)for(let j=0;j<ny;j++)for(let i=0;i<nx;i++)if(data.solid[idx(i,j,k)])blocks.push([i,j,k]);
    blocks.sort((a,b)=>(-.45*a[0]*h[0]+.9*a[1]*h[1]+.5*a[2]*h[2])-(-.45*b[0]*h[0]+.9*b[1]*h[1]+.5*b[2]*h[2]));
    const faces=[[[0,0,0],[0,1,0],[0,1,1],[0,0,1]],[[0,1,0],[1,1,0],[1,1,1],[0,1,1]],[[0,0,1],[1,0,1],[1,1,1],[0,1,1]]];
    for(const [i,j,k] of blocks){const point=[i*h[0],j*h[1],k*h[2]],show=[i===0||!data.solid[idx(i-1,j,k)],j===ny-1||!data.solid[idx(i,j+1,k)],k===nz-1||!data.solid[idx(i,j,k+1)]];
      faces.forEach((face,a)=>{if(show[a])polygon(ctx,face.map(v=>project(point.map((x,b)=>x+v[b]*h[b]))),['#344452','#405362','#5c7583'][a])});
    }
  }
  function color(value,max,mode){
    if(value===null||mode==='none')return '#111f2c';
    const t=max?Math.max(-1,Math.min(1,value/max)):0;
    if(mode==='pressure')return t<0?`rgb(${30-35*t},${50-85*t},${65-140*t})`:`rgb(${30+190*t},${50+115*t},${65+10*t})`;
    return `rgb(${15+190*t},${35+145*t},${55+25*t})`;
  }
  function probe(data){
    if(!probeInitialized){['x','y','z'].forEach((axis,i)=>$('probe-'+axis).value=(data.settings.chamber[i]*(i===2?.85:.5)).toFixed(2));probeInitialized=true}
    ['x','y','z'].forEach((axis,i)=>$('probe-'+axis).max=data.settings.chamber[i]);
    const pointMM=['x','y','z'].map(axis=>Number($('probe-'+axis).value));
    const valid=pointMM.every((v,i)=>$('probe-'+['x','y','z'][i]).value.trim()!==''&&Number.isFinite(v)&&v>=0&&v<=data.settings.chamber[i]);
    const value=data.cells&&valid?GTWIND_CASES.sample({settings:data.settings,campo:{grid:data.metrics.grid,solid:data.solid,values:data.cells}},pointMM):null;
    $('probe-value').textContent=!valid?'Coordenadas fuera de la cámara o incompletas.':!data.cells?'Calcula o recupera un campo para consultar la sonda.':value?
      `t = ${fmt(data.metrics.time)} s · |u| = ${fmt(value.speed,4)} m/s · (ux, uy, uz) = (${value.velocity.map(v=>fmt(v,4)).join('; ')}) m/s · p = ${fmt(value.pressure,5)} Pa`:
      'Sin dato: la interpolación toca un sólido o sale de los centros de celda. Mueve la sonda.';
    return {pointMM,valid,value};
  }
  function draw(){
    const canvas=$('scene'),rect=canvas.getBoundingClientRect(),ratio=Math.min(2,devicePixelRatio||1),W=rect.width,H=rect.height;
    canvas.width=Math.round(W*ratio);canvas.height=Math.round(H*ratio);const ctx=canvas.getContext('2d');ctx.scale(ratio,ratio);ctx.fillStyle='#0c131d';ctx.fillRect(0,0,W,H);
    const data=current();transform=null;visible=[];inspection=null;$('download-inspection').disabled=!data?.cells;
    for(const id of ['slice-position','slice-nozzle','slice-only'])$(id).disabled=!data||view==='iso';$('slice-cells').disabled=!data||view==='iso'||!$('slice-only').checked;
    if(!data){ctx.fillStyle='#a2b2c3';ctx.font='13px system-ui';ctx.fillText(mesh?'STL importado: calcula para ver su forma.':'Revisa los ajustes de la cámara.',20,35);$('caption').textContent='Sin campo disponible.';$('probe-value').textContent='Calcula o recupera un campo para consultar la sonda.';return}
    const s=data.settings,g=data.metrics.grid,h=s.chamber.map((v,i)=>v/1000/g[i]),size=s.chamber.map(v=>v/1000),mode=$('field').value;
    const cut=GTWIND_INSPECT.plane(data,view,positions[view]);let project,map=null;
    if(!cut){
      $('slice-label').textContent='Elige perfil, planta o frontal';
      const scale=Math.min((W-60)/(size[0]+.5*size[1]),(H-65)/(.5*size[1]+.9*size[2]));
      project=p=>[30+scale*(p[0]+.5*p[1]),25+scale*(.9*size[2]+.5*p[1]-.9*p[2])];
      const vertices=[];for(let z=0;z<2;z++)for(let y=0;y<2;y++)for(let x=0;x<2;x++)vertices.push(project([size[0]*x,size[1]*y,size[2]*z]));
      ctx.strokeStyle='#34516a';for(let i=0;i<8;i++)for(const bit of [1,2,4])if(!(i&bit)){ctx.beginPath();ctx.moveTo(...vertices[i]);ctx.lineTo(...vertices[i|bit]);ctx.stroke()}
      body(ctx,data,h,project);
    }else{
      $('slice-position').max=cut.cells-1;$('slice-position').value=cut.index;$('slice-label').textContent=['x','y','z'][cut.axis]+' = '+fmt(cut.centerMM,2)+' mm';
      map=GTWIND_INSPECT.slice(data,cut,mode);const horizontal=size[map.horizontal],vertical=size[map.vertical],scale=Math.min((W-66)/horizontal,(H-120)/vertical),ox=(W-horizontal*scale)/2,oy=68+(H-120-vertical*scale)/2;
      const down=cut.axis===2;project=p=>[ox+p[map.horizontal]*scale,oy+(down?p[map.vertical]:vertical-p[map.vertical])*scale];
      transform={cut,horizontal:map.horizontal,vertical:map.vertical,scale,ox,oy,width:horizontal,height:vertical,down};
      for(const cell of map.values){ctx.fillStyle=cell.solid?'#637786':color(cell.value,map.max,mode);ctx.fillRect(ox+cell.col*h[map.horizontal]*scale,oy+(down?cell.row:map.rows-cell.row-1)*h[map.vertical]*scale,h[map.horizontal]*scale+.5,h[map.vertical]*scale+.5)}
      ctx.strokeStyle='#55738b';ctx.strokeRect(ox,oy,horizontal*scale,vertical*scale);ctx.fillStyle='#a2b2c3';ctx.font='11px system-ui';ctx.fillText('0',ox-5,oy+vertical*scale+19);ctx.fillText(fmt(s.chamber[map.horizontal],0)+' mm · '+['x','y','z'][map.horizontal]+' →',ox+horizontal*scale-91,oy+vertical*scale+19);ctx.fillText(['x','y','z'][map.vertical]+(down?' ↓':' ↑'),ox-29,oy+12);
      if(data.cells&&mode!=='none'){
        const x=(W-160)/2,gradient=ctx.createLinearGradient(x,0,x+160,0);gradient.addColorStop(0,mode==='pressure'?'#416ac7':'#0f2337');if(mode==='pressure')gradient.addColorStop(.5,'#1e3241');gradient.addColorStop(1,'#cdb450');ctx.fillStyle=gradient;ctx.fillRect(x,36,160,5);ctx.fillStyle='#a2b2c3';ctx.font='10px system-ui';ctx.fillText(mode==='pressure'?'-'+fmt(map.max,3):'0',x,56);
        const label=fmt(map.max,3)+(mode==='pressure'?' Pa':mode==='speed'?' m/s':' 1/s');ctx.fillText(label,x+160-ctx.measureText(label).width,56);
      }
    }
    const band=cut&&$('slice-only').checked?{axis:cut.axis,center:cut.centerMM/1000,halfWidth:cut.spacingMM*Number($('slice-cells').value)/2000}:null;
    visible=GTWIND_INSPECT.traces(data,completed,{band,filter:$('trace-filter').value,showCompleted:$('show-completed').checked});
    ctx.save();if(transform){ctx.beginPath();ctx.rect(transform.ox,transform.oy,transform.width*transform.scale,transform.height*transform.scale);ctx.clip()}
    for(const trace of visible){ctx.strokeStyle=colors[trace.event]||colors.activa;ctx.lineWidth=1.4;
      if($('show-trails').checked){ctx.globalAlpha=trace.event==='activa'?.24:.42;ctx.beginPath();for(const segment of trace.segments){ctx.moveTo(...project(segment.a));ctx.lineTo(...project(segment.b))}ctx.stroke()}
      if(trace.point){ctx.globalAlpha=.9;ctx.fillStyle=colors[trace.event]||colors.activa;ctx.beginPath();ctx.arc(...project(trace.point),trace.event==='activa'?1.4:2.6,0,2*Math.PI);ctx.fill()}
    }ctx.restore();
    const q=probe(data),markerInBand=!band||Math.abs(q.pointMM[band.axis]/1000-band.center)<=band.halfWidth;
    if(q.valid&&markerInBand){const point=project(q.pointMM.map(v=>v/1000));ctx.strokeStyle='#b2a5ff';ctx.lineWidth=1.5;ctx.beginPath();ctx.arc(...point,5,0,2*Math.PI);ctx.moveTo(point[0]-8,point[1]);ctx.lineTo(point[0]+8,point[1]);ctx.moveTo(point[0],point[1]-8);ctx.lineTo(point[0],point[1]+8);ctx.stroke()}
    const nozzleInBand=!band||Math.abs(s.nozzle[band.axis]/1000-band.center)<=band.halfWidth;
    if(nozzleInBand){ctx.fillStyle='#75e1c4';ctx.beginPath();ctx.arc(...project(s.nozzle.map(v=>v/1000)),4,0,2*Math.PI);ctx.fill()}
    ctx.fillStyle='#a2b2c3';ctx.font='11px system-ui';ctx.fillText(view==='front'?'Aire → +x, perpendicular al plano':'Aire → +x',18,22);ctx.fillText(fmt(data.metrics.time)+' s',W-68,22);$('frame-time').textContent=fmt(data.metrics.time)+' s';
    ctx.font='10px system-ui';let legendX=16;for(const [event,label] of [['activa','Activas'],['coche','Coche'],['pared','Paredes'],['salida','Salida']]){ctx.fillStyle=colors[event];ctx.fillText('● '+label,legendX,H-7);legendX+=ctx.measureText('● '+label).width+13}ctx.fillStyle='#b2a5ff';ctx.fillText('⊕ Sonda',legendX,H-7);
    const counts={activa:0,coche:0,pared:0,salida:0};for(const trace of visible)counts[trace.event]++;
    inspection={time:data.metrics.time,view,cut,band,filter:$('trace-filter').value,showCompleted:$('show-completed').checked,showLines:$('show-trails').checked,visibleCounts:counts,visibleTrajectories:visible.length,fieldMax:map?.max??null,missingFieldCells:map?.missing??0,probe:q};
    $('caption').textContent=!data.cells?'Vista previa de geometría. Calcula para consultar el campo.':
      (cut?`Corte ${['x','y','z'][cut.axis]} = ${fmt(cut.centerMM,2)} mm · ${$('field').selectedOptions[0].textContent}. `:'Geometría voxelizada y recorridos 3D. ')+
      (band?`Solo tramos dentro de ±${fmt(band.halfWidth*1000,2)} mm del plano. `:cut?'Trazas proyectadas: pueden estar fuera del plano. ':'')+
      `${visible.length} recorridos visibles · ${counts.activa} activos / ${counts.coche} coche / ${counts.pared} paredes / ${counts.salida} salida. `+
      (map?.missing?`${map.missing} celdas fluidas sin derivada disponible. `:'')+'Muestras numéricas; sin concentración óptica ni validación con vídeo.';
  }
  $('slice-position').addEventListener('input',()=>{const data=current(),cut=data&&GTWIND_INSPECT.plane(data,view,positions[view]);if(cut){positions[view]=(Number($('slice-position').value)+.5)*cut.spacingMM;draw()}});
  $('slice-nozzle').addEventListener('click',()=>{positions[view]=null;draw()});
  for(const id of ['slice-only','slice-cells','trace-filter','show-completed'])$(id).addEventListener('change',draw);
  for(const axis of ['x','y','z'])$('probe-'+axis).addEventListener('input',()=>{probeInitialized=true;draw()});
  $('scene').addEventListener('click',e=>{if(!transform)return;const rect=$('scene').getBoundingClientRect(),x=(e.clientX-rect.left-transform.ox)/transform.scale,y=(e.clientY-rect.top-transform.oy)/transform.scale;
    if(x<0||x>transform.width||y<0||y>transform.height)return;
    const point=[0,0,0];point[transform.cut.axis]=transform.cut.centerMM;point[transform.horizontal]=x*1000;point[transform.vertical]=(transform.down?y:transform.height-y)*1000;
    ['x','y','z'].forEach((axis,i)=>$('probe-'+axis).value=point[i].toFixed(3));probeInitialized=true;draw();
  });
  $('download-inspection').addEventListener('click',()=>{if(!current()?.cells||!inspection)return;
    downloadBlob(new Blob([JSON.stringify({proyecto:'GTWIND',revision:cfg.metadata.revision,tipo:'Inspección del instante y vista seleccionados',unidades:{recorridos:'m',tiempo:'s',sonda_coordenadas:'mm',velocidad:'m/s',presion:'Pa'},validacion_fisica:false,...inspection,recorridos_visibles:visible},null,2)+'\n'],{type:'application/json'}),'gtwind-inspeccion-'+cfg.metadata.revision.toLowerCase()+'.json');
  });
  window.GTWIND_VIEW={draw,get inspection(){return inspection}};draw();
})();
