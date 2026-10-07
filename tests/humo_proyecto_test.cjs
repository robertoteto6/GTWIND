'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const {domain,relocate,report}=require('../cad/proyecto_humo.js'),{validate,Flow}=require('../cad/flujo3d.js');
const output=process.env.GTWIND_TEST_OUTPUT||path.join(__dirname,'../outputs/simulacion-humo-a7-20261005');
const cfg=JSON.parse(fs.readFileSync(path.join(output,'configuracion-base.json'))),link=cfg.integracion,s=cfg.settings,primaryDomain=link.domains[0].id;
const tests=[];function test(name,fn){fn();tests.push(name);console.log('OK '+name)}
test('Transformación de ida/vuelta conserva coche y punta en CAD',()=>{
  const nominal=relocate(link,s,'nominal-c3');validate(nominal);assert.deepEqual(nominal.nozzle,[20,104,55]);assert.equal(nominal.front,30);assert.equal(nominal.offset,0);
  const back=relocate(link,nominal,primaryDomain);assert.deepEqual(back.nozzle,s.nozzle);assert.equal(back.front,s.front);assert.deepEqual(report(link,s).nozzle.cadMM,report(link,nominal).nozzle.cadMM);
  assert.throws(()=>relocate(link,{...s,chamber:[300,200,100]},primaryDomain));assert.equal(domain(link,{...s,chamber:[300,200,100]}),null);
});
test('Reserva de montaje detecta giro que cabe en cámara pero rebasa reserva',()=>{
  const normal=report(link,s);assert.equal(normal.car.insideReserve,true);assert.equal(normal.car.insideChamber,true);assert.deepEqual(normal.nozzle.cadMM,[45,120,145]);assert.equal(normal.nozzle.mountMatch,true);
  const rotated={...s,yaw:10};validate(rotated);const r=report(link,rotated);assert.equal(r.car.insideChamber,true);assert.equal(r.car.insideReserve,false);assert.ok(Math.min(...r.car.reserveMarginsMM)<0);
  assert.equal(report(link,{...s,diameter:6}).nozzle.mountMatch,false);assert.equal(report(link,{...s,jetpitch:10}).nozzle.mountMatch,false);assert.equal(report(link,{...s,nozzle:[20,112.5,55]}).nozzle.guideId,null);
});
test('Caudal de sección visible y equivalencia de entrada coinciden con balance CAD',()=>{
  const r=report(link,s);assert.ok(Math.abs(r.flow.bulkIdealM3H-28.431)<1e-10);assert.ok(Math.abs(r.flow.entryEquivalentMS-(28.431/3600/.02288))<1e-9);assert.equal(r.physicalMeasurements,null);assert.equal(r.validatedPhysically,false);
  assert.ok(Math.abs(r.flow.nominalTransitS-.349/.3)<1e-12);assert.ok(r.matchingPlanIds.length===1);
});
test('Todos los casos propuestos cumplen parámetros del solver y conservan referencia',()=>{
  for(const p of link.plans){validate(p.settings);assert.ok(report(link,p.settings).matchingPlanIds.includes(p.id));assert.equal(p.physicalMeasurements,null)}
  const f=new Flow({...s,nx:32,duration:.12,warmup:.06});while(f.step());assert.ok(f.diagnostics().massRelativeError<1e-5);const r=report(link,f.s,f.metrics);assert.ok(r.flow.solvedInletM3H>0);assert.ok(r.simulationTimeS>0);
});
fs.writeFileSync(path.join(output,'verificacion-proyecto.json'),JSON.stringify({revision:cfg.metadata.revision,fecha:cfg.metadata.fecha,testsPassed:tests.length,tests,validacion_fisica:false},null,2)+'\n');
