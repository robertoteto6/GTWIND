#pragma once
#include <stdint.h>

// Values are trial settings, not measured airflow or validated fan limits.
namespace AjustesC2 {
constexpr bool HABILITAR_NIEBLA = false;
constexpr uint32_t ARRANQUE_MS = 3000, NIEBLA_MS = 20000, DESPEJADO_MS = 7000;
constexpr uint32_t IMPULSO_MS = 1000, VENTANA_GIRO_MS = 500;
constexpr uint32_t MAX_VENTANA_MS = 600, MAX_PAUSA_MS = 100;
constexpr uint16_t MIN_PULSOS_S = 6, MAX_PULSOS_S = 200;
}

class GiroC2 {
 public:
  void iniciar(uint32_t ahora, uint32_t contador) {
    inicio = ahora; anterior = contador; valido = false;
  }
  void actualizar(uint32_t ahora, uint32_t contador) {
    uint32_t dt = ahora - inicio;
    if (dt < AjustesC2::VENTANA_GIRO_MS) return;
    uint32_t pulsos = contador - anterior;
    // Compare rates without assuming pulses per revolution. Cap before
    // multiplication to prevent a corrupt/noisy counter from overflowing.
    valido = dt <= AjustesC2::MAX_VENTANA_MS && pulsos <= 120 &&
      pulsos * 1000 >= uint32_t(AjustesC2::MIN_PULSOS_S) * dt &&
      pulsos * 1000 <= uint32_t(AjustesC2::MAX_PULSOS_S) * dt;
    inicio = ahora; anterior = contador;
  }
  bool correcto() const { return valido; }
 private:
  uint32_t inicio = 0, anterior = 0;
  bool valido = false;
};

class ControlC2 {
 public:
  enum Estado { ESPERA, ARRANQUE, NIEBLA, DESPEJADO, FALLO };
  enum Motivo { NINGUNO, SIN_GIRO, PAUSA_CONTROL, ALIMENTACION };
  explicit ControlC2(bool habilitar = AjustesC2::HABILITAR_NIEBLA)
    : nieblaHabilitada(habilitar) {}

  void actualizar(uint32_t ahora, bool pulsacion, uint32_t contador, bool alimentacionCorrecta,
                  bool falloCapturado = false) {
    uint32_t pausa = ahora - ultimaConsulta;
    ultimaConsulta = ahora;
    // Supply loss takes priority over cancellation and timed state changes.
    if ((!alimentacionCorrecta || falloCapturado) &&
        (activo() || (estado == ESPERA && pulsacion))) {
      fallar(ALIMENTACION); return;
    }
    if (activo() && pausa > AjustesC2::MAX_PAUSA_MS) {
      fallar(PAUSA_CONTROL); return;
    }
    if (estado == FALLO) {
      // Acknowledgement never restarts the cycle on the same press.
      if (pulsacion && alimentacionCorrecta) { estado = ESPERA; motivo = NINGUNO; }
      return;
    }
    if (activo()) {
      giro.actualizar(ahora, contador);
      bool exigirGiro = estado == NIEBLA ||
        (estado == DESPEJADO && uint32_t(ahora - inicioVentilacion) >= AjustesC2::ARRANQUE_MS);
      if (exigirGiro && !giro.correcto()) {
        fallar(SIN_GIRO); return;
      }
      uint32_t duracion = estado == ARRANQUE ? AjustesC2::ARRANQUE_MS :
        estado == NIEBLA ? AjustesC2::NIEBLA_MS : AjustesC2::DESPEJADO_MS;
      if (uint32_t(ahora - inicio) >= duracion) {
        if (estado == ARRANQUE && !giro.correcto()) {
          fallar(SIN_GIRO); return;
        }
        inicio += duracion;
        estado = estado == ARRANQUE ? NIEBLA : estado == NIEBLA ? DESPEJADO : ESPERA;
      }
    }
    if (!pulsacion) return;
    if (estado == ESPERA) {
      giro.iniciar(ahora, contador);
      inicio = inicioVentilacion = ahora; estado = ARRANQUE;
    } else if (estado == ARRANQUE || estado == NIEBLA) {
      inicio = ahora; estado = DESPEJADO;
    }
  }
  bool activo() const { return estado == ARRANQUE || estado == NIEBLA || estado == DESPEJADO; }
  bool atomizador() const { return nieblaHabilitada && estado == NIEBLA && giro.correcto(); }
  bool luz() const { return activo(); }
  uint8_t ventilador(uint32_t ahora, uint8_t ajuste) const {
    if (!activo()) return 0;
    if (estado == ARRANQUE && uint32_t(ahora - inicio) < AjustesC2::IMPULSO_MS) return 100;
    return ajuste < 20 ? 20 : ajuste > 80 ? 80 : ajuste;
  }
  Estado estado = ESPERA;
  Motivo motivo = NINGUNO;
 private:
  void fallar(Motivo razon) { estado = FALLO; motivo = razon; }
  bool nieblaHabilitada;
  uint32_t inicio = 0, inicioVentilacion = 0, ultimaConsulta = 0;
  GiroC2 giro;
};
