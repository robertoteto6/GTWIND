"""Readable pin tables derived from the electrical contracts, not hand copies."""
import csv, json, hashlib, shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'outputs/c3-electronica-20261006'

def main():
 (OUT/'fuentes').mkdir(parents=True,exist_ok=True)
 for p in (ROOT/'data/fuentes/c3-e1').glob('*.pdf'):shutil.copyfile(p,OUT/'fuentes'/p.name)
 for output,name in [('c3-electronica-20261006','electronica-LEEME.md'),('c3-electromontaje-20261006','montaje-LEEME.md')]:shutil.copyfile(ROOT/'docs/entrega-c3-e1'/name,ROOT/'outputs'/output/'LEEME.md')
 c=json.loads((ROOT/'data/c3-electronica.json').read_text())
 lines=['# C3-E1 · Conexiones y polaridad','','[Guía completa](../../docs/28-electronica-compacta-c3.md) · [Placa](esquema-placa.pdf) · [Sistema](esquema-sistema.pdf) · [Alimentación](arquitectura.svg)','','## Pads de placa','','Vista desde componentes: X hacia la derecha, Y hacia abajo; origen local (0,0). Coordenadas en mm. J1–J5 son pads cableables, no conectores comerciales certificados. Pin 1 por coordenada, nunca por color del hilo. El arnés H tiene otra nomenclatura.','','| Grupo | Ref. KiCad | Pad | Red | X | Y | Destino lógico |','| --- | --- | --- | --- | --- | --- | --- |']
 for p in csv.DictReader((OUT/'conexiones-placa.csv').open()):
  lines.append('| '+ ' | '.join([p['grupo'],p['referencia_KiCad'],p['pad'],p['red'],f"{float(p['X_local_mm']):.2f}",f"{float(p['Y_local_mm']):.2f}",p['correspondencia']])+' |')
 lines+=['','## Interfaces del arnés','','Asignaciones lógicas del diseño. Los alojamientos, contactos, llaves, numeración física y colores comerciales quedan pendientes de identificar/medir. HMCU se corresponde uno a uno con J1; HPOWER con J4. HCTRL, potenciómetro y pulsador van directamente al controlador.','','| Interfaz | Terminal lógico | Red / polaridad |','| --- | --- | --- |']
 for name,ns in c['interfaces_arnes'].items():
  for pin,net in ns.items():lines.append(f'| {name} | {pin} | {net} |')
 lines+=['','**Atención a la correspondencia LED:** J5 pad 1 es positivo +12V_LED y pad 2 es negativo conmutado. En HLEDSTAR/HLED1–4, el terminal lógico 1 es negativo conmutado y 2 positivo. No trasladar el número de pad al número del arnés. Los pines 3/4 de los candidatos SM-4 quedan NC. Cuatro ramas en paralelo; no existe selección individual.','','Grove de control: HGROVE 1 GND, 2 +5V_MIST, 3 SIG, 4 NC. No confundir con el cable original del transductor, que se conserva completo. Ventilador: 1 GND, 2 +12V_FAN después del corte positivo, 3 tacómetro bruto, 4 PWM de drenador abierto. Su conector original y su sentido físico requieren contraste con la referencia real.','','## Nano ESP32 desmontable','','[Pinout oficial](https://docs.arduino.cc/resources/pinouts/ABX00083-full-pinout.pdf). Referencias JP1/JP2 según esquema oficial, no según un adaptador. En el CAD candidato USB queda hacia −X: JP1 es la fila analógica (Y=61,62); JP2 la digital (Y=46,38). JP1 pin 1 está al extremo USB; JP2 pin 15 está al extremo USB. Alturas y formato comercial todavía sin medir.','','| Función | Etiqueta | GPIO | Header | Pin oficial | Centro CAD candidato mm |','| --- | --- | --- | --- | --- | --- |']
 for name,p in c['nano_terminales'].items():
  label=p.get('etiqueta_nano',{'rail_3v3':'3V3','VIN':'VIN','GND':'GND','VBUS':'VBUS'}[name] if name not in c['pines'] else '')
  lines.append(f"| {name} | {label} | {p.get('gpio','—')} | {p['header']} | {p['posicion']} | {p['centro_cad_candidato_mm']} |")
 lines+=['','JP1/12 VBUS queda NC. Potenciómetro: extremos a GND y 3V3, cursor a A0/GPIO1; al invertir extremos cambia el sentido del ajuste. Pulsador: contacto entre D2/GPIO5 y GND; entrada con pull-up. No aplicar 5 V a GPIO.','','## Protección VIN y banco N16R8','','Nano: entrada 12 V → F12 → FCTRL → **DCTRL A → K (banda) → VIN**. DCTRL externo en serie, enfundado, fuera de la PCB. El diodo D2 interno del Nano permite VUSB→VIN; DCTRL bloquea el retorno de potencia hacia el bus de 12 V. No elimina fugas ni sustituye un ensayo de alimentación parcial. Masa común. VBUS no alimenta cargas.','','N16R8: GPIO iguales a la tabla anterior, pero sin asignar posiciones de header de un carrier desconocido. Usar su USB propio en banco, conectar solo GND/3V3/señales compatibles. **No conectar 12 V ni VIN_CTRL a la placa N16R8.**','','## Rutas y reservas','','[CSV de recorridos](../c3-electromontaje-20261006/recorridos.csv) y [visor](../c3-electromontaje-20261006/visor-vitrina.html). Doce envolventes de cableado; los mazos ramificados suman tramos de varios hilos aislados. Los abanicos finales hasta terminales no están medidos. Distancias de eje y reservas propuestas no son longitudes de corte.','','Niebla OFF y radios sin iniciar. ERC/DRC sin exclusiones; comprobaciones digitales de topología y espacio. Componentes, fugas, arranque, radii comerciales, flexión y retirada inicial del arnés pendientes. Sin fabricación liberada.']
 (OUT/'conexiones.md').write_text('\n'.join(lines)+'\n')
 sources=[('nano-esquema-oficial.pdf','https://docs.arduino.cc/resources/schematics/ABX00083-schematics.pdf'),('nano-pinout-oficial.pdf','https://docs.arduino.cc/resources/pinouts/ABX00083-full-pinout.pdf')]
 entries=[]
 for name,url in sources:
  p=OUT/'fuentes'/name
  entries.append(dict(ruta=str(p.relative_to(ROOT)),entrada=str((ROOT/'data/fuentes/c3-e1'/name).relative_to(ROOT)),url=url,consultado='2026-10-07',sha256=hashlib.sha256(p.read_bytes()).hexdigest()))
 (OUT/'fuentes/fuentes.json').write_text(json.dumps(entries,ensure_ascii=False,indent=2)+'\n')
 print('Connections and official-source provenance written')
if __name__=='__main__':main()
