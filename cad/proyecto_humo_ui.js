'use strict';
(function(){
  const link=cfg.integracion;if(!link)return;
  let last=null;
  $('revision-tag').textContent=cfg.metadata.revision+' · enlace '+link.revision_mecanica;
  $('revision-footer').textContent=cfg.metadata.revision+' · Referencia CAD '+link.revision_mecanica;
  const mechanicalSource=link.sources.find(s=>s.path.endsWith('/catalogo.json'));
  if(mechanicalSource){$('mechanical-link').href='../../'+mechanicalSource.path.replace('catalogo.json','visor-vitrina.html');$('mechanical-link').textContent='Ver montaje '+link.revision_mecanica;}
  $('notebook-shortcut').hidden=!cfg.cuaderno;
  $('project-controls').hidden=$('project-panel').hidden=false;
  const option=(select,value,text)=>{const o=document.createElement('option');o.value=value;o.textContent=text;select.append(o)};
  for(const d of link.domains)option($('project-domain'),d.id,d.name);option($('project-domain'),'unknown','Dominio importado · sin registro CAD');
  for(const n of link.nozzles)option($('project-guide'),n.id,n.name);
  for(const p of link.plans)option($('project-trial'),p.id,p.name);
  $('project-trial').value=link.plans.find(p=>p.settings.withCar&&p.settings.u===.3&&p.nozzleId==='ref_tubo_2_55').id;
  const locked=()=>!!worker||meshLoading||!!window.GTWIND_LIBRARY?.study;
  function commit(next){GTWIND_FLOW.validate(next);settings=next;sync();invalidate();$('project-action-status').textContent='Condición preparada. Calcula el recorrido o descarga su ficha.'}
  function applyGuide(id){
    if(locked())return;
    try{const s=read(),d=GTWIND_PROJECT.domain(link,s),n=link.nozzles.find(n=>n.id===id);if(!d||!n)throw Error('Primero aplica una condición del proyecto para registrar el dominio.');
      s.nozzle=n.pointCAD.map((v,i)=>v-d.originCAD[i]);s.jetyaw=s.jetpitch=0;s.diameter=link.nozzleDiameterMM;commit(s);
    }catch(e){$('project-action-status').textContent=e.message}
  }
  function layout(report){
    const svg=$('project-layout');svg.replaceChildren();const NS='http://www.w3.org/2000/svg';
    const node=(tag,attrs,text)=>{const n=document.createElementNS(NS,tag);for(const [k,v] of Object.entries(attrs))n.setAttribute(k,String(v));if(text)n.textContent=text;svg.append(n);return n};
    node('rect',{x:1,y:1,width:398,height:238,fill:'none',stroke:'#34516a'});
    const reserve=link.carReserveCAD;node('rect',{x:reserve[0][0],y:reserve[0][1],width:reserve[1][0]-reserve[0][0],height:reserve[1][1]-reserve[0][1],fill:'none',stroke:'#efc281','stroke-dasharray':'5 4'});
    if(report.domain){const d=report.domain;node('rect',{x:d.originCAD[0],y:d.originCAD[1],width:d.chamber[0],height:d.chamber[1],fill:'none',stroke:'#75e1c4'});
      if(report.car.included){const center=report.car.cadBoundsMM.center,s=report.settings,t=s.yaw*Math.PI/180,corners=[[-1,-1],[1,-1],[1,1],[-1,1]].map(([x,y])=>[center[0]+Math.cos(t)*x*s.car[0]/2-Math.sin(t)*y*s.car[1]/2,center[1]+Math.sin(t)*x*s.car[0]/2+Math.cos(t)*y*s.car[1]/2]);node('polygon',{points:corners.map(p=>p.join(',')).join(' '),fill:'#405362',stroke:report.car.insideReserve?'#8ca9b9':'#efc281'});}
    }
    for(const n of link.nozzles)node('circle',{cx:n.pointCAD[0],cy:n.pointCAD[1],r:3,fill:'#75e1c4'});
    if(report.nozzle.cadMM)node('circle',{cx:report.nozzle.cadMM[0],cy:report.nozzle.cadMM[1],r:6,fill:'none',stroke:'#ecfffb','stroke-width':2});
    node('text',{x:8,y:15,fill:'#a2b2c3','font-size':10},'CAD · mm · x → / y ↓');
  }
  function refresh(){
    for(const id of ['project-domain','project-guide','apply-guide','project-trial','apply-trial'])$(id).disabled=locked();
    try{
      const s=snapshot?.settings||read(),m=(frames[frameIndex]||snapshot)?.metrics||null,r=GTWIND_PROJECT.report(link,s,m);last=r;
      $('project-domain').value=r.domain?.id||'unknown';if(r.nozzle.guideId)$('project-guide').value=r.nozzle.guideId;
      $('project-source').textContent='Referencia '+link.revision_mecanica+' · instantánea CAD del '+cfg.metadata.fecha+'. Una salida activa por cálculo.';
      const summary=$('project-summary');summary.replaceChildren();
      for(const [label,value] of [['Caudal ideal de corriente',fmt(r.flow.bulkIdealM3H,2)+' m³/h'],['Velocidad equivalente en entrada '+link.entrySectionMM.join(' × ')+' mm',fmt(r.flow.entryEquivalentMS,3)+' m/s'],['Caudal supuesto de boquilla',fmt(r.flow.jetIdealLMin,3)+' L/min'],['Tiempo característico L/U',fmt(r.flow.nominalTransitS,2)+' s']]){const p=document.createElement('p');p.textContent=label;const strong=document.createElement('strong');strong.textContent=value;p.append(strong);summary.append(p)}
      $('project-coordinates').textContent=r.nozzle.cadMM?'Punta CAD: ['+r.nozzle.cadMM.map(v=>fmt(v,2)).join('; ')+'] mm · '+(r.nozzle.mountMatch?'coincide con '+r.nozzle.guideName+'.':'posición, diámetro o dirección distinta de las guías montadas: requiere revisar el diseño.'):'Sin conversión CAD: este dominio importado no está registrado.';
      const margin=r.car.reserveMarginsMM?Math.min(...r.car.reserveMarginsMM):null;
      $('project-fit').classList.toggle('issue',r.car.included&&r.car.insideReserve===false);
      $('project-fit').textContent=!r.car.included?'Control de cámara vacía: coche excluido.':r.car.insideReserve===null?'Reserva CAD sin registro para este dominio.':r.car.insideReserve?'La envolvente del coche cabe en la reserva CAD. Margen mínimo: '+fmt(margin,2)+' mm.':'La envolvente girada rebasa la reserva CAD en '+fmt(-margin,2)+' mm; revisa apoyos y posición antes de trasladar esta condición al montaje.';
      $('project-scope').textContent=link.modelScope+' El caudal no determina PWM/RPM ni el punto de trabajo instalado; L/U no es el tiempo de despejado. Reserva comprobada por envolvente, sin verificar colisiones con todas las piezas.';
      $('download-project-json').disabled=$('download-project-csv').disabled=false;layout(r);
    }catch(e){last=null;$('project-fit').textContent='Corrige los ajustes: '+e.message;$('download-project-json').disabled=$('download-project-csv').disabled=true}
  }
  $('project-domain').addEventListener('change',()=>{if(locked())return;try{const s=read();commit(GTWIND_PROJECT.relocate(link,s,$('project-domain').value))}catch(e){$('project-action-status').textContent=e.message;refresh()}});
  $('apply-guide').addEventListener('click',()=>applyGuide($('project-guide').value));
  $('apply-trial').addEventListener('click',()=>{if(locked())return;try{const p=link.plans.find(p=>p.id===$('project-trial').value),s=clone(p.settings),current=read();for(const key of ['nx','duration','warmup','dtScale','sourceRadiusMM'])s[key]=current[key];if(mesh){s.mesh=current.mesh;s.car=current.car}commit(s);$('case-name').value=p.id}catch(e){$('project-action-status').textContent=e.message}});
  $('download-project-json').addEventListener('click',()=>{if(last)downloadBlob(new Blob([JSON.stringify({proyecto:'GTWIND',revision:cfg.metadata.revision,tipo:'Ficha de preparación y referencia CAD',...last,ensayo_fisico_referencia:window.GTWIND_NOTEBOOK_UI?.evidence||null},null,2)+'\n'],{type:'application/json'}),'gtwind-ficha-montaje-'+cfg.metadata.revision.toLowerCase()+'.json')});
  $('download-project-csv').addEventListener('click',()=>{if(last)downloadBlob(new Blob([GTWIND_PROJECT.csv(last)],{type:'text/csv'}),'gtwind-ficha-montaje-'+cfg.metadata.revision.toLowerCase()+'.csv')});
  $('download-plan').addEventListener('click',()=>{
    const rows=[['id','control_id','salida_cad','con_coche','U_m_s','V_supuesta_m_s','punta_x_cad_mm','punta_y_cad_mm','punta_z_cad_mm','estado']];
    for(const p of link.plans){const s=p.settings,origin=link.domains[0].originCAD;rows.push([p.id,p.controlId,p.nozzleId,s.withCar,s.u,s.v,...s.nozzle.map((v,i)=>v+origin[i]),p.estado])}
    downloadBlob(new Blob([rows.map(r=>r.map(v=>'"'+String(v).replaceAll('"','""')+'"').join(',')).join('\n')+'\n'],{type:'text/csv'}),'gtwind-matriz-ensayos-'+cfg.metadata.revision.toLowerCase()+'.csv');
  });
  window.GTWIND_PROJECT_UI={refresh,applyGuide,get report(){return last}};refresh();
})();
