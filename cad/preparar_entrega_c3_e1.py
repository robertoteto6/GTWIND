"""Offline review artifacts; verification results remain authoritative."""
import csv,json,hashlib,shutil
from pathlib import Path
import trimesh
from preparar_electronica_c3 import ROOT,EDA,OUT,dump,parse
from preparar_recorridos_c3 import viewer

def main():
 for name in ['erc','erc-sistema','drc']:
  r=json.loads((OUT/(name+'.json')).read_text());assert not r.get('violations') and not r.get('unconnected_items') and not r.get('schematic_parity') and not any(s['violations'] for s in r.get('sheets',[])) and not r['ignored_checks'], name
 e=json.loads((ROOT/'data/c3-electronica.json').read_text());c=json.loads((ROOT/'data/c3-electromontaje.json').read_text());out=ROOT/c['salida']
 report=json.loads((out/'verificacion-montaje.json').read_text());assert report['pruebas_digitales_superadas']
 cat=json.loads((out/'catalogo.json').read_text());scene=trimesh.load(out/'3d/vitrina-ensamblada.glb',force='scene');meshes={}
 for n in scene.graph.nodes_geometry:
  t,g=scene.graph[n];v=scene.geometry[g].copy();v.apply_transform(t);v.apply_scale(1000)
  if n.startswith(('ref_control_COMP_','ref_control_PCB_C3','ref_control_NANO','ref_control_SOCKET')):v.visual.vertex_colors=[55,154,119,255]
  if n.startswith('ref_recorrido_'):v.visual.vertex_colors=[38,143,172,255] if n in ['ref_recorrido_T'+str(i) for i in range(1,6)]+['ref_recorrido_COMUN'] else [219,145,48,255]
  meshes[n]=v
 viewer(out,c,meshes,report['rutas']);html=(out/'visor-recorridos.html').read_text()
 html=html.replace('C3-R1 sobre M8','C3-E1 · C3-M11').replace('Recorridos de cables y tubos','Electrónica compacta y cableado').replace('Piezas impresas M8','Piezas impresas M11')
 html=html.replace('<option value="routes">','<option value="control" selected>Detalle del control</option><option value="routes">')
 html=html.replace('Mostrar vidrio</label>','Mostrar vidrio</label><label><input type="checkbox" id="caps">Mostrar tapas de acceso</label><label><input type="checkbox" id="tray" checked>Mostrar fusibles</label>')
 a=html.index('<p class="small">');b=html.index('<div id="details"></div>',a)
 html=html[:a]+'''<p class="small">Nano ESP32 desmontable; ESP32-S3 N16R8 fuera de la vitrina para banco. Doce rutas eléctricas y seis tubos conservados. Esquemas y placa pasan las comprobaciones nativas. Programa seco: niebla y radios apagados. Sin fabricación liberada.</p>
 <p><a href="LEEME.md">Guía</a> · <a href="verificacion-montaje.json">Montaje</a> · <a href="recorridos.csv">Longitudes</a> · <a href="../c3-electronica-20261006/conexiones.md">Conexiones</a> · <a href="../c3-electronica-20261006/arquitectura.svg">Alimentación</a></p>'''+html[b:]
 html=html.replace("if(o.name==='ref_coche_reserva')return false;", "if(o.name==='ref_coche_reserva')return false;if(!document.getElementById('caps').checked&&/^(registro_|tapa_control|suelo_camara_|ref_fijacion_m11_registro_)/.test(o.name))return false;if(!document.getElementById('tray').checked&&/^(bandeja_fusibles|ref_control_HF)/.test(o.name))return false;if(mode==='control')return !/^ref_recorrido_(T[1-5]|COMUN)$/.test(o.name)&&/^(caja_control_seca|tapa_control|registro_|bandeja_fusibles|soporte_nano_|ref_control_|ref_conector_LED_|ref_fijacion_m11_|ref_recorrido_)/.test(o.name)&&(!o.name.startsWith('ref_recorrido_')||selected==='all'||o.name==='ref_recorrido_'+selected);")
 html=html.replace('center=[200,120,100]',"center=document.getElementById('mode').value==='control'?[174,65,36]:[200,120,100]")
 html=html.replace('s=zoom/235*Math.min(1,aspect*.92)',"s=zoom/(document.getElementById('mode').value==='control'?95:235)*Math.min(1,aspect*.92)")
 html=html.replace('Rojo: interferencias detectadas; verde: envolvente nominal libre.','Geometría nominal; conexiones comerciales y flexión de los mazos pendientes de medir.')
 html=html.replace("window.addEventListener('resize',view);view();", "for(const id of ['caps','tray'])document.getElementById(id).addEventListener('change',view);window.addEventListener('resize',view);view();")
 html=html.replace('Longitud entre puntos de servicio; sin interiores, racores ni holgura de mantenimiento. No usar para corte definitivo.','Longitud de eje calculada. Los mazos ramificados suman sus tramos; las reservas de servicio se indican en el CSV. No son longitudes de corte.')
 html=html.replace('</style>','nav label{min-width:0;max-width:100%}nav select{min-width:0;max-width:100%;flex:1}</style>')
 (out/'visor-vitrina.html').write_text(html);(out/'visor-recorridos.html').unlink()
 with (out/'recorridos.csv').open('w',newline='') as f:
  w=csv.writer(f);w.writerow(['ruta','diametro_reserva_mm','radio_objetivo_mm','longitud_eje_o_suma_tramos_mm','reserva_mantenimiento_propuesta_mm','corte_mm','radio_comercial_confirmado','criterio'])
  for r in c['rutas_electricas']:
   reserve=e['reservas_mantenimiento_mm']['pares_LED' if r['id'].startswith('LED-') else 'fan' if r['id']=='FAN' else 'pot' if r['id']=='POT' else 'alimentacion' if r['id']=='ALIMENTACION' else 'GROVE_ORIGINAL' if r['id']=='GROVE_ORIGINAL' else 'MCU']
   w.writerow([r['id'],r['diametro_mm'],r['radio_objetivo_mm'],round(r['longitud_centrolinea_mm'],3),reserve,'',False,r.get('criterio_longitud','Distancia de eje entre puntos de servicio; terminales candidatos')])
 for filename,fields,rows in [('piezas.csv',['archivo','cantidad','grupo','sha256'],cat['piezas']),('fijaciones.csv',['id','grupo','longitud_mm','cabeza'],cat['fijaciones'])]:
  with (out/filename).open('w',newline='') as f:
   w=csv.DictWriter(f,fields,extrasaction='ignore');w.writeheader();w.writerows(rows)
 placement=json.loads((EDA/'colocacion.json').read_text());placement['ruteada']=True;dump(EDA/'colocacion.json',placement)
 with (OUT/'bom-placa.csv').open('w',newline='') as f:
  w=csv.writer(f);w.writerow(['referencia','id_logico','cantidad','valor','huella','X_mm','Y_mm'])
  for p in placement['componentes']:w.writerow([p['ref'],p['id'],1,p['value'],p['kind'],*p['at']])
 pcb=parse((EDA/'gtwind-c3-e1.kicad_pcb').read_text());routing=json.loads((OUT/'ruteo.json').read_text())
 routing.update(segmentos_nativos=sum(isinstance(x,list) and x[0]=='segment' for x in pcb),vias_nativas=sum(isinstance(x,list) and x[0]=='via' for x in pcb),validacion_nativa_pendiente=False)
 dump(OUT/'ruteo.json',routing)
 # Editable architecture drawing. No browser library or network needed.
 s=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1100 770"><rect width="1100" height="770" fill="#f5f4f1"/><g font-family="Arial,sans-serif" fill="#243447">','<text x="40" y="44" font-size="27">GTWIND · C3-E1 · Una fuente de 12 V</text>']
 def box(x,y,w,title,detail):
  s.append(f'<rect x="{x}" y="{y}" width="{w}" height="78" rx="9" fill="white" stroke="#71848e"/><text x="{x+14}" y="{y+29}" font-size="19">{title}</text><text x="{x+14}" y="{y+55}" font-size="13">{detail}</text>')
 def line(x,y,xx,yy):s.append(f'<path d="M{x} {y} L{xx} {yy}" stroke="#a56728" stroke-width="3" fill="none"/>')
 box(40,95,220,'12 V externo','GND común · sin compra ni montaje');box(300,95,170,'F12 · 2 A','Protección principal candidata');line(260,134,300,134)
 for y,title,detail in [(230,'FFAN · 0,5 A','Corte positivo QFAN + permiso PG'),(350,'FLED · 1 A','Cuatro secciones LED en paralelo'),(470,'FBUCK · 1,5 A','TSR 1-2450 → 5 V independiente'),(590,'FCTRL · 1 A','DCTRL A → K (banda) hacia VIN')]:
  box(300,y,340,title,detail);line(385,173,385,y)
 box(730,230,310,'Ventilador original','PWM 25 kHz · tacómetro a 3,3 V');box(730,350,310,'4 × LED · mando común','AHCT a 5 V → IRLZ44N');box(730,470,310,'Driver y transductor Grove','Cable original conservado · niebla OFF');box(730,590,310,'Nano ESP32 desmontable','VIN protegido · GPIO y supervisión 3,3 V')
 for y in (269,389,509,629):line(640,y,730,y)
 s.append('<text x="40" y="710" font-size="16">USB del Nano: D2 interno puede alimentar VIN. DCTRL bloquea el retorno de potencia al bus de cargas.</text><text x="40" y="739" font-size="14">VBUS sin cargas. N16R8 por USB propio en banco; no conectar 12 V a su placa desconocida.</text></g></svg>')
 (OUT/'arquitectura.svg').write_text(''.join(s))
 summary=dict(revisiones=['C3-E1','C3-M11'],fecha='2026-10-07',placa_mm=[85,30],componentes_placa=47,pads=151,ERC_placa=0,ERC_sistema=0,DRC=0,advertencias_nativas=0,comprobaciones_ocultadas=[],piezas_m11=len(cat['piezas']),piezas_m10_identicas=len(cat['piezas_m10_identicas']),pares_M3=len(cat['fijaciones']),rutas_electricas=12,tubos_conservados=6,geometria_nominal_y_galga_libres=True,mantenimiento_rigido_estados_verificado=True,retirada_inicial_arnes_validada=False,flexion_mazos_verificada=False,firmware_cargado=False,ensayos_fisicos=0,fabricacion_liberada=False,pendiente=['Medidas comerciales de cables/conectores y radio mínimo permitido','Desconexión inicial y flexión con las reservas propuestas','Arranque, transitorios, fusibles, brownout, disipación y tacómetro reales','Ventilación y sellado del depósito, aerosol y simulador'])
 dump(OUT/'resumen-entrega.json',summary)
 print(json.dumps(summary,ensure_ascii=False))
if __name__=='__main__':main()
