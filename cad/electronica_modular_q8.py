"""C3-Q8: solderless modular electronics candidate.

Checks the wiring contract, writes the shopping, wiring and commissioning documents and builds the
firmware for both profiles. No purchase, no upload, no hardware.
"""
import argparse
import csv
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile
from proyecto import ROOT, read, dump, sha
from cableado_modular_q8 import CONFIG, FICHAS, E1, CATALOGO, OUTPUT, FIRMWARE, resolve, analyze, terminals, splices

ZIP = 'electronica-modular-c3-q8.zip'
GUIA = 'docs/55-electronica-modular-c3-q8.md'
PROPIAS = (CONFIG, GUIA, 'cad/electronica_modular_q8.py', 'cad/cableado_modular_q8.py', 'cad/proyecto.py',
           'tests/control_modular_q8_test.cpp', 'tests/electronica_modular_q8_test.py', 'tests/electronica_modular_q8_fallos_test.py')
APROBACIONES = (ZIP, 'manifest.json', 'verificacion-flujo.json', 'verificacion-q8.json', 'verificacion-logica.json',
                'verificacion-reproduccion.json', 'verificacion-fallos.json', 'compilaciones.json')
COMPARADOS = ('analisis-modular.json', 'lista-compra.md', 'lista-compra.csv', 'conexiones.md', 'cables.csv', 'puesta-en-marcha.md',
              'plantilla-comprobaciones.json', 'esquema-cableado.svg', 'verificacion-logica.json', 'verificacion-q8.json')

# Build order of the dry assembly: every conductor outside the fog branch belongs to exactly one stage.
ETAPAS = (
    dict(id='A', titulo='Entrada de 12 V y convertidor de 5 V', conductores=('C49', 'C01', 'C02', 'C03', 'C11', 'C12', 'C13', 'C26'),
         pasos=['Pon el fusible T2A en el portafusibles F12.',
                'El cable positivo del jack, ya marcado, y un cable del portafusibles se unen en el empalme NENT; el negativo del jack va al empalme NGA.',
                'Monta los ocho conductores de la tabla. El positivo de salida del convertidor queda solo en el empalme N5.',
                'Enchufa la fuente y mide. Los empalmes WAGO tienen un orificio de prueba para la punta del multímetro.']),
    dict(id='B', titulo='Alimentación del Nano', conductores=('C06', 'C08', 'C09', 'C10', 'C14'),
         pasos=['Sujeta el diodo por sus patillas entre los empalmes N12B y NVIN, con la banda hacia NVIN, y fija los dos empalmes juntos para que el diodo no cargue peso.',
                'Monta C06, C08, C09 y C14. Deja C10 conectado sólo en NVIN.',
                'Enchufa la fuente y mide NVIN. Desenchufa, conecta C10 a la borna VIN, enchufa el Nano en el adaptador y vuelve a medir.',
                'Por último desenchufa la fuente, conecta sólo el USB y comprueba que el bus de 12 V sigue sin tensión.']),
    dict(id='C', titulo='Módulo de relés', conductores=('C15', 'C16', 'C27', 'C28', 'C04', 'C05'),
         pasos=['Puentes del módulo en disparo a nivel alto (H) en los cuatro canales.',
                'Monta los seis conductores. Las bornas NO siguen vacías: todavía no hay ninguna carga.',
                'Enchufa la fuente: ningún relé debe actuar.',
                'Con un cable suelto desde la borna 3V3 del adaptador toca IN1, IN2, IN3 e IN4, de una en una: cada relé debe actuar y soltar.']),
    dict(id='D', titulo='Lectura del bus de 12 V', conductores=('C07', 'C23', 'C42'),
         pasos=['Monta C07 y C23. Deja C42 enchufado sólo en el pin S.',
                'Enchufa la fuente y mide la tensión del extremo libre de C42 respecto a GND.',
                'Sólo si está en el margen, desenchufa y conecta C42 a la borna A1.']),
    dict(id='E', titulo='Mandos: relés, pulsador y ajuste', conductores=('C35', 'C36', 'C39', 'C25', 'C24', 'C40', 'C41'),
         pasos=['Con el programa ya cargado, monta los siete conductores con todo desenchufado.',
                'El potenciómetro va entre 3V3 y GND; nunca a 5 V ni a 12 V.',
                'Enchufa la fuente y pulsa una vez: los relés 1 y 2 cierran y, como todavía no hay ventilador, a los 3 s abren y el LED repite dos destellos. Es lo esperado.',
                'Otra pulsación reconoce el fallo y el LED vuelve al destello corto.']),
    dict(id='F', titulo='Ventilador', conductores=('C29', 'C17', 'C37', 'C38'),
         pasos=['Sólo después de haber medido los pines 3 y 4 en la recepción.',
                'Conecta el alargador ya marcado: pin 2 a la borna NO1, pin 1 al empalme NGB, pin 4 a D9 y pin 3 a D7.',
                'Los hilos del alargador son finos: dobla el cobre pelado sobre sí mismo antes de apretar.']),
    dict(id='G', titulo='Luces', conductores=('C18', 'C30', 'C31', 'C32', 'C33', 'C34', 'C19', 'C20', 'C21', 'C22'),
         pasos=['Los cuatro positivos de los clips van al empalme NLED y los cuatro negativos al NGL.',
                'C30 une NLED con la borna NO2 y C18 une NGL con NGB.']),
)
# Reading -> (stage, what to measure, expected). The keys are the unknowns declared in the configuration.
MEDIDAS = {
    'fuente_en_vacio_v': ('Recepción', 'Fuente de 12 V en vacío, medida entre los dos cables del jack', '11,4 a 12,6 V, positivo en la borna +'),
    'pwm_en_vacio_v': ('Recepción', 'Pin 4 (PWM) del ventilador respecto a GND, con 12 V sólo en los pines 1 y 2', '5,25 V o menos'),
    'tach_en_vacio_v': ('Recepción', 'Pin 3 (tacómetro) del ventilador respecto a GND, girando y con el pin al aire', '3,3 V o menos; si es más, no montar C38'),
    'hilos_propios_seccion_mm2': ('Recepción', 'Sección de los hilos del convertidor, portafusibles, alargador, clips LED y cable Grove', 'Anotar; 0,14 mm² o más para los empalmes'),
    'envolventes_reales_mm': ('Recepción', 'Largo, ancho y alto de cada módulo', 'Anotar: hacen falta para diseñar la bandeja'),
    'bus_12v_v': ('A', 'Empalme N12A respecto a NGA', '11,4 a 12,6 V'),
    'rail_5v_v': ('A', 'Empalme N5 respecto a NGA', '4,9 a 5,2 V'),
    'vin_ctrl_v': ('B', 'Empalme NVIN respecto a NGA, antes de conectar C10 al Nano', 'Entre 0,15 y 0,6 V menos que el bus'),
    'rail_3v3_v': ('B', 'Bornas 3V3 y GND del adaptador, con el Nano enchufado', '3,2 a 3,4 V'),
    'retorno_usb_al_bus_v': ('B', 'Empalme N12A respecto a NGA con la fuente desenchufada y el Nano conectado por USB', 'Menos de 0,5 V'),
    'reles_en_reposo_con_entrada_al_aire': ('C', 'Al dar tensión, con las entradas IN al aire', 'Ningún relé actúa'),
    'reles_actuan_con_3v3': ('C', 'Tocando cada entrada IN con un cable desde la borna 3V3', 'Actúan los cuatro y sueltan al retirar'),
    'divisor_salida_v': ('D', 'Extremo libre de C42 (pin S) respecto a GND, antes de conectarlo a A1', 'La quinta parte del bus: 2,28 a 2,52 V'),
    'ciclo_seco_completo': ('Prueba seca', 'Ciclo de 30 s con ventilador y luces, sin fallo', 'Sí'),
    'consumo_total_a': ('Prueba seca', 'Corriente de la fuente durante el ciclo, con el multímetro en serie en C01 (opcional)', 'Menos de 1,5 A'),
}
COLORES = {'+12V': '#c62828', '+5V': '#e67e00', 'GND': '#222222', '+3V3': '#ad1457', 'mando': '#1565c0', 'lectura': '#2e7d32'}


