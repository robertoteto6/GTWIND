#pragma once
#include <stdint.h>
#include "ajustes_grove.h"

// Port of Q2 for sampled digital inputs. Unknowns and analogue ramps are not inferred.
class SupervisorGroveQ3 {
 public:
  enum Estado { SIN_ALIMENTACION, ESTABILIZANDO, ESPERA, ARRANQUE_SECO, LISTO_SECO, FALLO, REARME };
  struct Entradas {
    bool logica=true, buck=true, pg=true, fault_n=true;
    bool banco_seco=false, boton=false, evento=false, reset=false;
  };
  void actualizar(uint32_t t, const Entradas& i) {
    using namespace AjustesGroveQ3;
    bool pulsacion=i.boton && liberado;
    liberado=!i.boton;
    bool alimentacion=i.logica && i.buck && i.pg;
    bool estabaActivo=activo() || estado==REARME;
    bool estabaFallo=estado==FALLO;
    if (i.reset) {
      transicion(SIN_ALIMENTACION,t);estableDesdeValido=false;liberado=false;
    }
    if (!alimentacion) {
      if (i.evento || estabaActivo) causa=true;
      estableDesdeValido=false;liberado=false;transicion(SIN_ALIMENTACION,t);
    } else {
      if (!estableDesdeValido) { estableDesde=t;estableDesdeValido=true; }
      bool estable=uint32_t(t-estableDesde)>=estabilidad_ms;
      if (i.evento) fallar(t);
      else if (estabaActivo && !i.banco_seco) fallar(t);
      else if (estado==REARME) {
        uint32_t dt=t-entrada;
        if (i.fault_n) {
          if (!altoDesdeValido) { altoDesde=t;altoDesdeValido=true; }
        } else altoDesdeValido=false;
        if (dt>=espera_rearme_max_ms) fallar(t);
        else if (estable && dt>=en_bajo_rearme_ms && altoDesdeValido &&
                 uint32_t(t-altoDesde)>=confirmacion_fault_alto_ms) {
          causa=false;transicion(ESPERA,t);liberado=!i.boton;
        }
      } else if (causa || estado==FALLO || !i.fault_n) {
        causa=true;transicion(FALLO,t);
        if (estabaFallo && pulsacion && estable && i.banco_seco && !i.reset && !i.evento)
          transicion(REARME,t);
      } else if (!estable) {
        transicion(ESTABILIZANDO,t);liberado=false;
      } else if (estado==SIN_ALIMENTACION || estado==ESTABILIZANDO) {
        transicion(ESPERA,t);liberado=!i.boton;
      } else if (estado==ESPERA) {
        if (pulsacion && i.banco_seco && !i.reset) {
          transicion(ARRANQUE_SECO,t);inicio=t;
        }
      } else if (activo()) {
        uint32_t dt=t-inicio;
        if (pulsacion || dt>=ciclo_seco_max_ms) transicion(ESPERA,t);
        else if (dt>=observacion_arranque_ms) estado=LISTO_SECO;
      }
    }
    permiso=activo() && alimentacion && i.fault_n && !i.evento && i.banco_seco && !i.reset;
  }
  bool solicitar() const { return permiso; }
  bool activo() const { return estado==ARRANQUE_SECO || estado==LISTO_SECO; }
  bool senalGrove() const { return false; }
  Estado estado=SIN_ALIMENTACION;
  bool causa=false;
 private:
  void transicion(Estado e,uint32_t t) { estado=e;entrada=t;altoDesdeValido=false; }
  void fallar(uint32_t t) { causa=true;transicion(FALLO,t); }
  bool liberado=false,estableDesdeValido=false,altoDesdeValido=false,permiso=false;
  uint32_t entrada=0,inicio=0,estableDesde=0,altoDesde=0;
};

// Final write gate is evaluated under the same ISR/main lock as event capture.
inline bool permisoFinalGrove(bool pedido,bool pg,bool fault_n,bool evento,bool bancoConfirmado=AjustesGroveQ3::HABILITAR_BANCO_SECO) {
  return bancoConfirmado && pedido && pg && fault_n && !evento;
}
