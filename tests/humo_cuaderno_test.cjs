'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const N=require('../cad/cuaderno_humo.js'),{validate}=require('../cad/flujo3d.js'),cfg=require('../data/simulacion-humo-a8.json');
const index=N.references(cfg),id='A8-M6-U030-2_55',tests=[];
const input={fecha_ensayo:'2026-10-05',montaje_y_metodo:'DATOS SINTÉTICOS DE PRUEBA. Media de sección, instrumento ficticio.',U_medida_m_s:'0,27',V_medida_m_s:'.32',gota_medida_um:5,tiempo_llegada_s:1.4,tiempo_despejado_s:22,observaciones:'Texto con coma, "comillas"\ny segunda línea',video_referencia:'video-prueba.mp4'};
const r=N.create(index,id,input,'test-1','2026-10-05T10:00:00.000Z');
function test(name,fn){fn();tests.push(name);console.log('OK '+name);}
test('Medidas desconocidas y cero se distinguen; fechas y negativos se rechazan',()=>{
  assert.equal(N.measurements({U_medida_m_s:''}).U_medida_m_s,null);assert.equal(N.measurements({U_medida_m_s:0}).U_medida_m_s,0);
  assert.equal(r.measurements.U_medida_m_s,.27);for(const bad of [{U_medida_m_s:-1},{V_medida_m_s:'NaN'},{gota_medida_um:0},{fecha_ensayo:'2026-02-30'}])assert.throws(()=>N.measurements(bad));
  assert.throws(()=>N.create(index,id,{},'empty',null));
});
test('Diferencias y balance usan medidas sin validar el modelo ni predecir despejado',()=>{
  const c=N.compare(r);assert.ok(Math.abs(c.uDifferencePercent+10)<1e-10);assert.ok(Math.abs(c.bulkFromMeanM3H-25.5879)<1e-10);assert.equal(c.clearanceS,22);assert.equal(c.physicallyValidated,false);
  assert.equal(N.compare({...r,measurements:{...r.measurements,U_medida_m_s:null}}).bulkFromMeanM3H,null);
});
test('Preparación usa U/V medidas, preserva precisión y exige misma referencia',()=>{
  const current={...cfg.settings,nx:32,duration:.12,warmup:.06},p=N.prepare(r,current,'C3-M6',cfg.integracion.sources);validate(p.settings);
  assert.equal(p.settings.u,.27);assert.equal(p.settings.v,.32);assert.equal(p.settings.droplet,5);assert.equal(p.settings.nx,32);assert.equal(p.settings.duration,.12);assert.equal(p.evidence.validatedPhysically,false);
  assert.throws(()=>N.prepare({...r,measurements:{...r.measurements,V_medida_m_s:null}},current,'C3-M6'));
  assert.throws(()=>N.prepare(r,current,'C3-M5'));assert.throws(()=>N.prepare(r,current,'C3-M6',[]));
  const zero={...r,measurements:{...r.measurements,U_medida_m_s:0}};assert.equal(N.compare(zero).bulkFromMeanM3H,0);assert.throws(()=>validate(N.prepare(zero,current,'C3-M6').settings));
  const evidence={...p.evidence,appliedSettings:p.settings};assert.ok(N.matches(evidence,p.settings));assert.equal(N.matches(evidence,{...p.settings,yaw:1}),false);
});
test('CSV y JSON conservan instantánea, multilineas y observaciones; importación es atómica',()=>{
  const csv=N.csvExport([r]),back=N.csvImport(csv,index);assert.deepEqual(back,[r]);assert.deepEqual(N.jsonImport(JSON.stringify(N.jsonExport([r]))),[r]);
  assert.equal(N.merge([r],back).skipped,1);assert.equal(N.merge([r],back).records.length,1);
  const original=JSON.stringify([r]);assert.throws(()=>N.merge([r],[{...r,id:'test-2'},{...r,measurements:{...r.measurements,U_medida_m_s:.28}}]));assert.equal(JSON.stringify([r]),original);
  assert.throws(()=>N.parseCSV('a,b\n"sin cerrar,b'));assert.throws(()=>N.parseCSV('a,a\n1,2'));assert.throws(()=>N.csvImport(csv.replace('"0.3"','"0.4"'),index));
});
test('Registro A7 conserva M5, filas vacías se omiten y reimportar no duplica',()=>{
  const csv=fs.readFileSync(path.join(__dirname,'../outputs/simulacion-humo-a7-20261005/registro-ensayos.csv'),'utf8');assert.equal(N.csvImport(csv,index).length,0);
  // Keep real registers untouched; synthesize a filled copy in memory.
  const parsed=N.parseCSV(csv),row=parsed.rows.find(r=>r.id==='A7-M5-U030-2_55');row.fecha_ensayo='2026-10-05';row.U_medida_m_s='.28';row.observaciones='DATOS SINTÉTICOS';
  const q=v=>'"'+String(v??'').replaceAll('"','""')+'"',filled=[parsed.header,parsed.header.map(h=>row[h])].map(row=>row.map(q).join(',')).join('\n');
  const a=N.csvImport(filled,index),b=N.csvImport(filled,index);assert.deepEqual(a,b);assert.equal(a[0].nominal.revisionMecanica,'C3-M5');assert.equal(N.merge(a,b).skipped,1);assert.throws(()=>N.prepare(a[0],cfg.settings,'C3-M6'));
});
fs.writeFileSync(path.join(__dirname,'../outputs/simulacion-humo-a8-20261005/verificacion-cuaderno.json'),JSON.stringify({revision:'A8-C3',fecha:'2026-10-05',testsPassed:tests.length,tests,datos_sinteticos:true,validacion_fisica:false},null,2)+'\n');