def clase(red):
    if red == 'GND':
        return 'GND'
    if red.startswith('+12V') or red == 'VIN_CTRL':
        return '+12V'
    if red.startswith('+5V'):
        return '+5V'
    if red == '+3V3':
        return '+3V3'
    return 'lectura' if red in ('TACH', 'PULSADOR', 'AJUSTE', 'BUS_SENSE') else 'mando'


def etiqueta(c, extremo):
    if extremo.startswith('@'):
        e = splices(c)[extremo]
        return 'Empalme %s (WAGO %s)' % (e['id'], e['modelo'])
    modulo, terminal = extremo.split(':', 1)
    return '%s · %s %s' % (modulo, terminals(c)[extremo]['tipo'], terminal)


def numero(x, decimales=2):
    return ('%.*f' % (decimales, x)).replace('.', ',')


def tabla(cabecera, filas):
    lineas = ['| ' + ' | '.join(cabecera) + ' |', '| ' + ' | '.join('---' for _ in cabecera) + ' |']
    return '\n'.join(lineas + ['| ' + ' | '.join(str(x) for x in fila) + ' |' for fila in filas])


def fila_conductor(c, a, w):
    cable = {'AWG22': 'Cable AWG22', 'dupont': 'Puente hembra-macho', 'propio': 'Hilo propio'}[w['tipo']]
    corriente = a['corriente_por_conductor_a'][w['id']]
    return [w['id'], etiqueta(c, w['de']), etiqueta(c, w['a']), cable, w.get('color', '—'), w['red'],
            numero(corriente) + ' A' if corriente >= 0.005 else 'señal']


