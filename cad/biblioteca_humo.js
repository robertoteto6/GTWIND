/* Browser-only result library. Uses IndexedDB transactions; JSON remains portable. */
'use strict';
(function(){
  let db=null,cases=[],study=null,comparison=null,busy=true;
  const note=text=>$('library-status').textContent=text;
  const element=(tag,text)=>{const e=document.createElement(tag);if(text!==undefined)e.textContent=text;return e};
  function refreshControls(){
    const locked=!!worker||busy||!!study||meshLoading;
    if(locked)$('run').disabled=true;else try{read();$('run').disabled=false}catch{$('run').disabled=true}
    for(const id of ['result-file','study-mesh','study-time'])$(id).disabled=locked;
    $('case-name').disabled=locked;$('save-case').disabled=locked||!snapshot;
    $('case-list').querySelectorAll('button').forEach(b=>b.disabled=locked);window.GTWIND_PROJECT_UI?.refresh();window.GTWIND_NOTEBOOK_UI?.refresh();
  }
  async function transaction(mode,action){
    if(!db)return;
    await new Promise((resolve,reject)=>{const tx=db.transaction('cases',mode);tx.oncomplete=resolve;tx.onabort=()=>reject(tx.error||Error('Guardado cancelado.'));tx.onerror=()=>{};try{action(tx.objectStore('cases'))}catch(e){tx.abort();reject(e)}});
  }
  function id(){return globalThis.crypto?.randomUUID?.()||Date.now()+'-'+Math.random().toString(36).slice(2)}
  async function save(result,name){
    GTWIND_CASES.validateResult(result);if(cases.length>=8)throw Error('Biblioteca llena (8 ensayos). Elimina uno o descarga el JSON.');
    const record={id:id(),name:(name||'Ensayo '+(cases.length+1)).slice(0,80),savedAt:new Date().toISOString(),result};
    await transaction('readwrite',store=>store.add(record));cases.push(record);render();return record;
  }
  function render(){
    const a=$('compare-a').value,b=$('compare-b').value===a&&cases.length>1?'':$('compare-b').value;$('case-list').replaceChildren();
    for(const record of cases){
      const row=element('div');row.className='case-row';const info=element('div');info.append(element('strong',record.name));const r=record.result;
      info.append(element('small',r.diagnostico.grid.join(' × ')+' · '+fmt(r.diagnostico.time)+' s · '+(r.estado_ejecucion==='done'?'completo':'parcial')));
      const buttons=element('div');buttons.className='buttons';const load=element('button','Ver ensayo'),remove=element('button','Eliminar');load.type=remove.type='button';load.dataset.caseId=remove.dataset.caseId=record.id;
      load.addEventListener('click',()=>restore(r,record.name));remove.addEventListener('click',async()=>{if(worker||busy||study)return;busy=true;refreshControls();try{await transaction('readwrite',store=>store.delete(record.id));cases=cases.filter(c=>c.id!==record.id);render();note('Ensayo eliminado de la biblioteca.')}catch(e){note(e.message)}finally{busy=false;refreshControls()}});
      buttons.append(load,remove);row.append(info,buttons);$('case-list').append(row);
    }
    for(const [select,old,index] of [[$('compare-a'),a,0],[$('compare-b'),b,1]]){select.replaceChildren();for(const record of cases){const option=element('option',record.name);option.value=record.id;select.append(option)}select.value=cases.some(c=>c.id===old)?old:(cases[index]||cases[0])?.id||''}
    showComparison();refreshControls();
  }
  function restore(result,name){
    if(worker||busy||study)return;GTWIND_CASES.validateResult(result);
    settings=clone(result.settings);mesh=settings.mesh?{...settings.mesh,dimensions:settings.car.slice(),name:settings.mesh.name||'STL recuperado'}:null;
    for(const key of ['nx','dtScale'])if(![...$(key).options].some(o=>Number(o.value)===settings[key])&&settings[key]!==undefined){const option=element('option',String(settings[key])+' · importado');option.value=settings[key];$(key).append(option)}
    sync();$('mesh-source').value=settings.mesh?.source||'';$('mesh-file').value='';$('mesh-status').textContent=mesh?'STL recuperado: '+mesh.name:'Sin STL importado. Se usa la carrocería aproximada.';
    $('geometry-note').textContent=mesh?'STL recuperado con dimensiones propias; fidelidad física pendiente.':'Carrocería paramétrica supuesta; no reproduce la miniatura.';
    playing=false;phase=result.estado_ejecucion;restoredResult=clone(result);completed=clone(result.trazas_finalizadas);
    snapshot={settings,metrics:clone(result.diagnostico),solid:Uint8Array.from(result.campo.solid),cells:Float32Array.from(result.campo.values),particles:clone(result.particulas_activas)};
    frames=[snapshot];frameIndex=0;$('timeline').max=0;$('timeline').value=0;$('progress').value=snapshot.metrics.time/(settings.warmup+settings.duration);$('play').textContent='Reproducir';
    lock(false);$('download-json').disabled=$('download-csv').disabled=false;updateMetrics();api();draw();status('Recuperado: '+name+'. Campo final y trazas disponibles; sin cuadros de reproducción.');
  }
  function showComparison(){
    const a=cases.find(c=>c.id===$('compare-a').value),b=cases.find(c=>c.id===$('compare-b').value),area=$('comparison');area.replaceChildren();comparison=null;$('download-comparison').disabled=true;
    if(!a||!b||a.id===b.id){area.textContent='Elige dos ensayos diferentes para compararlos.';return}
    comparison=GTWIND_CASES.compare(a.result,b.result);$('download-comparison').disabled=false;
    area.append(element('p',comparison.paired?'Mismo tiempo y cámara. Diferencias de ajustes: '+(comparison.changed.join(', ')||'ninguna')+'.':'Comparación no emparejada: '+comparison.reasons.join(' ')+' Diferencias: '+(comparison.changed.join(', ')||'ninguna')+'.'));
    const table=element('table'),head=element('tr');['Magnitud','A','B','Δ B − A'].forEach(t=>head.append(element('th',t)));const thead=element('thead');thead.append(head);table.append(thead);const body=element('tbody');
    const row=(name,a,b,delta,d=3)=>{const tr=element('tr');[name,a===null?'—':fmt(a,d),b===null?'—':fmt(b,d),delta===null?'—':fmt(delta,d)].forEach(t=>tr.append(element('td',t)));body.append(tr)};
    comparison.loads.forEach((load,i)=>row(['Fx','Fy','Fz'][i]+' · mN',load.a*1000,load.b*1000,load.delta*1000));
    comparison.particles.forEach(p=>row(({depositedCar:'Contacto coche',depositedWall:'Contacto paredes',exited:'Salida',active:'Activas'})[p.event]+' · % de muestras',p.percentA,p.percentB,p.deltaPercentagePoints,1));
    comparison.probes.forEach(probe=>row('Sonda x='+fmt(probe.pointMM[0],1)+' mm · m/s',probe.a?.speed??null,probe.b?.speed??null,probe.speedDelta));
    table.append(body);const scroll=element('div');scroll.className='comparison-scroll';scroll.append(table);area.append(scroll);
    area.append(element('p','Sondas: y = centro de cámara; z = 85 % de altura. — indica interpolación sobre sólido o fuera de los centros de celda. Las cargas solo integran presión. Dos ensayos no demuestran convergencia ni validan el humo real.'));
  }
  function abortStudy(){if(study){study=null;note('Estudio detenido. Los ensayos completos ya guardados se conservan; el actual es parcial.');refreshControls()}}
  async function startStudy(kind){
    if(worker||busy||study||meshLoading)return;
    let base;try{base=read();if(cases.length>6)throw Error('Se necesitan dos plazas libres en la biblioteca.');}catch(e){note(e.message);return}
    const plans=kind==='mesh'?[{...base,nx:32},{...base,nx:48}]:[{...base,dtScale:1},{...base,dtScale:.5}];
    const token={kind,records:[],index:0};study=token;
    const next=()=>{if(study!==token)return;const i=token.index;const label=kind==='mesh'?'Malla '+plans[i].nx:'Paso '+(i?'mitad':'normal');note('Estudio '+(i+1)+'/2 · '+label+' · mismo radio de fuente y tiempo final.');run(plans[i],async result=>{
      if(study!==token)return;busy=true;refreshControls();try{token.records.push(await save(result,kind==='mesh'?label:'Tiempo · '+label));token.index++;if(token.index===2){study=null;$('compare-a').value=token.records[0].id;$('compare-b').value=token.records[1].id;showComparison();note('Dos ensayos completos guardados y comparados. Revisa diferencias de carga, contactos y velocidades.')}else{busy=false;next()}}catch(e){study=null;note('No se pudo guardar el estudio: '+e.message+'. Descarga el resultado actual.')}finally{busy=false;refreshControls()}})};
    next();refreshControls();
  }
  $('save-case').addEventListener('click',async()=>{if(worker||busy||study||!snapshot)return;busy=true;refreshControls();try{const record=await save(exportResult(),$('case-name').value.trim());note(record.name+' guardado'+(db?' en este navegador.':' solo durante esta sesión; descarga el JSON.'))}catch(e){note('No se pudo guardar: '+e.message)}finally{busy=false;refreshControls()}});
  $('result-file').addEventListener('change',async()=>{if(worker||busy||study)return;const file=$('result-file').files[0];if(!file)return;busy=true;refreshControls();try{if(file.size>20*1024*1024)throw Error('Máximo 20 MB por resultado.');const result=GTWIND_CASES.validateResult(JSON.parse(await file.text()));const record=await save(result,file.name.replace(/\.json$/i,'')+' · '+String(result.revision||'importado'));busy=false;restore(result,record.name);note('JSON comprobado y recuperado'+(db?'.':' en memoria; descarga para conservarlo.'))}catch(e){note('Importación rechazada: '+e.message)}finally{busy=false;$('result-file').value='';refreshControls()}});
  for(const id of ['compare-a','compare-b'])$(id).addEventListener('change',showComparison);
  $('study-mesh').addEventListener('click',()=>startStudy('mesh'));$('study-time').addEventListener('click',()=>startStudy('time'));
  $('download-comparison').addEventListener('click',()=>{if(comparison)downloadBlob(new Blob([JSON.stringify({proyecto:'GTWIND',revision:cfg.metadata.revision,ensayoA:cases.find(c=>c.id===$('compare-a').value)?.name,ensayoB:cases.find(c=>c.id===$('compare-b').value)?.name,...comparison},null,2)+'\n'],{type:'application/json'}),'gtwind-comparacion-'+cfg.metadata.revision.toLowerCase()+'.json')});
  window.GTWIND_LIBRARY={refreshControls,abortStudy,get cases(){return cases.map(c=>({id:c.id,name:c.name,phase:c.result.estado_ejecucion}))},get study(){return study?{kind:study.kind,index:study.index}:null},get comparison(){return comparison},get persistent(){return !!db}};
  (async()=>{try{
    db=await new Promise((resolve,reject)=>{const req=indexedDB.open('gtwind-humo-a5',1);req.onupgradeneeded=()=>req.result.createObjectStore('cases',{keyPath:'id'});req.onsuccess=()=>resolve(req.result);req.onerror=()=>reject(req.error);req.onblocked=()=>reject(Error('Otra pestaña bloquea el almacenamiento.'))});
    db.onversionchange=()=>{db.close();db=null;note('Almacenamiento cerrado por otra pestaña. Descarga los resultados.');refreshControls()};
    const loaded=await new Promise((resolve,reject)=>{const req=db.transaction('cases').objectStore('cases').getAll();req.onsuccess=()=>resolve(req.result);req.onerror=()=>reject(req.error)});
    let rejected=0;loaded.sort((a,b)=>String(a.savedAt).localeCompare(String(b.savedAt)));
    for(const record of loaded){try{GTWIND_CASES.validateResult(record.result);if(typeof record.id!=='string'||typeof record.name!=='string'||cases.length>=8)throw Error('Ficha inválida');cases.push(record)}catch{rejected++}}
    note('Biblioteca local: '+cases.length+' / 8 ensayos.'+(rejected?' '+rejected+' registros inválidos omitidos.':''));
  }catch(e){db=null;note('Guardado solo en memoria durante esta sesión. Descarga JSON para conservarlo.')}finally{busy=false;render()}})();
})();
