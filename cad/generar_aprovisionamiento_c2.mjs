// C2-E2: digital costing and harness definition. Never contacts hardware or orders.
import fs from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { Workbook, SpreadsheetFile } from '@oai/artifact-tool';

const root = path.dirname(path.dirname(fileURLToPath(import.meta.url)));
const out = path.join(root, 'outputs/01a1015c-b590-73d0-8893-10f483f62665');
await fs.mkdir(out, { recursive: true });
const base = JSON.parse(await fs.readFile(path.join(root, 'data/c2-desarrollo-digital.json'), 'utf8'));
const quote = {
  PS12: { precio: 15.4638, proveedor: 'DigiKey España', base: 'IVA incluido; neto publicado 12,78 €', disponibilidad: '268 ud publicadas', url: 'https://www.digikey.es/es/products/detail/mean-well-usa-inc/GST25E12-P1J/7703666' },
  PS5: { precio: 15.4638, proveedor: 'DigiKey España', base: 'IVA incluido; neto publicado 12,78 €', disponibilidad: '8 ud publicadas; revisar vendedor', url: 'https://www.digikey.es/es/products/detail/mean-well-usa-inc/GST25E05-P1J/7703663' },
  MCU: { precio: 28.6407, proveedor: 'Farnell España', base: 'IVA incluido; importe publicado', disponibilidad: 'Confirmar al cerrar cotización', url: 'https://es.farnell.com/arduino/a000066/arduino-uno-placa-de-evaluaci/dp/2075382' },
  MIST: { precio: 8.9, proveedor: 'BerryBase Alemania', base: 'IVA incluido en web alemana; revisar destino España', disponibilidad: '4 ud publicadas; entrega España sin confirmar', url: 'https://www.berrybase.de/seeed-grove-modul-fuer-vernebelung-von-wasser' }
};
const names = ['Fuente 12 V', 'Fuente 5 V de cargas', 'Alimentación USB de Uno', 'Arduino Uno R3', 'Ventilador', 'Kit de atomización', 'Tira LED de 1 m', 'MOSFET de luz', 'NPN de PWM', 'Resistencia 330 Ω', 'Resistencia 1 kΩ', 'Resistencias 10 kΩ', 'Potenciómetro 10 kΩ', 'Pulsador', 'Fusible entrada 12 V', 'Fusible ventilador', 'Fusible LED', 'Fusible atomizador', 'Cable flexible', 'Arnés y conexiones'];
const items = base.componentes.map((p, i) => ({ ...p, nombre: names[i], precio_unitario_eur: quote[p.id]?.precio ?? null, observacion_precio: quote[p.id] ?? null }));
items.find(p => p.id === 'MIST').referencia = 'Seeed 101020090, driver y transductor originales';
items.find(p => p.id === 'WIRE').especificacion = 'Cobre flexible AWG22 / 0,33 mm² para JST SM; diámetro de aislamiento 1,2–1,8 mm. Longitud y capacidad térmica pendientes';
items.find(p => p.id === 'F12').especificacion = 'Solo fusible candidato 1,5 A para entrada 12 V; portafusible incluido en HARNESS';
items.find(p => p.id === 'HARNESS').especificacion = 'JST SM 2/3/4 vías para 5 V / 12 V / LED; ventilador con su conector original. Incluye contactos, adaptaciones P1J retenidas, interfaz Grove y portafusibles, sin duplicar fusibles ni cable';
const more = [
  ['CAR', 'Huracán Performante 1:18', 1, 'ud', 'Maisto 31391, referencia y medidas pendientes'],
  ['ACR', 'Ventanas acrílicas cortadas', 1, 'lote de 3', '3 mm: 2 × 419 × 150,5 mm y 1 × 419 × 422 mm'],
  ['PRINT', 'Fabricación de 111 piezas', 1, 'lote', '72 STL únicos; material, horas y consumo por laminar'],
  ['SCREW', 'Tornillería y fijaciones', 1, 'lote', 'Desglosar conforme al catálogo C2-D1; no son 134 tornillos por contar recorridos'],
  ['TUBE', 'Tubos, puntas y racores', 1, 'lote', 'Una salida inicial; longitud y referencias pendientes'],
  ['VESSEL', 'Vaso y montaje de mecha', 1, 'conjunto', 'Reserva CAD Ø50 × 70 mm; vaso y apoyo reales sin elegir'],
  ['SEAL', 'Juntas y consumibles', 1, 'lote', 'Capota, ventanas, retención de cables y limpieza; selección pendiente'],
  ['MARGIN', 'Reserva para ajustes', null, 'lote', 'Asignar una cantidad y coste explícitos al cerrar el presupuesto']
];
for (const [id, nombre, cantidad, unidad, especificacion] of more) items.push({ id, nombre, cantidad, unidad, referencia: null, especificacion, estado: 'pendiente de definición/cotización', fuente: 'docs/06-vitrina-completa-digital.md', precio_unitario_eur: null, observacion_precio: null });

