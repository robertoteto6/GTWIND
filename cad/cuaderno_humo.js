/* User observations are evidence of a test, never automatic validation of the solver. */
'use strict';
(function(root){
  const clone=v=>JSON.parse(JSON.stringify(v));
  const numeric=['U_medida_m_s','V_medida_m_s','gota_medida_um','tiempo_llegada_s','tiempo_despejado_s'];
  const text=['fecha_ensayo','montaje_y_metodo','video_referencia','visibilidad_antes_sobre_detras','condensacion_observada','ruido_observado','observaciones'];
  const fields=[...text,...numeric];
  const nominalFields=['id','estado','revision_mecanica','salida_cad','control_id','con_coche','U_objetivo_m_s','V_supuesta_m_s','punta_x_cad_mm','punta_y_cad_mm','punta_z_cad_mm','caudal_ideal_visible_m3_h'];
  const headers=['ensayo_id',...nominalFields,...fields,'fecha_guardado','ajustes_referencia_json','fuentes_referencia_json','origen'];
  function references(cfg){
    const index=new Map();
    for(const link of [cfg.integracion,...(cfg.cuaderno?.registros_previos||[])])for(const p of link.plans){
      index.set(p.id,{planId:p.id,revisionMecanica:link.revision_mecanica,nozzleId:p.nozzleId,controlId:p.controlId,
        settings:clone(p.settings),originCAD:clone(link.domains[0].originCAD),sources:clone(link.sources)});
    }return index;
  }
  function measurements(input){
    const m={};
    for(const k of text){m[k]=String(input[k]??'').trim();if(m[k].length>10000)throw Error('Texto demasiado largo: '+k);}
    if(m.fecha_ensayo&&!/^\d{4}-\d{2}-\d{2}$/.test(m.fecha_ensayo))throw Error('Fecha de ensayo: usa AAAA-MM-DD.');
    if(m.fecha_ensayo){const d=new Date(m.fecha_ensayo+'T00:00:00Z');if(!Number.isFinite(d.getTime())||d.toISOString().slice(0,10)!==m.fecha_ensayo)throw Error('Fecha de ensayo inexistente.');}
    for(const k of numeric){
      const raw=input[k];if(raw===null||raw===undefined||String(raw).trim()===''){m[k]=null;continue;}
      const value=typeof raw==='number'?raw:Number(String(raw).trim().replace(',','.'));
      if(typeof raw==='boolean'||!Number.isFinite(value)||value<0||(k==='gota_medida_um'&&value===0))throw Error('Medida inválida: '+k+'. Usa un valor positivo; los tiempos y velocidades admiten cero.');
      m[k]=value;
    }return m;
  }
  function hasEvidence(m){return numeric.some(k=>m[k]!==null)||text.filter(k=>!['fecha_ensayo','montaje_y_metodo'].includes(k)).some(k=>m[k]);}
  function validateRecord(record){
    if(!record||typeof record.id!=='string'||!record.id||record.id.length>200||typeof record.planId!=='string'||record.nominal?.planId!==record.planId)throw Error('Registro sin identificador o referencia de condición.');
    const n=record.nominal,s=n.settings;
    if(!n.revisionMecanica||!Array.isArray(n.sources)||!Array.isArray(n.originCAD)||n.originCAD.length!==3||!n.originCAD.every(Number.isFinite)||!s)throw Error('Referencia incompleta en '+record.id);
    for(const k of ['chamber','nozzle'])if(!Array.isArray(s[k])||s[k].length!==3||!s[k].every(Number.isFinite))throw Error('Coordenadas inválidas en '+record.id);
    if(s.chamber.some(v=>v<=0)||!Number.isFinite(s.u)||s.u<=0||!Number.isFinite(s.v)||s.v<=0)throw Error('Condición nominal inválida en '+record.id);
    const m=measurements(record.measurements);if(!hasEvidence(m))throw Error('Registro sin medidas ni observaciones en '+record.id);
    return {...clone(record),measurements:m};
  }
  function create(index,planId,input,id,createdAt){
    const nominal=index.get(planId);if(!nominal)throw Error('Condición desconocida: '+planId);
    return validateRecord({id,planId,nominal:clone(nominal),measurements:input,createdAt,origin:'Entrada manual'});
  }
  function merge(existing,incoming){
    const result=existing.map(validateRecord),ids=new Map(result.map(r=>[r.id,r]));let added=0,skipped=0;
    for(const input of incoming){const r=validateRecord(input),old=ids.get(r.id);if(old){if(JSON.stringify(old)!==JSON.stringify(r))throw Error('El ensayo '+r.id+' ya existe con datos distintos. No se ha importado ningún cambio.');skipped++;continue;}ids.set(r.id,r);result.push(r);added++;}
    return {records:result,added,skipped};
  }
  function compare(record){
    const r=validateRecord(record),s=r.nominal.settings,m=r.measurements,area=s.chamber[1]*s.chamber[2]/1e6;
    return {uDifferencePercent:m.U_medida_m_s===null?null:(m.U_medida_m_s-s.u)/s.u*100,
      vDifferencePercent:m.V_medida_m_s===null?null:(m.V_medida_m_s-s.v)/s.v*100,
      bulkFromMeanM3H:m.U_medida_m_s===null?null:m.U_medida_m_s*area*3600,
      nominalBulkM3H:s.u*area*3600,arrivalS:m.tiempo_llegada_s,clearanceS:m.tiempo_despejado_s,
      physicallyValidated:false,scope:'Caudal equivalente solo si U representa la media de la sección. Llegada y despejado son observaciones, no predicciones del cálculo.'};
  }
  function prepare(record,current,mechanicalRevision,currentSources=null){
    const r=validateRecord(record),m=r.measurements;
    if(r.nominal.revisionMecanica!==mechanicalRevision)throw Error('El ensayo pertenece a '+r.nominal.revisionMecanica+'. Consérvalo como antecedente; registra el montaje vigente por separado.');
    if(currentSources&&r.nominal.sources.some(source=>!currentSources.some(now=>now.path===source.path&&now.sha256===source.sha256)))throw Error('Las fuentes de este ensayo difieren del montaje vigente. Conserva su referencia y revisa la configuración antes de reutilizar las medidas.');
    if(!m.fecha_ensayo||!m.montaje_y_metodo||m.U_medida_m_s===null||m.V_medida_m_s===null)throw Error('Para preparar el cálculo faltan fecha, montaje/método y U/V medidas.');
    // Do not carry an unrecorded STL into a measurement-linked run.
    const next=clone(r.nominal.settings);for(const k of ['nx','duration','warmup','dtScale','sourceRadiusMM'])next[k]=current[k];
    next.u=m.U_medida_m_s;next.v=m.V_medida_m_s;if(m.gota_medida_um!==null)next.droplet=m.gota_medida_um;
    return {settings:next,evidence:{...clone(r),geometryScope:'Geometría nominal del plan; montaje descrito por el usuario, sin geometría medida importada.',validatedPhysically:false}};
  }
  function matches(evidence,settings){
    return !!evidence&&JSON.stringify(evidence.appliedSettings)===JSON.stringify(settings);
  }
  function parseCSV(raw){
    const csv=String(raw).replace(/^\uFEFF/,''),rows=[];let row=[],cell='',quoted=false,afterQuote=false;
    const finishCell=()=>{row.push(cell);cell='';afterQuote=false};
    const finishRow=()=>{finishCell();if(row.some(v=>v!==''))rows.push(row);row=[]};
    for(let i=0;i<csv.length;i++){const c=csv[i];if(quoted){if(c==='"'){if(csv[i+1]==='"'){cell+='"';i++;}else{quoted=false;afterQuote=true;}}else cell+=c;continue;}
      if(c==='"'){if(cell||afterQuote)throw Error('Comillas inesperadas en CSV.');quoted=true;}
      else if(c===',')finishCell();else if(c==='\r'||c==='\n'){if(c==='\r'&&csv[i+1]==='\n')i++;finishRow();}
      else{if(afterQuote)throw Error('Texto después del cierre de comillas en CSV.');cell+=c;}}
    if(quoted)throw Error('CSV con comillas sin cerrar.');if(cell||row.length||afterQuote)finishRow();
    if(!rows.length)throw Error('CSV vacío.');const header=rows.shift();if(new Set(header).size!==header.length)throw Error('CSV con columnas duplicadas.');
    return {header,rows:rows.map((r,i)=>{if(r.length!==header.length)throw Error('Número de columnas incorrecto en fila '+(i+2));return Object.fromEntries(header.map((h,j)=>[h,r[j]]));})};
  }
  function csvImport(raw,index){
    const {header,rows}=parseCSV(raw);for(const k of nominalFields)if(!header.includes(k))throw Error('Falta la columna '+k);
    for(const h of header)if(!headers.includes(h))throw Error('Columna no reconocida: '+h+'. Consérvala en el archivo original.');
    const incoming=[];
    for(const [i,row] of rows.entries()){
      const m=measurements(row);if(!hasEvidence(m))continue;
      const reference=index.get(row.id);if(!reference)throw Error('Condición desconocida en fila '+(i+2)+': '+row.id);
      let n=clone(reference);
      if(row.ajustes_referencia_json||row.fuentes_referencia_json){
        if(!row.ajustes_referencia_json||!row.fuentes_referencia_json)throw Error('Instantánea CSV incompleta.');
        n.settings=JSON.parse(row.ajustes_referencia_json);n.sources=JSON.parse(row.fuentes_referencia_json);
      }
      const expected=nominalRow(n);
      for(const k of nominalFields.filter(k=>k!=='estado'))if(String(expected[k])!==row[k]&&(row[k]===''||!Number.isFinite(Number(expected[k]))||Number(expected[k])!==Number(row[k])))throw Error('La referencia '+k+' no coincide en '+row.id+'.');
      const identity=row.ensayo_id||'csv-'+row.id+'-'+stable(JSON.stringify({n,m}));
      incoming.push(validateRecord({id:identity,planId:row.id,nominal:n,measurements:m,createdAt:row.fecha_guardado||null,origin:row.origen||'CSV importado'}));
    }return incoming;
  }
  function stable(value){let h=2166136261;for(let i=0;i<value.length;i++){h^=value.charCodeAt(i);h=Math.imul(h,16777619);}return (h>>>0).toString(16);}
  function nominalRow(n){
    const s=n.settings,p=s.nozzle.map((v,i)=>v+n.originCAD[i]);
    return Object.fromEntries(nominalFields.map((k,i)=>[k,[n.planId,'Observaciones registradas; sin validación del modelo',n.revisionMecanica,n.nozzleId,n.controlId,s.withCar?'True':'False',s.u,s.v,...p,s.u*s.chamber[1]*s.chamber[2]/1e6*3600][i]]));
  }
  function csvExport(records){
    const quote=v=>'"'+String(v??'').replaceAll('"','""')+'"';
    const rows=records.map(validateRecord).map(r=>({...nominalRow(r.nominal),...r.measurements,ensayo_id:r.id,fecha_guardado:r.createdAt,ajustes_referencia_json:JSON.stringify(r.nominal.settings),fuentes_referencia_json:JSON.stringify(r.nominal.sources),origen:r.origin}));
    return [headers,...rows.map(r=>headers.map(h=>r[h]))].map(row=>row.map(quote).join(',')).join('\r\n')+'\r\n';
  }
  function jsonExport(records){return {proyecto:'GTWIND',tipo:'Cuaderno de ensayos físicos',schema:1,records:records.map(validateRecord),validacion_fisica_del_modelo:false};}
  function jsonImport(raw){const data=JSON.parse(raw);if(data.proyecto!=='GTWIND'||data.tipo!=='Cuaderno de ensayos físicos'||data.schema!==1||!Array.isArray(data.records))throw Error('No es un cuaderno GTWIND compatible.');return data.records.map(validateRecord);}
  root.GTWIND_NOTEBOOK={fields,numeric,text,references,measurements,create,validateRecord,merge,compare,prepare,matches,parseCSV,csvImport,csvExport,jsonExport,jsonImport};
  if(typeof module!=='undefined'&&module.exports)module.exports=root.GTWIND_NOTEBOOK;
})(typeof globalThis!=='undefined'?globalThis:this);
