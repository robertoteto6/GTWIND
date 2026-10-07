/* Coordinate bridge and engineering worksheet; does not certify the hardware. */
'use strict';
(function(root){
  const close=(a,b)=>Math.abs(a-b)<1e-6;
  function domain(link,s){return link.domains.find(d=>d.chamber.every((v,i)=>close(v,s.chamber[i])))||null}
  function relocate(link,s,targetId){
    const from=domain(link,s),to=link.domains.find(d=>d.id===targetId);
    if(!from||!to)throw Error('Dominio sin registro CAD. Aplica un ensayo del proyecto para establecerlo.');
    const next=JSON.parse(JSON.stringify(s)),delta=from.originCAD.map((v,i)=>v-to.originCAD[i]);
    next.chamber=to.chamber.slice();next.front+=delta[0];next.base+=delta[2];next.offset+=from.chamber[1]/2+delta[1]-to.chamber[1]/2;next.nozzle=next.nozzle.map((v,i)=>v+delta[i]);return next;
  }
  function bounds(s){
    const angle=s.yaw*Math.PI/180,L=s.car[0],W=s.car[1],H=s.car[2],dx=(L*Math.abs(Math.cos(angle))+W*Math.abs(Math.sin(angle)))/2,dy=(W*Math.abs(Math.cos(angle))+L*Math.abs(Math.sin(angle)))/2;
    const center=[s.front+L/2,s.chamber[1]/2+s.offset,s.base+H/2];
    return {center,low:[center[0]-dx,center[1]-dy,s.base],high:[center[0]+dx,center[1]+dy,s.base+H]};
  }
  function margins(box,container){return box.low.map((v,i)=>v-container[0][i]).concat(box.high.map((v,i)=>container[1][i]-v))}
  const within=m=>m.every(v=>v>=-1e-6);
  function report(link,s,metrics=null){
    const d=domain(link,s),box=bounds(s),glassMargins=margins(box,[[0,0,0],s.chamber]);
    const carCAD=d?{low:box.low.map((v,i)=>v+d.originCAD[i]),high:box.high.map((v,i)=>v+d.originCAD[i]),center:box.center.map((v,i)=>v+d.originCAD[i])}:null;
    const nozzleCAD=d?s.nozzle.map((v,i)=>v+d.originCAD[i]):null;
    const guide=nozzleCAD?link.nozzles.find(n=>n.pointCAD.every((v,i)=>close(v,nozzleCAD[i])))||null:null;
    const reserveMargins=carCAD?margins(carCAD,link.carReserveCAD):null;
    const bulkQ=s.u*s.chamber[1]*s.chamber[2]/1e6,jetQ=s.v*Math.PI*(s.diameter/1000)**2/4,areaEntry=link.entrySectionMM.reduce((a,b)=>a*b,1)/1e6;
    const fields=['chamber','car','withCar','wing','u','v','rho','mu','front','offset','base','yaw','jetyaw','jetpitch','diameter','droplet','nozzle','profile'];
    const plans=s.mesh?[]:link.plans.filter(p=>fields.every(k=>JSON.stringify(p.settings[k])===JSON.stringify(s[k]))).map(p=>p.id);
    return {revisionMecanica:link.revision_mecanica,sources:link.sources,domain:d,modelScope:link.modelScope,
      nozzle:{localMM:s.nozzle.slice(),cadMM:nozzleCAD,guideId:guide?.id||null,guideName:guide?.name||null,fixedDirection:s.jetyaw===0&&s.jetpitch===0,diameterMatches:close(s.diameter,link.nozzleDiameterMM),mountMatch:!!guide&&s.jetyaw===0&&s.jetpitch===0&&close(s.diameter,link.nozzleDiameterMM)},
      car:{included:s.withCar,localBoundsMM:box,cadBoundsMM:carCAD,glassMarginsMM:glassMargins,reserveMarginsMM:reserveMargins,insideChamber:!s.withCar||within(glassMargins),insideReserve:s.withCar&&reserveMargins?within(reserveMargins):null},
      flow:{bulkIdealM3H:bulkQ*3600,jetIdealLMin:jetQ*60000,outletIdealM3H:(bulkQ+jetQ)*3600,entryEquivalentMS:bulkQ/areaEntry,
        solvedInletM3H:metrics&&Number.isFinite(metrics.qIn)?metrics.qIn*3600:null,nominalTransitS:s.chamber[0]/1000/s.u},
      matchingPlanIds:plans,simulationTimeS:metrics?.time??null,settings:s,physicalMeasurements:null,validatedPhysically:false};
  }
  function csv(report){
    const rows=[['magnitud','valor','unidad','estado'],['revision_mecanica',report.revisionMecanica,'','Referencia digital'],
      ['dominio',report.domain?.id||'sin registro','','Caja de cálculo'],['caudal_corriente',report.flow.bulkIdealM3H,'m3/h','Ideal'],
      ['velocidad_equivalente_entrada',report.flow.entryEquivalentMS,'m/s','Balance ideal; no perfil medido'],['caudal_boquilla',report.flow.jetIdealLMin,'L/min','Supuesto'],
      ['tiempo_transito_L_U',report.flow.nominalTransitS,'s','Característico; no tiempo de despejado'],['punta_coincide_guia',report.nozzle.mountMatch,'','Comprobación de posición y dirección nominal']];
    if(report.nozzle.cadMM)report.nozzle.cadMM.forEach((v,i)=>rows.push(['punta_'+['x','y','z'][i]+'_cad',v,'mm','Referencia CAD']));
    if(report.car.included&&report.car.reserveMarginsMM)report.car.reserveMarginsMM.forEach((v,i)=>rows.push(['margen_reserva_'+['x_min','y_min','z_min','x_max','y_max','z_max'][i],v,'mm','Envolvente girada; no verificación de todas las piezas']));
    const quote=v=>'"'+String(v??'').replaceAll('"','""')+'"';return rows.map(r=>r.map(quote).join(',')).join('\n')+'\n';
  }
  root.GTWIND_PROJECT={domain,relocate,bounds,report,csv};if(typeof module!=='undefined'&&module.exports)module.exports=root.GTWIND_PROJECT;
})(typeof globalThis!=='undefined'?globalThis:this);
