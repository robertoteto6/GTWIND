"""Cuts, flux distributions and passive concentrations read from computed fields."""
import json
import math
from pathlib import Path
import numpy as np
import vtk
from vtk.util.numpy_support import vtk_to_numpy


def internal_mesh(case,time=None):
    reader=vtk.vtkOpenFOAMReader()
    marker=case/'caso.foam'; marker.touch(exist_ok=True)
    reader.SetFileName(str(marker)); reader.SetCreateCellToPoint(1)
    reader.UpdateInformation(); reader.EnableAllCellArrays(); reader.EnableAllPatchArrays()
    times=vtk_to_numpy(reader.GetTimeValues())
    if len(times)==0: raise ValueError('Sin tiempos calculados en OpenFOAM')
    requested=float(times[-1] if time is None else time)
    if not any(abs(t-requested)<1e-8 for t in times): raise ValueError('Tiempo no guardado')
    reader.UpdateTimeStep(requested)
    output=reader.GetOutput()
    iterator=output.NewIterator(); iterator.InitTraversal()
    while not iterator.IsDoneWithTraversal():
        grid=iterator.GetCurrentDataObject()
        if isinstance(grid,vtk.vtkUnstructuredGrid) and grid.GetNumberOfCells()>0:
            if grid.GetCellData().GetArray('U') is None or grid.GetCellData().GetArray('p') is None:
                raise ValueError('Campos U/p calculados ausentes')
            result=vtk.vtkUnstructuredGrid(); result.DeepCopy(grid); return result,requested
        iterator.GoToNextItem()
    raise ValueError('Malla interna calculada ausente')


def cut(grid,point,normal):
    plane=vtk.vtkPlane(); plane.SetOrigin(*point); plane.SetNormal(*normal)
    cutter=vtk.vtkCutter(); cutter.SetCutFunction(plane); cutter.SetInputData(grid); cutter.Update()
    triangle=vtk.vtkTriangleFilter(); triangle.SetInputData(cutter.GetOutput()); triangle.Update()
    data=triangle.GetOutput(); vertices=vtk_to_numpy(data.GetPoints().GetData())
    connectivity=vtk_to_numpy(data.GetPolys().GetConnectivityArray()).reshape(-1,3)
    tri=vertices[connectivity]
    areas=np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1)/2
    centres=tri.mean(axis=1)
    fields={}
    for name in ('U','p','trazaT1','trazaT2','trazaT3','trazaT4','trazaT5'):
        values=data.GetPointData().GetArray(name)
        if values is not None: fields[name]=vtk_to_numpy(values)[connectivity].mean(axis=1)
    if 'U' not in fields or 'p' not in fields: raise ValueError('Corte sin U/p')
    return centres,areas,fields