const connectors = [
  { id: 'J5', vias: 2, pin_housing: 'SMR-02V-B', socket_housing: 'SMP-02V-BC', asignacion: { '1': 'GND', '2': '+5V_MIST' } },
  { id: 'J12', vias: 3, pin_housing: 'SMR-03V-B', socket_housing: 'SMP-03V-BC', asignacion: { '1': 'GND', '2': '+12V', '3': 'NC, cavidad vacía' } },
  { id: 'JLED', vias: 4, pin_housing: 'SMR-04V-B', socket_housing: 'SMP-04V-BC', asignacion: { '1': 'LED_NEG_CONMUTADO', '2': '+12V_LED', '3': 'NC, cavidad vacía', '4': 'NC, cavidad vacía' } }
];
// Logical nets, labels first. This is not a board layout or a pin-view drawing.
const nets = [
  ['GND', ['PS12:-', 'PS5:-', 'J12:1', 'J5:1', 'FAN:1', 'GROVE:GND', 'QLED:S', 'QPWM:E', 'UNO:GND', 'POT:extremo_GND', 'BUTTON:2']],
  ['+12V_PRE_F12', ['PS12:+', 'J12:2', 'F12:entrada']],
  ['+12V_FUSIBLE', ['F12:salida', 'FFAN:entrada', 'FLED:entrada']],
  ['+12V_FAN', ['FFAN:salida', 'FAN:2']],
  ['+12V_LED', ['FLED:salida', 'JLED:2', 'LED:+']],
  ['LED_NEG_CONMUTADO', ['LED:-', 'JLED:1', 'QLED:D']],
  ['+5V_PRE_FMIST', ['PS5:+', 'J5:2', 'FMIST:entrada']],
  ['+5V_MIST', ['FMIST:salida', 'GROVE:VCC']],
  ['+5V_LOGICA', ['UNO:5V', 'POT:extremo_5V', 'RBASE:2', 'RTACH:2']],
  ['BUTTON_SIGNAL', ['UNO:D2', 'BUTTON:1']],
  ['MIST_SIG', ['UNO:D3', 'GROVE:SIG', 'RSIG:1']],
  ['MIST_SIG_PULLDOWN', ['RSIG:2', 'GND']],
  ['LED_MANDO', ['UNO:D4', 'RG:1']],
  ['LED_GATE', ['RG:2', 'QLED:G', 'RGATE:1']],
  ['LED_GATE_PULLDOWN', ['RGATE:2', 'GND']],
  ['PWM_MANDO_INVERTIDO', ['UNO:D9', 'RB:1']],
  ['PWM_BASE', ['RB:2', 'QPWM:B', 'RBASE:1']],
  ['PWM_FAN', ['QPWM:C', 'FAN:4']],
  ['TACH_PENDIENTE', ['FAN:3', 'UNO:D7', 'RTACH:1']],
  ['AJUSTE', ['POT:cursor', 'UNO:A0']]
].map(([nombre, terminales]) => ({ nombre, terminales }));
const wireScenarios = [
  ['Entrada 12 V interna', 12, 0.82875, 0.5],
  ['Ventilador', 12, 0.33, 0.5],
  ['LED, equivalente agregado', 12, 0.49875, 0.5],
  ['Atomizador', 5, 0.4, 0.5],
  ['Atomizador, cable de 1 m', 5, 0.4, 1]
].map(([rama, tension_v, corriente_a, longitud_ida_m]) => {
  const resistencia_bucle_ohm = 0.0175 * 2 * longitud_ida_m / 0.33;
  const caida_v = corriente_a * resistencia_bucle_ohm;
  return { rama, tension_v, corriente_a, longitud_ida_m, seccion_mm2: 0.33, resistencia_bucle_ohm, caida_v, caida_porcentaje: 100 * caida_v / tension_v };
});
const config = {
  revision: 'C2-E2', fecha: '2026-10-03', base_electrica: 'C2-E1', geometria_base: 'C2-D1', salida: path.relative(root, out),
  alcance: 'Plan digital de aprovisionamiento y arnés; sin compras ni fabricación', componentes: items,
  precios: { moneda: 'EUR', criterio: 'Precios unitarios publicados con impuestos, no oferta final para España. Portes pendientes. No se convierten USD ni se presume entrega', total_vitrina_eur: null, portes_eur: null, observaciones_con_precio: Object.keys(quote).length },
  conectores: { familia: 'JST SM', fuente: 'https://www.jst-mfg.com/product/pdf/eng/eSM.pdf', corriente_max_ficha_a: 3, cable_mm2: [0.08, 0.33], aislamiento_mm: [1.2, 1.8], conectores: connectors,
    contacto_pin: 'SYM-001T-P0.6', contacto_socket: 'SHF-001T-0.8BS', cantidad_pin: 6, cantidad_socket: 6, orientacion: 'Fuente: contactos hembra/socket; carga: contactos pin. Número estampado, no inferir izquierda/derecha',
    retencion_adaptaciones_p1j_resuelta: false, espacio_caja_verificado: false },
  redes: nets,
  controles_abiertos: ['Tacómetro 0–5 V por confirmar antes de conectar D7', 'Retención no intercambiable de las adaptaciones P1J', 'Fusibles DC: curvas, coordinación y portafusibles', 'Patillas reales y espacio de conectores', 'Disco, mecha, vaso y cámara libre sin cotas suficientes'],
  calculo_cable: { modelo: 'Cobre ideal a temperatura de referencia; resistividad supuesta 0,0175 Ω·mm²/m; ida y retorno iguales. Excluye contactos, fusibles, fuente y aumento térmico; no determina ampacidad', escenarios: wireScenarios },
  compras_realizadas: 0, impresiones_realizadas: 0, ensayos_fisicos_realizados: 0
};
await fs.writeFile(path.join(root, 'data/c2-aprovisionamiento.json'), JSON.stringify(config, null, 2) + '\n');

