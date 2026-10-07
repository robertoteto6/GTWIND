'use strict';
(function(){
  if(!cfg.cuaderno)return;
  const N=GTWIND_NOTEBOOK,index=N.references(cfg),key=cfg.cuaderno.storageKey;
  let records=[],selection=null,evidence=null,original=null,storageBroken=false;
  $('notebook-panel').hidden=false;
  function message(value,error=false){$('notebook-status').textContent=value;$('notebook-status').classList.toggle('issue',error);}
  try{original=localStorage.getItem(key);if(original)records=N.jsonImport(original);}
  catch(e){storageBroken=true;message('No se pudo leer el cuaderno local. Se conserva el original; los registros nuevos quedarán en esta sesión. Exporta una copia. '+e.message,true);$('notebook-recover').hidden=!original;}
  for(const p of cfg.integracion.plans){const o=document.createElement('option');o.value=p.id;o.textContent=p.id+' · '+p.name;$('notebook-plan').append(o);}
  $('notebook-plan').value=cfg.integracion.plans.find(p=>p.settings.withCar&&p.settings.u===.3&&p.nozzleId==='ref_tubo_2_55').id;
  const locked=()=>!!worker||meshLoading||!!window.GTWIND_LIBRARY?.study;
  function persist(next){
    if(storageBroken){records=next;return false;}
    let latest;
    try{const raw=localStorage.getItem(key);latest=raw?N.jsonImport(raw):[];}
    catch(e){storageBroken=true;records=next;return false;}
    // Read again before saving so another tab's observations are retained.
    const merged=N.merge(latest,next).records,encoded=JSON.stringify(N.jsonExport(merged));
    records=merged;
    try{localStorage.setItem(key,encoded);return true;}catch(e){storageBroken=true;return false;}
  }
  function unit(value,suffix,digits=2){return value===null?'Pendiente':fmt(value,digits)+' '+suffix;}
  function render(){
    const select=$('notebook-record'),before=selection;select.replaceChildren();
    for(const r of records){const o=document.createElement('option');o.value=r.id;o.textContent=(r.measurements.fecha_ensayo||'Sin fecha')+' · '+r.planId+' · '+r.id;select.append(o);}
    selection=records.some(r=>r.id===before)?before:(records.at(-1)?.id||null);if(selection)select.value=selection;
    $('notebook-count').textContent=records.length+' ensayos registrados. Cada guardado añade un ensayo; los anteriores se conservan.';
    show();
  }
  function show(){
    const r=records.find(r=>r.id===selection),summary=$('notebook-summary');summary.replaceChildren();
    if(r){const c=N.compare(r),items=[['Referencia',r.nominal.revisionMecanica+' · '+r.planId],['Corriente U medida',unit(r.measurements.U_medida_m_s,'m/s',3)],['Diferencia frente a U prevista',unit(c.uDifferencePercent,'%',1)],['Salida V medida',unit(r.measurements.V_medida_m_s,'m/s',3)],['Diferencia frente a V supuesta',unit(c.vDifferencePercent,'%',1)],['Caudal equivalente de la cámara',unit(c.bulkFromMeanM3H,'m³/h')],['Llegada observada',unit(c.arrivalS,'s')],['Despejado observado',unit(c.clearanceS,'s')]];
      for(const [label,value] of items){const p=document.createElement('p');p.textContent=label;const strong=document.createElement('strong');strong.textContent=value;p.append(strong);summary.append(p);}
      $('notebook-observations').textContent=[r.measurements.montaje_y_metodo,r.measurements.video_referencia&&'Vídeo: '+r.measurements.video_referencia,r.measurements.visibilidad_antes_sobre_detras&&'Visibilidad: '+r.measurements.visibilidad_antes_sobre_detras,r.measurements.condensacion_observada&&'Condensación: '+r.measurements.condensacion_observada,r.measurements.ruido_observado&&'Ruido: '+r.measurements.ruido_observado,r.measurements.observaciones].filter(Boolean).join('\n');
    }else $('notebook-observations').textContent='Todavía no hay ensayos físicos registrados. Los ejemplos de pruebas automáticas no se cargan aquí.';
    refresh();
  }
  function refresh(){
    const r=records.find(r=>r.id===selection);let reason='Selecciona un ensayo con fecha, montaje/método y U/V medidas.';
    let prepared=null;
    if(r)try{prepared=N.prepare(r,settings,cfg.integracion.revision_mecanica,cfg.integracion.sources);GTWIND_FLOW.validate(prepared.settings);reason='Se usarán U/V medidas y gota si se conoce. Posición y coche siguen siendo nominales del plan.';}catch(e){reason=e.message;}
    if(mesh){prepared=null;reason='Retira el STL antes de aplicar este ensayo: el registro contiene la geometría nominal del plan.';}
    $('notebook-apply').disabled=locked()||!prepared;$('notebook-apply-hint').textContent=reason;
    $('notebook-export-json').disabled=$('notebook-export-csv').disabled=!records.length;
    if(evidence&&!N.matches(evidence,settings))evidence=null;
    $('notebook-active').textContent=evidence?'Cálculo preparado con el ensayo '+evidence.id+'. Sus medidas y referencia acompañarán la ficha y el resultado.':'Las observaciones se guardan aparte del campo calculado. Preparar un ensayo enlaza sus medidas con el próximo cálculo.';
  }
  $('notebook-save').addEventListener('click',()=>{
    try{const input=Object.fromEntries(N.fields.map(k=>[k,$('measure-'+k).value]));
      if(!input.fecha_ensayo||!input.montaje_y_metodo.trim())throw Error('Añade fecha y descripción del montaje/método para conservar el contexto del ensayo.');
      const r=N.create(index,$('notebook-plan').value,input,crypto.randomUUID(),new Date().toISOString());
      const saved=persist(N.merge(records,[r]).records);selection=r.id;render();
      message(saved?'Ensayo guardado en este navegador. Exporta el cuaderno para compartirlo y conservar una copia.':'Ensayo guardado solo en esta sesión. No se sobrescribe el original local; exporta el cuaderno antes de cerrar.',!saved);
    }catch(e){message(e.message,true);}
  });
  $('notebook-record').addEventListener('change',()=>{selection=$('notebook-record').value;show();});
  $('notebook-apply').addEventListener('click',()=>{if(locked()||mesh)return;
    try{const r=records.find(r=>r.id===selection),prepared=N.prepare(r,read(),cfg.integracion.revision_mecanica,cfg.integracion.sources);GTWIND_FLOW.validate(prepared.settings);
      settings=prepared.settings;sync();invalidate();evidence={...prepared.evidence,appliedSettings:clone(settings)};$('case-name').value=r.planId+' · '+r.id;refresh();
      message('Medidas preparadas. Calcula el recorrido para contrastarlo con el vídeo; la llegada y el despejado registrados no ajustan el solver.');
    }catch(e){message(e.message,true);}
  });
  function download(value,type,name){downloadBlob(new Blob([value],{type}),name);}
  $('notebook-export-json').addEventListener('click',()=>download(JSON.stringify(N.jsonExport(records),null,2)+'\n','application/json','gtwind-cuaderno-ensayos.json'));
  $('notebook-export-csv').addEventListener('click',()=>download(N.csvExport(records),'text/csv','gtwind-cuaderno-ensayos.csv'));
  $('notebook-recover').addEventListener('click',()=>download(original,'application/json','gtwind-cuaderno-original-recuperacion.json'));
  $('notebook-import').addEventListener('change',async()=>{const file=$('notebook-import').files[0];if(!file)return;
    try{if(file.size>5e6)throw Error('Cuaderno demasiado grande (máximo 5 MB).');const raw=await file.text(),incoming=file.name.toLowerCase().endsWith('.csv')?N.csvImport(raw,index):N.jsonImport(raw),merged=N.merge(records,incoming);
      // Parse and validate all rows before any mutation; duplicate identities never overwrite.
      if(!merged.added){message(merged.skipped?'Ya estaban registrados; no se ha cambiado el cuaderno.':'Archivo sin medidas ni observaciones: no se han creado ensayos.');return;}
      const saved=persist(merged.records);selection=incoming.at(-1)?.id||selection;render();message(merged.added+' ensayos añadidos; '+merged.skipped+' duplicados omitidos.'+(saved?'':' Guardado solo en esta sesión: exporta una copia.'),!saved);
    }catch(e){message('Importación rechazada; cuaderno conservado. '+e.message,true);}finally{$('notebook-import').value='';}
  });
  window.GTWIND_NOTEBOOK_UI={refresh,get records(){return clone(records)},get evidence(){return N.matches(evidence,settings)?clone(evidence):null}};render();
})();