def lista_compra(c, a):
    modulos = c['modulos']
    filas = [[m['id'], m['nombre'], m['cantidad'], m['referencia'], '`' + m['buscar'] + '`',
              'Marca' if m['clasificacion'] == 'fabricante' else 'Genérico', 'Niebla' if m.get('fase') == 'niebla' else 'Seca'] for m in modulos]
    texto = ['# Lista de compra · C3-Q8', '',
             'Generada desde `data/electronica-modular-q8.json`. **No es un pedido ni un presupuesto:** no se ha comprado nada ni hay precios cotizados. '
             'Todo se conecta con bornas, pines o empalmes de palanca; ninguna pieza de esta lista se suelda.', '',
             '## Piezas', '', tabla(['Id', 'Pieza', 'Cant.', 'Qué pedir', 'Texto de búsqueda', 'Tipo', 'Fase'], filas), '',
             '**Marca:** el diseño usa datos de su ficha; cómprala original, en la tienda del fabricante o en un distribuidor. '
             '**Genérico:** vale cualquier vendedor que cumpla los requisitos de abajo; no tiene ficha y se comprueba al recibirlo. '
             'Las dos piezas de la fase de niebla se pueden pedir ya, pero no se instalan hasta que la niebla esté autorizada.', '',
             '## Requisitos al elegir cada anuncio', '']
    for m in modulos:
        medida, lateral, panel = m.get('medidas_maximas_mm'), m.get('altura_lateral_max_mm'), m.get('montaje_en_panel')
        hueco = ['- No mayor de %s mm de largo, ancho y alto: es el hueco que tiene reservado en la caja' % ' × '.join(numero(x, 0) for x in medida)] if medida else []
        if lateral:
            hueco.append('- Bornas de %s mm de alto como máximo sobre la base de la placa: quedan bajo los resaltes de la tapa' % numero(lateral, 0))
        if panel:
            corto = lambda x: ('%g' % x).replace('.', ',')
            hueco += ['- Rosca %s con tuerca, para el taladro de %s mm que la base ya tiene; debe admitir un panel de %s mm' % (panel['rosca'], corto(panel['taladro_mm']), corto(panel['panel_mm'])),
                      '- Cuerpo de %s mm de diámetro como máximo, tuerca incluida, y %s mm de fondo como máximo tras la cara exterior de la base, con los cables ya doblados'
                      % (corto(panel['cuerpo_diametro_max_mm']), corto(panel['fondo_max_mm']))]
        if m.get('longitud_cables_min_mm'):
            hueco.append('- Cables de %s cm o más, medidos desde el cuerpo de la pieza: es lo que pide su recorrido más largo hasta su borna o su empalme (C3-P12)'
                         % numero(m['longitud_cables_min_mm'] / 10, 0))
        if m.get('paso_de_cable_max_mm'):
            hueco.append('- Lo que sale de la caja debe caber en %s mm de diámetro: es el paso que M12 dibujó para este cable' % ('%g' % m['paso_de_cable_max_mm']).replace('.', ','))
        texto += ['**%s · %s**' % (m['id'], m['nombre']), ''] + ['- ' + r for r in m['requisitos']] + hueco + ['']
    texto += ['## Cable, empalmes y consumibles', '',
              tabla(['Material', 'Cantidad', 'Texto de búsqueda'], [[x['nombre'], x['cantidad'], '`' + x['buscar'] + '`'] for x in c['consumibles']]), '',
              'El montaje usa %d empalmes: %s. Todos quedan llenos, así que conviene tener alguno de más.' % (
                  len(c['empalmes']), ', '.join('%d × %s' % (n, m) for m, n in sorted(a['empalmes_por_modelo'].items(), reverse=True))), '',
              '## Herramientas', ''] + ['- ' + h for h in c['herramientas']] + ['']
    salida = io.StringIO()
    writer = csv.writer(salida, lineterminator='\n')
    writer.writerow(['id', 'pieza', 'cantidad', 'referencia', 'busqueda', 'clasificacion', 'fase', 'precio_unitario_eur'])
    for m in modulos:
        writer.writerow([m['id'], m['nombre'], m['cantidad'], m['referencia'], m['buscar'], m['clasificacion'], m.get('fase', 'seca'), ''])
    for x in c['consumibles']:
        writer.writerow(['', x['nombre'], x['cantidad'], '', x['buscar'], 'consumible', 'seca', ''])
    return '\n'.join(texto), salida.getvalue()


def conexiones(c, a):
    cabecera = ['Cable', 'De', 'A', 'Tipo', 'Color', 'Red', 'Corriente']
    por_id = {w['id']: w for w in c['conductores']}
    texto = ['# Conexiones · C3-Q8', '',
             'Generado desde `data/electronica-modular-q8.json`; el esquema está en `esquema-cableado.svg`. Cada fila es un conductor con sus dos extremos. '
             '«Hilo propio» es el cable o la patilla que la pieza ya trae: se pela y va directo a la borna o al empalme; en un puente hembra-macho el lado hembra va al pin. '
             'Las corrientes son nominales calculadas, no medidas.', '',
             '## Piezas', '', tabla(['Id', 'Pieza'], [[m['id'], m['nombre']] for m in c['modulos'] if m['terminales']]), '']
    for etapa in ETAPAS:
        texto += ['## Etapa %s · %s' % (etapa['id'], etapa['titulo']), '', tabla(cabecera, [fila_conductor(c, a, por_id[i]) for i in etapa['conductores']]), '']
    texto += ['## Rama de niebla · NO INSTALAR', '',
              '**Estos conductores no se montan.** La niebla está deshabilitada y sin autorizar: el mando D3 → IN3 queda sin cable, de modo que el relé 3 no puede cerrar aunque el programa fallara.', '',
              tabla(cabecera, [fila_conductor(c, a, por_id[i]) for i in a['conductores_fase_niebla']]), '',
              '## Empalmes', '',
              tabla(['Empalme', 'Modelo', 'Red', 'Posiciones', 'Conductores'],
                    [[k, e['modelo'], e['red'], '%d de %d' % (e['usadas'], e['posiciones']), ', '.join(e['conductores'])] for k, e in a['empalmes'].items()]), '',
              '## Bornas del Nano', '',
              tabla(['Función', 'Borna del adaptador', 'GPIO', 'Red', 'Va a'],
                    [[f.replace('_', ' ').capitalize(), p['etiqueta_nano'], p['gpio'], p['red'],
                      ', '.join(etiqueta(c, t) for t in c['redes'][p['red']]['terminales'] if not t.startswith('ADP:'))] for f, p in c['pines'].items()]), '',
              'No usar las bornas que en el Nano ESP32 tienen otra función que la serigrafiada: ' +
              ', '.join('%s (posición %s) es %s' % (k.split(' ', 1)[1], k.split(' ', 1)[0], v)
                        for k, v in a['serigrafia_del_adaptador_distinta_en_nano_esp32'].items()) + '. El RST del lado digital sí es el reinicio.', '',
              '## Terminales que quedan sin conectar', '',
              tabla(['Pieza', 'Terminales'], [[m['id'], ', '.join(m['sin_conectar'])] for m in c['modulos'] if m.get('sin_conectar')]), '']
    salida = io.StringIO()
    writer = csv.writer(salida, lineterminator='\n')
    writer.writerow(['cable', 'de', 'a', 'tipo', 'color', 'red', 'corriente_nominal_a', 'fase'])
    for w in c['conductores']:
        writer.writerow([w['id'], w['de'], w['a'], w['tipo'], w.get('color', ''), w['red'], a['corriente_por_conductor_a'][w['id']], w.get('fase', 'seca')])
    return '\n'.join(texto), salida.getvalue()