const wb = Workbook.create();
const budget = wb.worksheets.add('Presupuesto');
const refs = wb.worksheets.add('Referencias');
const first = 12, last = first + items.length - 1;
const money = '#,##0.00;(#,##0.00);"–"';
for (const sheet of [budget, refs]) {
  sheet.showGridLines = false;
  sheet.getRange(`A1:H${last + 2}`).format = { font: { name: 'Arial', size: 10, color: '#243046' }, verticalAlignment: 'center' };
}
budget.tabColor = '#22354F'; refs.tabColor = '#718299';
budget.getRange('A2').values = [['GTWIND · Presupuesto C2-E2']];
budget.getRange('A2:H2').format.font = { size: 14, bold: true };
budget.getRange('A3').values = [['Precios publicados el 03/10/2026; coste final y entrega a España pendientes.']];
budget.getRange('A4').values = [['Partidas con importe (€)']];
budget.getRange('D4').formulas = [[`=SUM(F${first}:F${last})`]];
budget.getRange('A5').values = [['Partidas pendientes']];
budget.getRange('D5').formulas = [[`=COUNTIF(G${first}:G${last},"Pendiente")+COUNTIF(G${first}:G${last},"Revisar")`]];
budget.getRange('A6').values = [['Portes con impuestos (€)']];
budget.getRange('D6').values = [[null]];
budget.getRange('A7').values = [['Total orientativo (€)']];
budget.getRange('D7').formulas = [[`=IF(AND(COUNT(F${first}:F${last})=${items.length},ISNUMBER(D6)),IF(D6>=0,SUM(F${first}:F${last})+D6,"Revisar portes"),"Pendiente")`]];
budget.getRange('F5').values = [['Cantidades y precios azules: editables.']];
budget.getRange('F6').values = [['Vacío = pendiente. Cero = coste cero/exclusión.']];
budget.getRange('A9').values = [['Incluye coche, carcasa y electricidad. Mano de obra propia y herramientas fuera del alcance.']];
budget.getRange('A10').values = [['El arnés incluye portafusibles y adaptaciones; el cable y los fusibles se cotizan en sus propias líneas.']];
budget.getRange('A11:H11').values = [['ID', 'Componente', 'Unidad', 'Cantidad', 'Unitario (€)', 'Importe (€)', 'Cotización', 'Pendiente de resolver']];
const notes = { PS12: 'P1J: evitar intercambio con 5 V', PS5: 'P1J: retención sin diseñar', MCU: 'Referencia A000066', FAN: 'ACFAN00306A; no sustituir por LN', MIST: 'IVA alemán; entrega a España por revisar', WIRE: 'Longitud pendiente; AWG22 / 0,33 mm²', HARNESS: 'Incluye 3 pares SM de 2/3/4 vías', USB: 'Fuente USB y cable USB-B incluidos en esta línea' };
budget.getRange(`A${first}:H${last}`).values = items.map(p => [p.id, p.nombre, p.unidad, p.cantidad, p.precio_unitario_eur, null, null, notes[p.id] ?? (p.observacion_precio ? '' : 'Referencia/precio pendientes')]);
for (let row = first; row <= last; row++) {
  budget.getRange(`F${row}`).formulas = [[`=IF(ISNUMBER(D${row}),IF(D${row}<0,"",IF(D${row}=0,0,IF(ISNUMBER(E${row}),IF(E${row}<0,"",D${row}*E${row}),""))),"")`]];
  budget.getRange(`G${row}`).formulas = [[`=IF(ISNUMBER(D${row}),IF(D${row}<0,"Revisar",IF(D${row}=0,"Excluido",IF(ISNUMBER(E${row}),IF(E${row}<0,"Revisar","Con importe"),"Pendiente"))),"Pendiente")`]];
}
budget.getRange(`D${first}:E${last}`).format.font.color = '#0000CC';
budget.getRange('D6').format = { fill: '#FFF1CE', font: { color: '#0000CC' } };
budget.getRange(`D${first}:D${last}`).setNumberFormat('0');
budget.getRange('D30').setNumberFormat('0.00');
budget.getRange(`E${first}:F${last}`).setNumberFormat(money);
budget.getRange('D4:D7').setNumberFormat(money); budget.getRange('D5').setNumberFormat('0');
budget.getRange('A7:D7').format = { fill: '#E5EBF2', font: { bold: true } };
budget.getRange(`D${first}:E${last}`).conditionalFormats.addCustom('ISBLANK(D12)', { fill: '#FFF1CE' });
budget.getRange(`G${first}:G${last}`).conditionalFormats.addCustom('G12="Pendiente"', { fill: '#FFF1CE' });
budget.getRange(`G${first}:G${last}`).conditionalFormats.addCustom('G12="Revisar"', { fill: '#FCE0DF', font: { color: '#A61D24', bold: true } });
budget.freezePanes.freezeRows(11);

