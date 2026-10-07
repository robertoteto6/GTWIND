#include "ciclo.h"

// Candidate board: Arduino Uno R3 / ATmega328P, 16 MHz, 5 V.
// Fan PWM via external NPN open collector: D9 HIGH means fan PWM LOW.
// Atomizer and lighting have dedicated supply branches; pins are signals only.
constexpr uint8_t BUTTON = 2, MIST = 3, LIGHT = 4, FAN = 9, SPEED = A0;
constexpr uint16_t PWM_TOP = 639;  // 16 MHz / (1 * 640) = 25 kHz.
Ciclo ciclo;
Boton boton;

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
  digitalWrite(MIST, LOW); pinMode(MIST, OUTPUT);
  digitalWrite(LIGHT, LOW); pinMode(LIGHT, OUTPUT);
  digitalWrite(FAN, HIGH); pinMode(FAN, OUTPUT);
  pinMode(BUTTON, INPUT_PULLUP);
  TCCR1A = _BV(WGM11);
  TCCR1B = _BV(WGM13) | _BV(WGM12) | _BV(CS10);
  ICR1 = PWM_TOP;
  ventilador(0);
  boton.iniciar(digitalRead(BUTTON) == LOW, millis());
}

void loop() {
  uint32_t ahora = millis();
  ciclo.actualizar(ahora, boton.actualizar(digitalRead(BUTTON) == LOW, ahora));
  digitalWrite(MIST, ciclo.atomizador() ? HIGH : LOW);
  digitalWrite(LIGHT, ciclo.luz() ? HIGH : LOW);
  // Duty is an adjustment, not an airspeed measurement.
  uint8_t ajuste = uint8_t(map(analogRead(SPEED), 0, 1023, 20, 80));
  ventilador(ciclo.extractor() ? ajuste : 0);
}
