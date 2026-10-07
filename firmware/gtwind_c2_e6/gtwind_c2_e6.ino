#include <avr/interrupt.h>
#include <avr/wdt.h>
#include <util/atomic.h>
#include "control.h"
#include "boton.h"
#include "alimentacion.h"

// Uno R3, 16 MHz, 5 V. D7 is a conditioned 0-5 V tach input.
constexpr uint8_t BUTTON = 2, MIST = 3, LIGHT = 4, TACH = 7, FAN = 9, SPEED = A0;
constexpr uint8_t FAN_ENABLE = 5, POWER_GOOD = 8;
constexpr uint16_t PWM_TOP = 639;
volatile uint32_t pulsosGiro = 0;
volatile uint8_t nivelAnterior = 1;
ControlC2 control;
BotonC2 boton;
volatile CapturaAlimentacionC2 capturaAlimentacion;

// D8 = PB0 / PCINT0. ISR cuts the two energising outputs immediately when a
// low PG is observed while armed; the loop records the fault state afterward.
ISR(PCINT0_vect) {
  bool pg = (PINB & _BV(PB0)) != 0;
  capturaAlimentacion.observar(pg);
  if (!pg || capturaAlimentacion.fallo()) PORTD &= ~(_BV(PD5) | _BV(PD3));
}

// Disable the watchdog early after any reset, including watchdog reset.
void detenerWatchdog() __attribute__((naked, section(".init3"), used));
void detenerWatchdog() { MCUSR = 0; wdt_disable(); }

ISR(PCINT2_vect) {
  uint8_t nivel = (PIND & _BV(PD7)) != 0;
  if (nivelAnterior && !nivel) ++pulsosGiro;
  nivelAnterior = nivel;
}

void ventilador(uint8_t porcentaje) {
  if (porcentaje == 0 || porcentaje == 100) {
    TCCR1A &= ~(_BV(COM1A1) | _BV(COM1A0));
    digitalWrite(FAN, porcentaje == 0 ? HIGH : LOW);
  } else {
    OCR1A = uint16_t((uint32_t(PWM_TOP + 1) * (100 - porcentaje)) / 100 - 1);
    TCCR1A = _BV(COM1A1) | _BV(WGM11);
  }
}

void setup() {
  digitalWrite(FAN_ENABLE, LOW); pinMode(FAN_ENABLE, OUTPUT);
  pinMode(POWER_GOOD, INPUT);  // UBUF output; no internal pull-up.
  digitalWrite(MIST, LOW); pinMode(MIST, OUTPUT);
  digitalWrite(LIGHT, LOW); pinMode(LIGHT, OUTPUT);
  digitalWrite(FAN, HIGH); pinMode(FAN, OUTPUT);
  pinMode(LED_BUILTIN, OUTPUT);
  pinMode(BUTTON, INPUT_PULLUP);
  pinMode(TACH, INPUT);  // UBUF Schmitt output, powered from logic USB.
  TCCR1A = _BV(WGM11);
  TCCR1B = _BV(WGM13) | _BV(WGM12) | _BV(CS10);
  ICR1 = PWM_TOP;
  ventilador(0);
  boton.iniciar(digitalRead(BUTTON) == LOW, millis());
  nivelAnterior = (PIND & _BV(PD7)) != 0;
  PCIFR = _BV(PCIF2);
  PCMSK2 = _BV(PCINT23);
  PCICR |= _BV(PCIE2);
  PCIFR = _BV(PCIF0);
  PCMSK0 = _BV(PCINT0);
  PCICR |= _BV(PCIE0);
  wdt_enable(WDTO_1S);
}

void loop() {
  uint32_t ahora = millis(), contador;
  bool potenciaCorrecta, falloCapturado;
  ATOMIC_BLOCK(ATOMIC_RESTORESTATE) {
    contador = pulsosGiro;
    potenciaCorrecta = (PINB & _BV(PB0)) != 0;
    capturaAlimentacion.observar(potenciaCorrecta);
    falloCapturado = capturaAlimentacion.fallo();
  }
  control.actualizar(ahora, boton.actualizar(digitalRead(BUTTON) == LOW, ahora), contador,
                     potenciaCorrecta, falloCapturado);
  digitalWrite(LIGHT, control.luz() ? HIGH : LOW);
  uint8_t ajuste = uint8_t(map(analogRead(SPEED), 0, 1023, 20, 80));
  ventilador(control.ventilador(ahora, ajuste));
  // Recheck PG and the latch at the write, so an ISR between the snapshot and
  // this block cannot be undone by a stale HIGH from the main loop.
  ATOMIC_BLOCK(ATOMIC_RESTORESTATE) {
    bool pgActual = (PINB & _BV(PB0)) != 0;
    if (control.activo()) capturaAlimentacion.armar(pgActual);
    else {
      capturaAlimentacion.desarmar();
      // Only an acknowledged/idle controller may clear the latch, with PG high.
      if (control.estado == ControlC2::ESPERA) capturaAlimentacion.reconocer(pgActual);
    }
    bool permitir = control.activo() && capturaAlimentacion.permitir(pgActual);
    PORTD = (PORTD & ~(_BV(PD5) | _BV(PD3))) |
            (permitir ? _BV(PD5) : 0) |
            (permitir && control.atomizador() ? _BV(PD3) : 0);
  }
  digitalWrite(LED_BUILTIN, control.estado == ControlC2::FALLO && (ahora / 250) % 2 ? HIGH : LOW);
  // Reset only after the outputs have been serviced. No auto restart after reset.
  wdt_reset();
}
