#pragma once
#include <stdint.h>
#include "control.h"
#include "ajustes_q8.h"

// 12 V bus read through a resistive divider module on an ADC pin, once per loop
// pass (about 1 ms). It stands in for the supervisor PG of C3-E1: a reading must
// stay out of the window for several samples before the bus is bad, and stay in
// it for much longer before it is good again.
class VentanaBusQ8 {
 public:
  bool actualizar(uint32_t adc_mv) {
    // Cap before scaling so a corrupt reading can neither overflow nor look valid.
    if (adc_mv > 4000) adc_mv = 4000;
    bus_mv = adc_mv * AjustesQ8::DIVISOR_MILESIMAS / 1000;
    if (bus_mv >= AjustesQ8::BUS_MIN_MV && bus_mv <= AjustesQ8::BUS_MAX_MV) {
      malas = 0;
      if (buenas < AjustesQ8::MUESTRAS_VALIDO) buenas++;
    } else {
      buenas = 0;
      if (malas < AjustesQ8::MUESTRAS_FALLO) malas++;
    }
    if (malas >= AjustesQ8::MUESTRAS_FALLO) valido = false;
    else if (buenas >= AjustesQ8::MUESTRAS_VALIDO) valido = true;
    return valido;
  }
  bool correcto() const { return valido; }
  uint32_t milivoltios() const { return bus_mv; }
 private:
  uint32_t bus_mv = 0;
  uint16_t buenas = 0;
  uint8_t malas = 0;
  bool valido = false;
};

// The fan PWM input is driven straight from the GPIO: not inverted, unlike C3-E1,
// where an external open-drain transistor inverted it.
constexpr uint32_t dutyVentiladorQ8(uint8_t porcentaje, uint8_t bits) {
  return ((uint32_t(1) << bits) * porcentaje) / 100;
}

// On-board LED: steady during a cycle, a short flash while waiting and a counted
// group of flashes after a latched fault: 2 no rotation, 3 control pause, 4 supply.
inline bool indicadorQ8(ControlC3::Estado estado, ControlC3::Motivo motivo, uint32_t ahora) {
  if (estado == ControlC3::ESPERA) return ahora % 2000 < 50;
  if (estado != ControlC3::FALLO) return true;
  uint32_t destellos = motivo == ControlC3::SIN_GIRO ? 2 : motivo == ControlC3::PAUSA_CONTROL ? 3 : 4;
  uint32_t fase = ahora % (destellos * 400 + 1400);
  return fase < destellos * 400 && fase % 400 < 200;
}