def puesta_en_marcha(c, a):
    por_id = {w['id']: w for w in c['conductores']}

    def lecturas(etapa):
        filas = [[d, e, '`' + k + '`', ''] for k, (s, d, e) in MEDIDAS.items() if s == etapa]
        return [tabla(['Qué medir', 'Esperado', 'Clave', 'Lectura'], filas), ''] if filas else []

    bus, codigos = a['bus'], c['indicador']['codigos']
    texto = ['# Puesta en marcha · C3-Q8', '',
             '**Hoja sin ejecutar: no contiene lecturas.** Las tuyas van en una copia de `plantilla-comprobaciones.json`, con fecha e instrumento, nunca en este archivo. '
             'Nada de lo que sigue se ha probado en hardware.', '',
             '## Reglas', '',
             '1. Cada cambio de cableado se hace con la fuente desenchufada y el USB desconectado.',
             '2. No se une ningún hilo a una borna del Nano sin haber medido antes lo que trae. Las entradas del Nano sólo admiten 3,3 V.',
             '3. La rama de niebla no se instala: quedan fuera los conductores %s, el fusible FMIST y el kit MIST.' % ', '.join(a['conductores_fase_niebla']),
             '4. Se pelan 11 mm para los empalmes de palanca y unos 6 mm para las bornas. Tira suave de cada hilo después de apretarlo.',
             '5. Si una lectura no entra en el margen, se para ahí.', '',
             '## Recepción · comprobar cada pieza antes de montar', '']
    for m in c['modulos']:
        texto += ['**%s · %s**' % (m['id'], m['nombre']), ''] + ['- ' + x for x in m['comprobar']] + ['']
    texto += lecturas('Recepción')
    for etapa in ETAPAS:
        texto += ['## Etapa %s · %s' % (etapa['id'], etapa['titulo']), '',
                  'Conductores: ' + ', '.join('%s (%s → %s)' % (i, etiqueta(c, por_id[i]['de']), etiqueta(c, por_id[i]['a'])) for i in etapa['conductores']) + '.', '']
        texto += ['%d. %s' % (n + 1, paso) for n, paso in enumerate(etapa['pasos'])] + ['']
        texto += lecturas(etapa['id'])
        if etapa['id'] == 'D':
            # Loaded before any command or load is wired: an unknown sketch must never be the one driving the relays.
            texto += ['## Programa · antes de conectar mandos y cargas', '',
                      'El flujo de este candidato compila el programa; **no lo carga**. Cargarlo es una acción tuya, y se hace ahora para que ningún otro programa llegue a gobernar los relés:', '',
                      '1. En Arduino IDE 2, instala en el gestor de placas el paquete «esp32» de Espressif Systems.',
                      '2. Abre `%s/%s.ino`.' % (c['firmware'], Path(c['firmware']).name),
                      '3. Herramientas → Placa → esp32 → «Arduino Nano ESP32».',
                      '4. Herramientas → Pin Numbering → «By GPIO number (legacy)». Con la otra opción el programa se niega a compilar.',
                      '5. Conecta el Nano por USB-C, elige su puerto y pulsa Subir.',
                      '6. Al terminar, el LED de la placa da un %s.' % codigos['espera'], '',
                      'Con sólo el USB conectado el bus de 12 V no tiene tensión: si más adelante pulsas así, el LED da %s. Es lo esperado.' % codigos['alimentacion'], '']
    texto += ['## Prueba seca', '',
              'Con la fuente enchufada, la miniatura fuera y la niebla sin instalar:', '',
              '1. En reposo el LED de la placa del Nano da un %s.' % codigos['espera'],
              '2. Una pulsación cierra los relés 1 y 2: se encienden las luces y el ventilador arranca al máximo durante 1 s; después gira a la velocidad del potenciómetro, entre el 20 y el 80 %. El LED queda fijo.',
              '3. A los 30 s (3 de arranque, 20 de efecto y 7 de despejado) todo se apaga solo. Durante el efecto el relé 3 no actúa.',
              '4. Una pulsación durante el arranque o el efecto pasa al despejado de 7 s.',
              '5. Si hay un fallo se apaga todo y el LED repite un código: %s = el ventilador no da pulsos de giro; %s = el control se detuvo; %s = el bus de 12 V salió de la ventana.'
              % (codigos['sin_giro'], codigos['pausa_de_control'], codigos['alimentacion']),
              '6. Tras un fallo, una pulsación lo reconoce y otra arranca de nuevo.', '',
              'El programa da el bus por bueno entre %s y %s V calculados; con las tolerancias supuestas del divisor y del ADC, el corte real cae entre %s y %s V por abajo y entre %s y %s V por arriba.'
              % (numero(bus['ventana_nominal_v']['min'], 1), numero(bus['ventana_nominal_v']['max'], 1), numero(bus['umbral_bajo_real_v'][0], 1),
                 numero(bus['umbral_bajo_real_v'][1], 1), numero(bus['umbral_alto_real_v'][0], 1), numero(bus['umbral_alto_real_v'][1], 1)), '']
    texto += lecturas('Prueba seca')
    texto += ['## Niebla · no instalar', '',
              'Pendiente de autorización expresa. Cuando llegue harán falta: una revisión del programa (hoy `HABILITAR_NIEBLA = false`), los conductores %s, '
              'agua y mecha según el estudio P3, y una prueba propia. El driver genera hasta 65 V en los pines del transductor: no se tocan con tensión.'
              % ', '.join(a['conductores_fase_niebla']), '']
    plantilla = dict(revision='C3-Q8', estado='NO EJECUTADA', aviso='Plantilla vacía. Copiarla a un archivo nuevo antes de apuntar lecturas; no es un registro de ensayo.',
                     fecha=None, operador=None, instrumento=None,
                     lecturas={k: dict(etapa=s, que_medir=d, esperado=e, lectura=None) for k, (s, d, e) in MEDIDAS.items()})
    return '\n'.join(texto), plantilla


