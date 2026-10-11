#pragma once
#include <stdint.h>

// Same debounce policy as C1, kept inside the standalone Arduino sketch.
class BotonC3 {
 public:
  void iniciar(bool pulsado, uint32_t ahora) {
    bruto = estable = pulsado;
    cambio = ahora;
    armado = !pulsado;
  }
  bool actualizar(bool pulsado, uint32_t ahora) {
    if (pulsado != bruto) { bruto = pulsado; cambio = ahora; }
    if (bruto == estable || uint32_t(ahora - cambio) < 35) return false;
    estable = bruto;
    if (!estable) { armado = true; return false; }
    if (!armado) return false;
    armado = false;
    return true;
  }
  bool pulsado() const { return estable; }
 private:
  bool bruto = false, estable = false, armado = true;
  uint32_t cambio = 0;
};
