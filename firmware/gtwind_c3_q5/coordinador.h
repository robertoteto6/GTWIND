#pragma once
#include <stdint.h>
#include "control.h"
#include "ajustes_q5.h"

// One cycle/button owns fan start, verified tach, dry load and purge.
// The dry load never gets an independent button cycle or a fog signal.
class CoordinadorQ5 {
 public:
  struct Entradas {
    bool pg=true, fault_n=true, evento_pg=false, evento_grove=false;
    bool pulsacion=false, latido_correcto=true;
    bool banco_seco=AjustesQ5::HABILITAR_BANCO_SECO;
    uint32_t pulsos=0;
  };
  void actualizar(uint32_t t,const Entradas& i) {
    if (!i.latido_correcto) { control.detener(ControlC3::LATIDO);estable=false;return; }
    const bool sano=i.pg && i.fault_n && !i.evento_pg && !i.evento_grove;
    if (!sano) {
      estable=false;
      if (control.activo() || !i.fault_n || i.evento_grove || i.evento_pg)
        control.detener((!i.fault_n || i.evento_grove)?ControlC3::GROVE:ControlC3::ALIMENTACION);
      return;
    }
    if (!estable) { desde=t;estable=true; }
    const bool cualificado=uint32_t(t-desde)>=AjustesQ5::ESTABILIDAD_MS;
    // Acknowledgement is deliberately a separate press from a new start.
    // ControlC3 returns immediately after clearing a fault.
    const bool pulsacion=i.pulsacion && cualificado;
    if (control.activo() && permiso && !i.banco_seco) {
      permiso=false;control.detener(ControlC3::GROVE);return;
    }
    bool estabaActivo=control.activo();
    control.actualizar(t,pulsacion,i.pulsos,i.pg,i.evento_pg);
    if (!estabaActivo && control.activo()) permiso=i.banco_seco;
    if (!control.activo()) permiso=false;
  }
  bool solicitar() const {
    return permiso && control.estado==ControlC3::NIEBLA && control.giroCorrecto();
  }
  bool ventilacion() const { return control.activo(); }
  uint8_t ventilador(uint32_t t,uint8_t ajuste) const { return control.ventilador(t,ajuste); }
  ControlC3 control{false};
 private:
  uint32_t desde=0;
  bool estable=false,permiso=false;
};

// Evaluated under the same lock as ISR capture. A last-moment fault vetoes writes.
inline bool permisoFinalQ5(bool pedido,bool ventilacion,bool pg,bool fault_n,
                          bool evento,bool latido,bool banco=AjustesQ5::HABILITAR_BANCO_SECO) {
  return banco && pedido && ventilacion && pg && fault_n && !evento && latido;
}