refs.getRange('A2').values = [['GTWIND · Referencias y precios observados']];
refs.getRange('A2:G2').format.font = { size: 14, bold: true };
refs.getRange('A3').values = [['Precios originales conservados aquí. Los cambios de presupuesto se hacen en la primera hoja.']];
refs.getRange('A4').values = [['Sin precio: el enlace documenta el componente o la reserva CAD; no una cotización.']];
refs.getRange('A5:G5').values = [['ID', 'Referencia o alcance', 'Original (€)', 'Base y proveedor', 'Disponibilidad / estado', 'Consulta', 'Fuente']];
refs.getRange(`A6:G${items.length + 5}`).values = items.map(p => [p.id, p.referencia ?? p.especificacion, p.precio_unitario_eur, p.observacion_precio ? p.observacion_precio.proveedor + '. ' + p.observacion_precio.base : 'Sin precio', p.observacion_precio?.disponibilidad ?? p.estado, new Date('2026-10-03T12:00:00Z'), p.observacion_precio?.url ?? p.fuente ?? 'Selección de diseño C2-E2; sin proveedor']);
refs.getRange(`C6:C${items.length + 5}`).setNumberFormat(money);
refs.getRange(`F6:F${items.length + 5}`).setNumberFormat('dd/mm/yyyy');
refs.freezePanes.freezeRows(5);
for (const [sheet, header] of [[budget, 'A11:H11'], [refs, 'A5:G5']]) {
  sheet.getRange(header).format = { fill: '#22354F', font: { color: '#FFFFFF', bold: true }, horizontalAlignment: 'center', wrapText: true, rowHeight: 32 };
}
const bw = [85, 250, 85, 85, 105, 110, 110, 290];
const rw = [65, 300, 105, 305, 240, 105, 550];
bw.forEach((width, i) => budget.getRange(`${String.fromCharCode(65+i)}1:${String.fromCharCode(65+i)}${last}`).format.columnWidthPx = width);
rw.forEach((width, i) => refs.getRange(`${String.fromCharCode(65+i)}1:${String.fromCharCode(65+i)}${items.length + 5}`).format.columnWidthPx = width);
budget.getRange(`A${first}:H${last}`).format = { rowHeight: 32, wrapText: true };
refs.getRange(`A6:G${items.length + 5}`).format = { rowHeight: 60, wrapText: true };