# Drawing only: where each block sits and which terminals come out on its left and right sides.
DIBUJO = {
    'JDC': (40, 60, 200, [], ['+', '-']), 'F12': (40, 180, 200, [], ['A', 'B']), 'U5': (40, 300, 200, [], ['IN+', 'IN-', 'OUT+', 'OUT-']),
    'DCTRL': (40, 480, 200, [], ['A', 'K']), 'VSEN': (40, 600, 200, [], ['VCC', 'GND', 'S']), 'POT': (40, 760, 200, [], ['VCC', 'OUT', 'GND']),
    'ADP': (440, 610, 210, ['VIN', 'GND1', 'GND4', 'A1', '3V3', 'A0', 'GND2'], ['D5', 'D4', 'D3', 'D9', 'D7', 'D2', 'GND3']),
    'KREL': (740, 60, 210, ['COM1', 'COM2', 'COM3', 'DC+', 'IN1', 'IN2', 'IN3'], ['NO1', 'NO2', 'NO3', 'DC-']),
    'FAN': (1270, 60, 200, ['2_12V', '1_GND', '4_PWM', '3_TACH'], []),
    'LED': (1270, 240, 200, ['1+', '2+', '3+', '4+', '1-', '2-', '3-', '4-'], []),
    'FMIST': (930, 600, 170, ['A'], ['B']), 'MIST': (1270, 580, 200, ['VCC', 'SIG', 'GND'], []),
    'BUTTON': (1270, 800, 200, ['1', '2'], []),
}
EMPALMES = {'NENT': (252, 166), 'N12A': (330, 70), 'N12B': (330, 190), 'NGA': (330, 290), 'N5': (330, 410), 'NVIN': (330, 510),
            'NLED': (1100, 190), 'NGL': (1100, 300), 'NGB': (1100, 410), 'NMIST': (1150, 625)}
PASO = 26


