#pragma once
#include <stdint.h>
#include "ajustes_q5.h"

// Called only by the control task, after inputs, supervision and output writes.
// A missed completion latches a fault until reset; no ISR or timer may feed WDI.
class LatidoQ5 {
 public:
  void iniciar(uint32_t t) { ultima=t;flanco=t;iniciado=true;nivel=true;fallo=false; }
  bool observar(uint32_t t) {
    if (!iniciado || uint32_t(t-ultima)>AjustesQ5::MAX_PAUSA_MS) fallo=true;
    return !fallo;
  }
  bool completar(uint32_t t) {
    if (!observar(t)) return false;
    ultima=t;
    if (uint32_t(t-flanco)>=AjustesQ5::SEMIPERIODO_MS) { nivel=!nivel;flanco=t; }
    return true;
  }
  bool correcto() const { return iniciado && !fallo; }
  bool alto() const { return nivel; }
 private:
  uint32_t ultima=0,flanco=0;
  bool iniciado=false,nivel=true,fallo=false;
};