// Recalculation checks use the same live model, restoring all changes.
const check = (value, expected, name) => { if (typeof expected === 'number' ? (typeof value !== 'number' || !Number.isFinite(value) || Math.abs(value - expected) > 1e-8) : value !== expected) throw new Error(`${name}: ${value} != ${expected}`); };
const val = cell => budget.getRange(cell).values[0][0];
const expected = items.reduce((sum,p) => sum + (p.cantidad ?? 0) * (p.precio_unitario_eur ?? 0), 0);
wb.recalculate();
check(val('D4'), expected, 'partial'); check(val('D5'), 24, 'missing'); check(val('D7'), 'Pendiente', 'total incomplete');
budget.getRange('D12').values = [[2]]; wb.recalculate(); check(val('D4'), expected + quote.PS12.precio, 'quantity change');
budget.getRange('D12').values = [[1]];
budget.getRange('D12').values = [[null]]; wb.recalculate(); check(val('D5'),25,'blank quantity');
budget.getRange('D12').values = [[0]]; wb.recalculate(); check(val('G12'),'Excluido','zero quantity'); check(val('F12'),0,'excluded amount');
budget.getRange('D12').values = [[1]];
budget.getRange('E12').values = [[null]]; wb.recalculate(); check(val('D5'),25,'blank price'); check(val('F12'),'','blank amount');
budget.getRange('E12').values = [[0]]; wb.recalculate(); check(val('F12'),0,'zero price'); check(val('D5'),24,'zero valid');
budget.getRange('E12').values = [[-1]]; wb.recalculate(); check(val('G12'),'Revisar','negative price'); check(val('D7'),'Pendiente','negative blocks total');
budget.getRange('E12').values = [[quote.PS12.precio]];
const originals = budget.getRange(`D${first}:E${last}`).values;
budget.getRange(`D${first}:E${last}`).values = items.map(() => [1, 1]);
wb.recalculate(); check(val('D7'),'Pendiente','missing freight');
budget.getRange('D6').values = [[0]]; wb.recalculate(); check(val('D7'),28,'zero freight permits completed total');
budget.getRange('D6').values = [[7]]; wb.recalculate(); check(val('D7'),35,'freight recalculates');
budget.getRange(`D${first}:E${last}`).values = originals; budget.getRange('D6').values = [[null]];
wb.recalculate();
check(val('D4'),expected,'restore'); check(val('D5'),24,'restored missing'); check(val('D7'),'Pendiente','restored total');
const inspection = await wb.inspect({kind:'table',range:'Presupuesto!A4:H16',include:'values,formulas',tableMaxRows:13,tableMaxCols:8,maxChars:7000});
const errors = await wb.inspect({ kind:'match', searchTerm:'#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!', options:{useRegex:true,maxResults:100},summary:'formula error scan'});
if (!errors.ndjson.includes('matched 0 entries')) throw new Error(errors.ndjson);
await fs.writeFile(path.join(out, 'presupuesto-inspeccion.ndjson'), inspection.ndjson + '\n' + errors.ndjson);
for (const [sheetName, range, name] of [['Presupuesto', `A1:H${last}`, 'presupuesto-preview.png'], ['Referencias', `A1:G${items.length+5}`, 'referencias-preview.png']]) {
  const png = await wb.render({sheetName,range,scale:1.5,format:'png'});
  await fs.writeFile(path.join(out,name),new Uint8Array(await png.arrayBuffer()));
}
const xlsx = await SpreadsheetFile.exportXlsx(wb);
await xlsx.save(path.join(out, 'presupuesto-c2-e2.xlsx'));
await fs.writeFile(path.join(out, 'verificacion-presupuesto.json'), JSON.stringify({revision:'C2-E2',motor:'Artifact Tool',filas:items.length,precios_publicados:4,subtotal_publicado_eur:expected,partidas_pendientes:24,total_eur:null,pruebas_recalculo:['cantidad','cantidad vacía','cantidad cero','precio vacío','precio cero','precio negativo','portes vacíos','portes cero','portes positivos','restauración'],errores_formula:0,verificacion_excel_nativo:false},null,2)+'\n');
console.log(JSON.stringify({salida:out,subtotal_publicado_eur:expected,partidas_pendientes:24,errores:errors.ndjson}));