def esquema(c, a):
    """Block wiring diagram as plain SVG: one curve per conductor, coloured by net class, fog branch dashed."""
    nombres = {m['id']: m['nombre'] for m in c['modulos']}
    ancla = {}
    for modulo, (x, y, ancho, izquierda, derecha) in DIBUJO.items():
        for lado, lista in (('L', izquierda), ('R', derecha)):
            for n, t in enumerate(lista):
                ancla[modulo + ':' + t] = (x if lado == 'L' else x + ancho, y + 56 + PASO * n, lado)
    usados = {}
    for w in c['conductores']:
        for e, otro in ((w['de'], w['a']), (w['a'], w['de'])):
            if e.startswith('@'):
                usados.setdefault(e, []).append((w['id'], otro))

    def centro(extremo):
        return ancla[extremo][:2] if extremo in ancla else (EMPALMES[extremo[1:]][0] + 32, EMPALMES[extremo[1:]][1] + 30)

    partes = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1500 1000" font-family="Helvetica, Arial, sans-serif">',
              '<rect width="1500" height="1000" fill="#ffffff"/>',
              '<text x="40" y="34" font-size="20" font-weight="bold" fill="#111">GTWIND · C3-Q8 · esquema de cableado sin soldadura</text>',
              '<text x="1470" y="34" font-size="12" text-anchor="end" fill="#455a64">Candidato sin construir · cada curva es un conductor de conexiones.md</text>']
    extremo = {}
    for e, lista in usados.items():
        x, y = EMPALMES[e[1:]]
        lados = {'L': [], 'R': []}
        for wid, otro in lista:
            lados['L' if centro(otro)[0] < x + 32 else 'R'].append((centro(otro)[1], wid))
        alto = 14 + 12 * max(len(v) for v in lados.values())
        niebla = splices(c)[e]['fase'] == 'niebla'
        partes.append('<rect x="%d" y="%d" width="64" height="%d" rx="6" fill="#fff3e0" stroke="#e67e00" stroke-width="1.5"%s/>'
                      % (x, y, alto, ' stroke-dasharray="5 3"' if niebla else ''))
        partes.append('<text x="%d" y="%d" font-size="12" font-weight="bold" text-anchor="middle" fill="#111">%s</text>' % (x + 32, y - 5, e[1:]))
        for lado, items in lados.items():
            for n, (_, wid) in enumerate(sorted(items)):
                extremo[(wid, e)] = (x if lado == 'L' else x + 64, y + 13 + 12 * n, lado)
    for modulo, (x, y, ancho, izquierda, derecha) in DIBUJO.items():
        alto = 48 + PASO * max(len(izquierda), len(derecha))
        niebla = next(m for m in c['modulos'] if m['id'] == modulo).get('fase') == 'niebla'
        nombre = nombres[modulo] if len(nombres[modulo]) <= ancho // 6 else nombres[modulo][:ancho // 6 - 1] + '…'
        partes.append('<rect x="%d" y="%d" width="%d" height="%d" rx="8" fill="#f4f6f8" stroke="#455a64" stroke-width="1.5"%s/>'
                      % (x, y, ancho, alto, ' stroke-dasharray="6 4"' if niebla else ''))
        partes.append('<text x="%d" y="%d" font-size="14" font-weight="bold" fill="#111">%s</text>' % (x + 10, y + 20, modulo))
        partes.append('<text x="%d" y="%d" font-size="10.5" fill="#455a64">%s</text>' % (x + 10, y + 35, nombre))
    for t, (x, y, lado) in ancla.items():
        partes.append('<circle cx="%d" cy="%d" r="3.5" fill="#455a64"/>' % (x, y))
        partes.append('<text x="%d" y="%d" font-size="11" text-anchor="%s" fill="#111">%s</text>'
                      % (x + (8 if lado == 'L' else -8), y + 4, 'start' if lado == 'L' else 'end', t.split(':', 1)[1]))
    for n, w in enumerate(c['conductores']):
        (x1, y1, l1), (x2, y2, l2) = [ancla[e] if e in ancla else extremo[(w['id'], e)] for e in (w['de'], w['a'])]
        d = max(30, abs(x2 - x1) * 0.45)
        c1, c2 = x1 + (d if l1 == 'R' else -d), x2 + (d if l2 == 'R' else -d)
        niebla = w.get('fase') == 'niebla'
        partes.append('<path d="M%d %d C%.0f %d %.0f %d %d %d" fill="none" stroke="%s" stroke-width="2" opacity="0.9"%s/>'
                      % (x1, y1, c1, y1, c2, y2, x2, y2, COLORES[clase(w['red'])], ' stroke-dasharray="7 4"' if niebla else ''))
        # Labels alternate along the curve so conductors that run together do not stack their names.
        s = (0.3, 0.5, 0.7)[n % 3]
        bx = (1 - s) ** 3 * x1 + 3 * (1 - s) ** 2 * s * c1 + 3 * (1 - s) * s ** 2 * c2 + s ** 3 * x2
        by = (1 - s) ** 3 * y1 + 3 * (1 - s) ** 2 * s * y1 + 3 * (1 - s) * s ** 2 * y2 + s ** 3 * y2
        partes.append('<text x="%.0f" y="%.0f" font-size="9.5" text-anchor="middle" fill="#111" stroke="#fff" stroke-width="3" paint-order="stroke">%s</text>'
                      % (bx, by + 3, w['id']))
    leyenda = [('+12V', '12 V'), ('+5V', '5 V'), ('GND', 'Masa'), ('+3V3', '3,3 V'), ('mando', 'Salidas del Nano'), ('lectura', 'Entradas del Nano')]
    for n, (k, texto) in enumerate(leyenda):
        partes.append('<line x1="%d" y1="965" x2="%d" y2="965" stroke="%s" stroke-width="3"/>' % (40 + 190 * n, 75 + 190 * n, COLORES[k]))
        partes.append('<text x="%d" y="969" font-size="12" fill="#111">%s</text>' % (82 + 190 * n, texto))
    partes.append('<line x1="1180" y1="965" x2="1215" y2="965" stroke="#555" stroke-width="3" stroke-dasharray="7 4"/>')
    partes.append('<text x="1222" y="969" font-size="12" fill="#111">Rama de niebla: NO INSTALAR</text>')
    partes.append('</svg>')
    return '\n'.join(partes) + '\n'


def generar(c, out):
    """Wiring analysis and every derived document. Raises after writing the analysis if a rule is broken."""
    a = analyze(c, read(ROOT / FICHAS), read(ROOT / E1), read(ROOT / CATALOGO))
    dump(out / 'analisis-modular.json', a)
    if a['criterios_no_cumplidos']:
        raise ValueError('analisis fallido: ' + ', '.join(a['criterios_no_cumplidos'][:6]))
    secos = [w['id'] for w in c['conductores'] if w.get('fase', 'seca') == 'seca']
    if sorted(i for e in ETAPAS for i in e['conductores']) != sorted(secos) or set(MEDIDAS) != set(c['medidas']):
        raise ValueError('analisis fallido: etapas o medidas de la puesta en marcha no cubren la configuración')
    compra, compra_csv = lista_compra(c, a)
    tablas, cables_csv = conexiones(c, a)
    guia, plantilla = puesta_en_marcha(c, a)
    for nombre, texto in (('lista-compra.md', compra), ('lista-compra.csv', compra_csv), ('conexiones.md', tablas), ('cables.csv', cables_csv),
                          ('puesta-en-marcha.md', guia), ('esquema-cableado.svg', esquema(c, a)), ('LEEME.md', (ROOT / GUIA).read_text())):
        (out / nombre).write_text(texto if texto.endswith('\n') else texto + '\n')
    dump(out / 'plantilla-comprobaciones.json', plantilla)
    return a


