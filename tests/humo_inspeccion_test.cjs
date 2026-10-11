'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const {plane,clipSegment,traces,cellValue,slice}=require('../cad/inspeccion_humo.js');
const tests=[],near=(a,b,tol=1e-10)=>assert.ok(Math.abs(a-b)<tol,`${a} != ${b}`);
function test(name,fn){fn();tests.push(name);console.log('OK '+name)}
const data={settings:{chamber:[100,80,60],nozzle:[20,40,30]},metrics:{grid:[4,4,4],time:.5},solid:new Uint8Array(64),cells:new Float32Array(256),particles:[]};
test('Cortes centrados, extremos y ejes de perfil/planta/frontal',()=>{
  assert.equal(plane(data,'side',null).centerMM,50);assert.equal(plane(data,'top',100).index,3);assert.equal(plane(data,'front',-5).index,0);assert.equal(plane(data,'iso',20),null);
  for(const [view,axis,h,v] of [['side',1,0,2],['top',2,0,1],['front',0,1,2]]){const cut=plane(data,view,30),map=slice(data,cut,'pressure');assert.equal(cut.axis,axis);assert.equal(map.horizontal,h);assert.equal(map.vertical,v);assert.equal(map.values.length,16)}
});
test('Recorte analítico de segmentos: cruces, paralelos y contacto tangente',()=>{
  const a=[-1,-2,3],b=[1,2,4],s=clipSegment(a,b,0,0,.1);near(s.lo,.45);near(s.hi,.55);near(s.a[0],-.1);near(s.b[0],.1);near(s.a[1],-.2);near(s.b[2],3.55);
  assert.equal(clipSegment([2,0,0],[2,1,0],0,0,.1),null);assert.ok(clipSegment([.1,0,0],[.1,1,0],0,0,.1));assert.equal(clipSegment([-2,0,0],[-1,1,0],0,0,.1),null);
});
const completed=[{id:1,event:'coche',trail:[[-1,0,0],[1,1,0],[-1,2,0]],trailTimes:[.1,.2,.3]},{id:2,event:'salida',trail:[[0,0,0],[1,0,0]],trailTimes:[.4,.7]}];
test('Retiradas por tiempo y filtro; no se unen tramos separados por fuera del corte',()=>{
  const d={...data,particles:[{id:3,trail:[[0,0,0]],trailTimes:[.4],pos:[.5,0,0]}]};
  const all=traces(d,completed);assert.deepEqual(all.map(p=>p.id),[3,1]);assert.equal(traces(d,completed,{filter:'salida'}).length,0);assert.equal(traces(d,completed,{showCompleted:false}).length,1);
  const selected=traces(d,completed,{filter:'coche',band:{axis:0,center:0,halfWidth:.1}});assert.equal(selected.length,1);assert.equal(selected[0].segments.length,2);assert.equal(selected[0].point,null);near(selected[0].segments[0].timeA,.145);near(selected[0].segments[1].timeB,.255);
  assert.notDeepEqual(selected[0].segments[0].b,selected[0].segments[1].a);assert.equal(completed[0].trail.length,3);
});
test('Marcadores sin segmento e integración de posición activa final',()=>{
  const one={id:4,event:'pared',trail:[[0,0,0]],trailTimes:[.2]};const e=traces(data,[one]);assert.equal(e[0].segments.length,0);assert.deepEqual(e[0].point,[0,0,0]);
  const d={...data,particles:[{id:5,trail:[[0,0,0],[.1,0,0]],trailTimes:[.1,.3],pos:[.2,0,0]}]};const active=traces(d,[])[0];assert.equal(active.segments.at(-1).timeB,.5);assert.deepEqual(active.segments.at(-1).b,[.2,0,0]);
});
for(let k=0;k<4;k++)for(let j=0;j<4;j++)for(let i=0;i<4;i++){const id=i+4*(j+4*k),x=(i+.5)*.025,y=(j+.5)*.02;data.cells.set([-y,x,0,x+3*y],id*4)}
test('Escala basada en módulo de velocidad; curl lineal y diferencias que excluyen sólidos',()=>{
  near(cellValue(data,2,1,2,'speed'),Math.hypot(.03,.0625),1e-6);near(cellValue(data,2,1,2,'vorticity'),2,1e-6);
  data.solid[2+4*(0+4*2)]=1;near(cellValue(data,2,1,2,'vorticity'),2,1e-6);data.solid[2+4*(2+4*2)]=1;assert.equal(cellValue(data,2,1,2,'vorticity'),null);assert.equal(cellValue(data,2,0,2,'speed'),null);
  const map=slice(data,plane(data,'side',30),'vorticity');assert.ok(map.missing>0);assert.ok(map.max>1.99&&map.max<2.01);
});
const report={revision:'A6-C3',testsPassed:tests.length,tests,solver_modificado:false,validacion_fisica:false};
// La entrega A6 se retiró: el informe sólo se guarda en la carpeta que indique GTWIND_TEST_OUTPUT.
const output=process.env.GTWIND_TEST_OUTPUT;if(output){fs.mkdirSync(output,{recursive:true});fs.writeFileSync(path.join(output,'verificacion-inspeccion.json'),JSON.stringify(report,null,2)+'\n');}console.log(JSON.stringify(report));