def summarize(case,config,setting,time=None):
    grid,time=internal_mesh(case,time=time)
    rho=config['fisica']['rho_kg_m3']
    declarations=[('entrada', [.006,.12,.05],[1,0,0]),
                  ('subida', [.01,.12,.078],[0,0,1]),
                  ('antes_enderezador',[.012,.12,.15],[1,0,0]),
                  ('tras_enderezador',[.028,.12,.15],[1,0,0])]
    declarations += [('camara_'+str(i),[x,.12,.15],[1,0,0]) for i,x in enumerate(np.linspace(.065,.36,10))]
    declarations += [('tras_rejilla',[.382,.12,.15],[1,0,0]),
                     ('colector',[.32,.12,.075],[0,0,-1]),
                     ('descarga',[.395,.12,.016],[1,0,0])]
    sections=[]; images=[]
    for name,point,normal in declarations:
        centres,areas,fields=cut(grid,point,normal)
        # Camera-only regions exclude lower discharge channels on the same plane.
        mask=np.ones(len(areas),bool)
        if name.startswith('camara') or 'enderezador' in name or name=='tras_rejilla':
            mask &= (centres[:,2]>=.09)&(centres[:,2]<=.207)
        elif name in ('entrada','subida'): mask &= centres[:,0]<.025
        elif name=='colector': mask &= (centres[:,0]>.256)&(centres[:,0]<.39)
        elif name=='descarga': mask &= centres[:,2]<.03
        centres,areas=centres[mask],areas[mask]; fields={k:v[mask] for k,v in fields.items()}
        if len(areas)==0 or areas.sum()<=0: raise ValueError('Sección de diagnóstico vacía: '+name)
        velocity=fields['U']; axial=velocity@np.array(normal); signed=areas*axial
        q=float(signed.sum()); p=float((areas*fields['p']*rho).sum()/areas.sum())
        dynamic=fields['p']*rho+.5*rho*(velocity**2).sum(axis=1)
        pt=float((signed*dynamic).sum()/q) if abs(q)>1e-12 else None
        bins=[]
        if name.startswith('camara'):
            for yy in range(3):
                for zz in range(3):
                    select=(centres[:,1]>=.0075+.225*yy/3)&(centres[:,1]<.0075+.225*(yy+1)/3)&(centres[:,2]>=.09+.117*zz/3)&(centres[:,2]<.09+.117*(zz+1)/3)
                    bins.append(float(signed[select].sum()))
        sections.append(dict(id=name,punto_m=point,normal=normal,area_m2=float(areas.sum()),caudal_m3_s=q,
            presion_media_pa=p,presion_total_ponderada_pa=pt,
            fraccion_area_retroceso=float(areas[axial<0].sum()/areas.sum()),reparto_3x3_m3_s=bins,
            transporte={n:float((signed*values).sum()) for n,values in fields.items() if n.startswith('traza')},
            clasificacion='resultado_calculado'))
        # Deterministic subsampling for an offline local 2D plot; full fields stay in cases.
        keep=np.arange(0,len(areas),max(1,math.ceil(len(areas)/3000)))
        images.append(dict(id=name,centros_m=centres[keep].tolist(),velocidad_m_s=velocity[keep].tolist(),
                           presion_pa=(fields['p'][keep]*rho).tolist(),
                           trazas={n:v[keep].tolist() for n,v in fields.items() if n.startswith('traza')}))
    values={n:vtk_to_numpy(grid.GetCellData().GetArray(n)) for n in config['fisica']['trazador']['campos'] if grid.GetCellData().GetArray(n)}
    for n,v in values.items():
        if not np.isfinite(v).all() or v.min() < -1e-6 or v.max()>1+1e-6:
            raise ValueError('Transporte pasivo no acotado: '+n)
    report=dict(id=setting['id'],tiempo=time,secciones=sections,campos_pasivos=list(values),
                clasificacion='resultado_calculado',validacion_fisica=False,gotas_simuladas=False)
    (case/'cortes-visor.json').write_text(json.dumps(images,allow_nan=False)+'\n')
    (case/'diagnostico-secciones.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
    return report


def compare_meshes(results,config):
    medium=next(r for r in results if r['id']=='M12-U030-SST-media-HISTORICA')
    fine=next(r for r in results if r['id']=='M12-U030-SST-fina-HISTORICA')
    pressure=abs(medium['presion_necesaria_pa']/fine['presion_necesaria_pa']-1)
    differences=[]
    for a,b in zip(medium['diagnostico']['secciones'],fine['diagnostico']['secciones']):
        if a['id']!=b['id']: raise ValueError('Secciones de mallas desordenadas')
        if a['reparto_3x3_m3_s']:
            aa=np.array(a['reparto_3x3_m3_s']); bb=np.array(b['reparto_3x3_m3_s'])
            # Relative L1 distribution error, weighted by actual total flow.
            differences.append(dict(seccion=a['id'],error=float(np.abs(aa-bb).sum()/np.abs(bb).sum())))
    if not differences: raise ValueError('Falta reparto por secciones para comparar mallas')
    result=dict(diferencia_presion=pressure,diferencias_reparto=differences,
                aprobado=max([pressure]+[r['error'] for r in differences])<config['criterios']['diferencia_mallas_max'])
    if not result['aprobado']: raise ValueError('Diferencia entre mallas >=5%: '+json.dumps(result))
    return result


def mesh_resolution(case,config,registered):
    """Count actual intersected cells across registered openings, in SI."""
    grid,_=internal_mesh(case,time=0)
    locator=vtk.vtkStaticCellLocator(); locator.SetDataSet(grid); locator.BuildLocator()
    checks=[]
    def crossing(name,a,b,minimum):
        # Stay 0.01% inside nominal edges to avoid ambiguous wall vertices.
        ids=[locator.FindCell(p.tolist()) for p in np.array(a)[None,:]+np.linspace(.0001,.9999,257)[:,None]*(np.array(b)-a)[None,:]]
        cells=len(set(i for i in ids if i>=0)); missing=sum(i<0 for i in ids)
        check=dict(id=name,celdas_intersectadas=cells,minimo=minimum,puntos_fuera_aire=missing,
                   puntos_muestreados=len(ids),inicio_m=a,fin_m=b,aprobado=cells>=minimum and missing<=2)
        checks.append(check)
    for n in registered['boquillas']:
        x,y,z=n['punta_si_m']
        for axis in (1,2):
            a=[x+.0002,y,z]; b=a.copy(); a[axis]-=.001; b[axis]+=.001
            crossing(n['ramal']+'_'+str(axis),a,b,config['mallas']['celdas_min_diametro_punta'])
    for module,ybase in enumerate((.019,.123)):
        for a in range(10):
            for b in range(11):
                y=ybase+a*.0098; z=.093+b*.00945
                crossing(f'enderezador_{module}_{a}_{b}',[.0192,y+.00435,z],[.0192,y+.00435,z+.00835],config['mallas']['celdas_min_paso'])
    for i in range(11):
        z=.094+i*.009
        crossing('rejilla_'+str(i),[.377,.12,z],[.377,.12,z+.006],config['mallas']['celdas_min_paso'])
    result=dict(aprobado=all(c['aprobado'] for c in checks),clasificacion='comprobacion_malla_real',
                metodo='Localización de celdas a lo largo del paso; incluye detección de puntos en sólido',comprobaciones=checks)
    (case/'verificacion-resolucion.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    if not result['aprobado']:
        failures=[c['id'] for c in checks if not c['aprobado']]
        raise ValueError('Pasos bloqueados o insuficientemente resueltos: '+', '.join(failures[:20]))
    return result


def steady_integral_stability(case,config,setting,pressure):
    from openfoam_a12 import pressure_gradient
    saved=pressure_gradient(case);last=saved[-1][0]
    selected=[t for t,_ in saved if t>=last-config['criterios']['ventana_estabilizacion']]
    if len(selected)<3: raise ValueError('Faltan tres campos para estabilización de secciones')
    snapshots=[summarize(case,config,setting,time=t) for t in selected]
    reference=snapshots[-1]['secciones'];errors=[]
    for snapshot in snapshots[:-1]:
        for early,final in zip(snapshot['secciones'],reference):
            if early['id']!=final['id']: raise ValueError('Secciones de estabilización desordenadas')
            qerror=abs(early['caudal_m3_s']-final['caudal_m3_s'])/setting['caudal_fan_m3_s']
            perror=abs(early['presion_media_pa']-final['presion_media_pa'])/max(abs(pressure),1e-15)
            aa=np.array(early['reparto_3x3_m3_s']);bb=np.array(final['reparto_3x3_m3_s'])
            distribution=float(np.abs(aa-bb).sum()/max(np.abs(bb).sum(),1e-15)) if len(aa) else 0
            errors.append(dict(iteracion=snapshot['tiempo'],seccion=final['id'],caudal=qerror,
                               presion_sobre_impulsion=perror,reparto=distribution))
    maximum=max(max(e['caudal'],e['presion_sobre_impulsion'],e['reparto']) for e in errors)
    result=dict(aprobado=maximum<config['criterios']['deriva_integrales_max'],iteraciones=selected,
                tiempo_fisico_s=None,errores=errors,maximo=maximum,clasificacion='resultado_calculado')
    (case/'verificacion-estabilizacion.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    if not result['aprobado']: raise ValueError('Presión o reparto por secciones sin estabilizar')
    return result