def execute(args, out, name, env=None):
    result = subprocess.run(args, cwd=ROOT, env=env, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    (out / (name + '.txt')).write_text(result.stdout)
    if result.returncode:
        raise RuntimeError(name + ' fallido: ' + result.stdout[-4000:])
    return result.stdout


def compilar(c, out, cli):
    """Compile both dry ESP32-S3 profiles of C3-E1; never uploads or enumerates boards."""
    perfiles, resultado = read(ROOT / E1)['perfiles'], {}
    version = subprocess.check_output([cli, 'version'], text=True).strip()
    cores = json.loads(subprocess.check_output([cli, 'core', 'list', '--format', 'json'], text=True))
    core = next(p for p in cores['platforms'] if p['id'] == 'esp32:esp32')
    for nombre, p in perfiles.items():
        with tempfile.TemporaryDirectory(prefix='gtwind-q8-build-') as d:
            log = execute([cli, 'compile', '--fqbn', p['fqbn'], '--build-path', d, str(ROOT / c['firmware'])], out, 'compilacion-' + nombre)
            destino = out / 'firmware' / nombre
            destino.mkdir(parents=True, exist_ok=True)
            artefactos = []
            for src in sorted(Path(d).iterdir()):
                if src.suffix in ('.bin', '.elf', '.map'):
                    shutil.copyfile(src, destino / src.name)
                    artefactos.append(dict(archivo=str((destino / src.name).relative_to(ROOT)), sha256=sha(src)))
            resultado[nombre] = dict(fqbn=p['fqbn'], flash_mb=p['flash_mb'], psram_mb=p['psram_mb'], resultado=log.strip().splitlines()[-2:],
                                     artefactos=artefactos, compilacion_superada=True)
    carpeta = ROOT / c['firmware']
    dump(out / 'compilaciones.json', dict(
        revision='C3-Q8', arduino_cli=version, core_esp32=core['installed_version'], perfiles=resultado,
        fuentes=[dict(ruta=str(p.relative_to(ROOT)), sha256=sha(p)) for p in sorted(carpeta.iterdir()) if p.suffix in ('.h', '.ino')],
        programa_cargado=False, niebla=False, wifi=False, bluetooth=False,
        alcance='Compilación sin conexión física a placas; no valida controlador real, ADC, relés ni watchdog físico'))


def protected(c):
    """References, earlier candidates and every existing trial record stay byte-identical."""
    names = {e['ruta'] for e in c['fuentes']}
    names.update(str(p.relative_to(ROOT)) for p in (ROOT / 'outputs').rglob('*')
                 if p.is_file() and 'registro' in p.name.lower() and p.suffix in ('.json', '.csv'))
    for folder in ('firmware/gtwind_c3_e1', 'firmware/gtwind_c3_q3', 'firmware/gtwind_c3_q5', 'electronica/c3-e1'):
        if (ROOT / folder).is_dir():
            names.update(str(p.relative_to(ROOT)) for p in (ROOT / folder).rglob('*') if p.is_file())
    return {n: sha(ROOT / n) for n in sorted(names)}


def archive(out):
    if not (out / ZIP).exists():
        return
    with zipfile.ZipFile(out / ZIP) as z:
        if z.testzip():
            raise ValueError('Entrega anterior Q8 dañada')
    digest = sha(out / ZIP)
    saved = ROOT / 'outputs/historico' / (out.name + '-' + digest + '.zip')
    saved.parent.mkdir(parents=True, exist_ok=True)
    if not saved.exists():
        shutil.copyfile(out / ZIP, saved)
    if sha(saved) != digest:
        raise ValueError('Archivo histórico Q8 divergente')
    dump(saved.with_suffix('.json'), dict(origen=OUTPUT + '/' + ZIP, sha256=digest, fuentes_incluidas=True))


def package(c, out):
    names = set(PROPIAS) | {e['ruta'] for e in c['fuentes']}
    names.update(str(p.relative_to(ROOT)) for p in (ROOT / c['firmware']).iterdir() if p.is_file())
    names.update(str(p.relative_to(ROOT)) for p in out.rglob('*') if p.is_file() and p.name not in (ZIP, 'manifest.json'))
    entries = [dict(ruta=n, sha256=sha(ROOT / n)) for n in sorted(names)]
    dump(out / 'manifest.json', dict(revision='C3-Q8', archivos=entries, niebla='OFF', fabricacion_liberada=False))
    with zipfile.ZipFile(out / ZIP, 'w', zipfile.ZIP_DEFLATED) as z:
        for n in sorted(names | {OUTPUT + '/manifest.json'}):
            z.write(ROOT / n, n)
    with zipfile.ZipFile(out / ZIP) as z:
        if z.testzip() or any(hashlib.sha256(z.read(e['ruta'])).hexdigest() != e['sha256'] for e in entries):
            raise ValueError('Paquete Q8 inconsistente')


def reproduce(out, env):
    with tempfile.TemporaryDirectory(prefix='gtwind-q8-reconstruccion-') as d:
        work = Path(d)
        with zipfile.ZipFile(out / ZIP) as z:
            z.extractall(work)
        for e in read(work / OUTPUT / 'manifest.json')['archivos']:
            if sha(work / e['ruta']) != e['sha256']:
                raise ValueError('Fuente Q8 extraída alterada')
        shutil.rmtree(work / OUTPUT)
        result = subprocess.run([sys.executable, 'cad/electronica_modular_q8.py'], cwd=work, env=env, capture_output=True, text=True)
        (out / 'reconstruccion.txt').write_text(result.stdout + result.stderr)
        if result.returncode:
            raise RuntimeError('Reconstrucción Q8 fallida: ' + (result.stdout + result.stderr)[-4000:])
        for n in COMPARADOS:
            if (work / OUTPUT / n).read_bytes() != (out / n).read_bytes():
                raise ValueError('Divergencia Q8: ' + n)
        compiled = read(work / OUTPUT / 'compilaciones.json')
        if len(compiled['perfiles']) != 2 or not all(p['compilacion_superada'] for p in compiled['perfiles'].values()):
            raise ValueError('Recompilación Q8 incompleta')
    # Binaries and logs carry build paths and are not compared; both profiles are compiled anew.
    dump(out / 'verificacion-reproduccion.json', dict(revision='C3-Q8', resultado='superado', generados_borrados=True,
                                                      artefactos_comparados=len(COMPARADOS), ambos_perfiles_recompilados=True))


def run(rebuild=False):
    out = ROOT / OUTPUT
    if out.exists() and any(out.iterdir()) and not (out / 'verificacion-flujo.json').exists():
        raise ValueError('Salida Q8 ocupada sin identidad')
    if (out / 'verificacion-flujo.json').exists() and read(out / 'verificacion-flujo.json').get('revision') != 'C3-Q8':
        raise ValueError('Salida Q8 ocupada por otro estudio')
    out.mkdir(parents=True, exist_ok=True)
    archive(out)
    for n in APROBACIONES:
        (out / n).unlink(missing_ok=True)
    nested = os.environ.get('GTWIND_Q8_ANIDADO') == '1'
    before = None
    try:
        c = resolve()
        before = protected(c)
        own = set(PROPIAS) | {str(p.relative_to(ROOT)) for p in (ROOT / c['firmware']).iterdir() if p.is_file()}
        inputs = {n: sha(ROOT / n) for n in sorted(own)}
        a = generar(c, out)
        with tempfile.TemporaryDirectory(prefix='gtwind-q8-test-') as d:
            binary = str(Path(d) / 'control-q8')
            execute([os.environ.get('GTWIND_CXX', 'c++'), '-std=c++17', '-Wall', '-Wextra', '-Werror', '-fsanitize=undefined,address',
                     'tests/control_modular_q8_test.cpp', '-o', binary], out, 'compilacion-pruebas')
            logical = json.loads(execute([binary], out, 'pruebas-logicas'))
            dump(out / 'verificacion-logica.json', logical)
        execute([sys.executable, 'tests/electronica_modular_q8_test.py'], out, 'pruebas')
        print('Q8: cableado y lógica comprobados; compilando Nano ESP32 y N16R8 sin cargar placas…', flush=True)
        cli = os.environ.get('GTWIND_ARDUINO_CLI') or shutil.which('arduino-cli') or \
            '/Applications/Arduino IDE.app/Contents/Resources/app/lib/backend/resources/arduino-cli'
        if not Path(cli).is_file():
            raise RuntimeError('Falta Arduino CLI existente; GTWIND_ARDUINO_CLI')
        compilar(c, out, cli)
        result = dict(revision='C3-Q8', resultado='superado',
                      alcance='Contrato de cableado, documentos de compra y montaje, lógica en host y compilación; sin hardware',
                      conductores=a['conductores'], redes=a['redes'], empalmes=len(a['empalmes']), pendientes_de_medida=len(a['pendientes']),
                      historias_logicas=logical['historias_logicas'], perfiles_compilados=2, uso_del_fusible=a['uso_del_fusible'],
                      sin_soldadura=True, placa_propia=False, fuentes_y_registros_preservados=True, compras_realizadas=0,
                      hardware_construido=False, programa_cargado=False, encaje_en_m12_comprobado=False, niebla='OFF',
                      fabricacion_liberada=False, ensayos_fisicos=0, inyeccion_de_fallos=False, reconstruccion_desde_zip=False)

        def unchanged():
            if protected(c) != before or any(sha(ROOT / n) != h for n, h in inputs.items()):
                raise ValueError('Referencias o fuentes Q8 alteradas durante el flujo')

        unchanged()
        dump(out / 'verificacion-flujo.json', result)
        package(c, out)
        if not nested:
            env = dict(os.environ, GTWIND_ARDUINO_CLI=cli, GTWIND_Q8_ANIDADO='1')
            execute([sys.executable, 'tests/electronica_modular_q8_fallos_test.py'], out, 'pruebas-fallos', env)
            result['inyeccion_de_fallos'] = True
            if rebuild:
                reproduce(out, env)
                result['reconstruccion_desde_zip'] = True
            unchanged()
            dump(out / 'verificacion-flujo.json', result)
            package(c, out)
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except Exception as error:
        for n in APROBACIONES:
            (out / n).unlink(missing_ok=True)
        # No old binaries or documents can be mistaken for the failed current candidate.
        if (out / 'firmware').exists():
            shutil.rmtree(out / 'firmware')
        for n in ('lista-compra.md', 'lista-compra.csv', 'conexiones.md', 'cables.csv', 'puesta-en-marcha.md', 'plantilla-comprobaciones.json', 'esquema-cableado.svg'):
            (out / n).unlink(missing_ok=True)
        dump(out / 'verificacion-flujo.json', dict(revision='C3-Q8', resultado='fallido', error=str(error), niebla='OFF', fabricacion_liberada=False))
        raise


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Candidato C3-Q8 de electrónica modular sin soldadura; sin compras ni control de hardware')
    parser.add_argument('--reproducir', action='store_true')
    args = parser.parse_args()
    try:
        run(args.reproducir)
    except (RuntimeError, ValueError, OSError, AssertionError, KeyError, subprocess.CalledProcessError) as error:
        print('GTWIND Q8: ' + str(error)[-3000:], file=sys.stderr)
        sys.exit(1)
