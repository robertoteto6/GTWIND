"""Native syntax and constant-scalar test. All artificial fields stay temporary."""
import sys,tempfile,copy,json
from pathlib import Path
sys.path.insert(0,str(Path.cwd()/'cad'));import circuito_aire_a12 as a;import openfoam_a12 as of
c=a.resolve()
with tempfile.TemporaryDirectory(prefix='gtwind-a12-motor-fixture-') as temp:
 out=Path(temp); engine=of.runtime(c,out);case=out/'conducto';of.analytic_case(case,c)
 of.foam_file(case/'system/fvConstraints','fanIdeal { type meanVelocityForce; cellZone { type cylinder; point1 (0 .005 .005); point2 (.1 .005 .005); radius .02; } Ubar (.02 0 0); relaxation .5; }')
 of.foam_file(case/'constant/momentumTransport','simulationType RAS; RAS { model kOmegaSST; turbulence on; viscosityModel Newtonian; }')
 for field,initial,dim,wall in [('k',6e-8,'[0 2 -2 0 0 0 0]','kqRWallFunction'),('omega',.0559,'[0 0 -1 0 0 0 0]','omegaWallFunction'),('nut',0,'[0 2 -1 0 0 0 0]','nutkWallFunction')]:
  of.foam_file(case/'0'/field,f'dimensions {dim}; internalField uniform {initial}; boundaryField {{ entrada {{ type cyclic; }} salida {{ type cyclic; }} paredes {{ type {wall}; value uniform {initial}; }} }}','volScalarField')
 p=case/'system/controlDict';s=p.read_text().replace('endTime 1000','endTime 5').replace('writeInterval 100','writeInterval 1');of.write(p,s)
 of.push_case(engine,'conducto',case)
 for command,label in [(['blockMesh'],'block'),(['foamRun'],'solver')]:of.execute(engine,'conducto',command,case/'logs'/(label+'.log'),timeout=120)
 of.pull_case(engine,'conducto',case);print('SST + cylinder zone: OK',flush=True)
 c=copy.deepcopy(c);c['fisica']['trazador']['duracion_s']=.02
 passive=out/'pasivo';patches={'entrada':'entrada','salida':'salida','paredes':'paredes','T1':'entrada','T2':'entrada','T3':'entrada','T4':'entrada','T5':'entrada'}
 of.passive_case(case,passive,c,{},patches)
 for i,field in enumerate(c['fisica']['trazador']['campos']):
  of.foam_file(passive/'0'/field,f'dimensions [0 0 0 0 0 0 0]; internalField uniform {(i+1)/10}; boundaryField {{ entrada {{ type cyclic; }} salida {{ type cyclic; }} paredes {{ type zeroGradient; }} }}','volScalarField')
 p=passive/'system/controlDict';of.write(p,p.read_text().replace('writeInterval .1','writeInterval .01'))
 of.push_case(engine,'pasivo',passive);of.execute(engine,'pasivo',['foamRun'],passive/'logs/solver.log',timeout=120);of.pull_case(engine,'pasivo',passive)
 from postproceso_cfd_a12 import internal_mesh
 from vtk.util.numpy_support import vtk_to_numpy
 import numpy as np
 grid,t=internal_mesh(passive)
 for i,field in enumerate(c['fisica']['trazador']['campos']):
  values=vtk_to_numpy(grid.GetCellData().GetArray(field))
  if not np.allclose(values,(i+1)/10,rtol=1e-9,atol=1e-10):raise ValueError('Scalar invariance failed: '+field)
 print('Five frozen-flow passive scalars + VTK reading: OK',flush=True)
