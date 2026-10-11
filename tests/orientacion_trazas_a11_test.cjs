'use strict';
const assert=require('node:assert/strict');
const {sectionDistance,summarize,rank}=require('../cad/calcular_orientacion_trazas_a11.cjs');
const settings={chamber:[349,225,117],car:[200,100,50],front:50,base:0,offset:0,yaw:0,withCar:true,wing:false,
 profile:[[0,.5,0,1],[1,.5,0,1]],warmup:.15,duration:1.5};
assert.equal(sectionDistance([100,112.5,60],settings),10);
assert.equal(sectionDistance([100,172.5,60],settings),Math.sqrt(200));
assert.equal(sectionDistance([10,112.5,60],settings),Infinity);
const method={edad_minima_cohorte_s:1,banda_seccion_mm:15,divisiones_longitud:10};
const traces=[
 {nozzleId:'T2',trail_mm:[[49,112.5,60],[245,112.5,60]],t_s:[.2,1]},
 {nozzleId:'T2',trail_mm:[[49,112.5,20],[60,112.5,20]],t_s:[.25,.3]}, // Early contact still belongs in cohort.
 {nozzleId:'T2',trail_mm:[[49,112.5,60],[245,112.5,60]],t_s:[1,1.5]}, // Too young: not in cohort.
];
const metrics={sources:[{id:'T2',particles:{emitted:3,active:2,car:1,wall:0,exited:0}}]};
const t=summarize(traces,settings,metrics,method).sources[0];
assert.equal(t.cohorte,2);assert.equal(t.llegan_zona_trasera,1);assert.deepEqual(t.tramos_proximos,[9]);
assert.equal(t.muestras.car,1);
const result=(id,near,rear,car)=>({grupo:'principal',alternativa:id,summary:{sources:[{},
 {tramos_proximos:Array(near).fill(0),llegan_zona_trasera:rear}],contactos_totales:car}});
const alternatives=[{id:'GOOD',control:false,elevacion_t2_mm:10,inclinacion_t2_grados:0},
 {id:'FAR',control:false,elevacion_t2_mm:60,inclinacion_t2_grados:0},
 {id:'CONTROL',control:true,elevacion_t2_mm:0,inclinacion_t2_grados:0}];
assert.deepEqual(rank([result('FAR',0,18,0),result('GOOD',9,15,0),result('CONTROL',10,18,0)],alternatives),['GOOD','FAR']);
console.log('A11: distancia, cohorte sin sesgo y criterio de proximidad comprobados.');

const {diskOffset,validateDirection,MultiFlow}=require('../cad/flujo3d_a11.js');
const {MultiFlow:Historical}=require('../cad/flujo3d_a9.js');
for(const angle of [-30,-5,0,5,15,30]){
 const a=angle*Math.PI/180,d=[Math.cos(a),0,Math.sin(a)];
 for(const theta of [0,.7,2,4]){
  const p=diskOffset(d,.001,theta);
  assert.ok(Math.abs(p.reduce((sum,v,i)=>sum+v*d[i],0))<1e-15);
  assert.ok(Math.abs(Math.hypot(...p)-.001)<1e-15);
 }
}
for(const d of [null,[1,0],[2,0,0],[NaN,0,0],[0,1,0],[-1,0,0]])assert.throws(()=>validateDirection(d));
const fs=require('node:fs'),path=require('node:path');
const campaign=JSON.parse(fs.readFileSync(path.join(__dirname,'../outputs/orientacion-trazas-a11-20261009/campana-calculos.json')));
// A +X control must reproduce A9 fields and metrics, despite disk basis rotation.
const nominal=campaign.casos[0].settings;
const old=new Historical(nominal),next=new MultiFlow(nominal);
assert.deepEqual(Array.from(next.source),Array.from(old.source));
for(let axis=0;axis<3;axis++)assert.deepEqual(Array.from(next.sourceMomentum[axis]),Array.from(old.sourceMomentum[axis]));
for(let i=0;i<10;i++){old.step();next.step()}
for(let axis=0;axis<3;axis++)assert.deepEqual(Array.from(next.faces[axis].data),Array.from(old.faces[axis].data));
assert.deepEqual(next.particles,old.particles);assert.deepEqual(next.completed,old.completed);
assert.ok(next.jets.every((j,i)=>Math.abs(j.q-old.jets[i].q)<1e-17));
console.log('A11: disco normal, direcciones inválidas rechazadas y paridad de campos +X con A9.');
