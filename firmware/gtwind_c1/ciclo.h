#pragma once
#include <stdint.h>

// A press event must already have been debounced by the caller.
class Ciclo {
 public:
  enum Estado { ESPERA, ARRANQUE, NIEBLA, DESPEJADO };
  static const uint32_t ARRANQUE_MS = 3000;
  static const uint32_t NIEBLA_MS = 20000;
  static const uint32_t DESPEJADO_MS = 7000;
  Estado estado = ESPERA;

  void actualizar(uint32_t ahora, bool pulsacion) {
    // Advance from the previous deadline so normal polling adds no drift.
    // A delayed caller must never produce an extra full mist window.
    for (uint8_t n = 0; n < 3; ++n) {
      uint32_t duracion = estado == ARRANQUE ? ARRANQUE_MS :
                          estado == NIEBLA ? NIEBLA_MS :
                          estado == DESPEJADO ? DESPEJADO_MS : 0;
      if (estado == ESPERA || uint32_t(ahora - inicio) < duracion) break;
      inicio += duracion;
      estado = estado == ARRANQUE ? NIEBLA : estado == NIEBLA ? DESPEJADO : ESPERA;
    }
    if (!pulsacion) return;
    if (estado == ESPERA) {
      estado = ARRANQUE;
      inicio = ahora;
    } else if (estado == ARRANQUE || estado == NIEBLA) {
      estado = DESPEJADO;
      inicio = ahora;
    }
  }
  bool extractor() const { return estado != ESPERA; }
  bool atomizador() const { return estado == NIEBLA; }
  bool luz() const { return estado != ESPERA; }

 private:
  uint32_t inicio = 0;
};

class Boton {
 public:
  void iniciar(bool pulsado, uint32_t ahora) {
    bruto = estable = pulsado;
    cambio = ahora;
    armado = !pulsado;  // Held on boot: release before accepting a press.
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
 private:
  bool bruto = false, estable = false, armado = true;
  uint32_t cambio = 0;
};
