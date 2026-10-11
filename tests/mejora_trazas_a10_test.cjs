'use strict';
const assert=require('node:assert/strict');
const {sectionDistance,summarize,rank}=require('../cad/calcular_mejora_trazas_a10.cjs');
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
const alternatives=[{id:'GOOD',control:false,elevacion_t2_mm:10,desplazamiento_coche_mm:0},
 {id:'FAR',control:false,elevacion_t2_mm:60,desplazamiento_coche_mm:0},
 {id:'CONTROL',control:true,elevacion_t2_mm:0,desplazamiento_coche_mm:0}];
assert.deepEqual(rank([result('FAR',0,18,0),result('GOOD',9,15,0),result('CONTROL',10,18,0)],alternatives),['GOOD','FAR']);
console.log('A10: distancia, cohorte sin sesgo y criterio de proximidad comprobados.');
