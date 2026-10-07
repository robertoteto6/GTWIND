#include <assert.h>
#include <iostream>
#include "../firmware/gtwind_c2_e6/alimentacion.h"
#include "../firmware/gtwind_c2_e6/control.h"
#include "../firmware/gtwind_c2_e6/boton.h"

struct Banco {
  ControlC2 c;
  uint32_t t, n;
  Banco(bool niebla = true, uint32_t tiempo = 0, uint32_t cuenta = 0)
    : c(niebla), t(tiempo), n(cuenta) {}
  void iniciar() { c.actualizar(t, true, n, true); }
  void avanzar(uint32_t ms, bool girando = true) {
    assert(ms % 10 == 0);
    for (uint32_t i = 0; i < ms; i += 10) {
      t += 10;
      // 20 pulses/s; represents the low-speed reference, not measured RPM.
      if (girando && i % 50 == 0) ++n;
      c.actualizar(t, false, n, true);
    }
  }
  void pulsar() { c.actualizar(t, true, n, true); }
};

int main() {
  Banco b;
  assert(!b.c.atomizador() && b.c.ventilador(0, 40) == 0);
  b.iniciar(); assert(b.c.ventilador(b.t, 20) == 100);
  b.avanzar(1000); assert(b.c.ventilador(b.t, 20) == 20);
  b.avanzar(1990); assert(!b.c.atomizador());
  b.avanzar(10); assert(b.c.atomizador());
  b.avanzar(19990); assert(b.c.atomizador());
  b.avanzar(10); assert(b.c.estado == ControlC2::DESPEJADO && !b.c.atomizador());
  b.pulsar(); assert(b.c.estado == ControlC2::DESPEJADO);
  b.avanzar(7000); assert(b.c.estado == ControlC2::ESPERA);
  for (int i = 0; i < 10; ++i) { b.iniciar(); b.avanzar(30000); assert(!b.c.activo()); }

  Banco seco(false);
  seco.iniciar();
  for (int i = 0; i < 3000; ++i) { seco.avanzar(10); assert(!seco.c.atomizador()); }
  ControlC2 predeterminado;
  predeterminado.actualizar(0, true, 0, true);
  for (uint32_t t = 10; t <= 23000; t += 10) {
    predeterminado.actualizar(t, false, t / 50, true);
    assert(!predeterminado.atomizador());
  }

  Banco parado;
  parado.iniciar(); parado.avanzar(3000, false);
  assert(parado.c.estado == ControlC2::FALLO && parado.c.motivo == ControlC2::SIN_GIRO);
  assert(!parado.c.atomizador() && parado.c.ventilador(parado.t, 50) == 0);
  parado.avanzar(1000); assert(parado.c.estado == ControlC2::FALLO);
  parado.pulsar(); assert(parado.c.estado == ControlC2::ESPERA);
  parado.pulsar(); parado.avanzar(3000); assert(parado.c.atomizador());

  for (uint32_t retraso = 0; retraso < 500; retraso += 10) {
    Banco fallo;
    fallo.iniciar(); fallo.avanzar(4000 + retraso);
    fallo.avanzar(1000, false);
    assert(fallo.c.estado == ControlC2::FALLO && !fallo.c.atomizador());
  }
  Banco despejando;
  despejando.iniciar(); despejando.avanzar(23000); despejando.avanzar(1000, false);
  assert(despejando.c.estado == ControlC2::FALLO);

  for (uint32_t fase : {1000u, 5000u, 25000u}) {
    Banco pausa;
    pausa.iniciar(); pausa.avanzar(fase);
    pausa.c.actualizar(pausa.t + 101, false, pausa.n + 5, true);
    assert(pausa.c.estado == ControlC2::FALLO && pausa.c.motivo == ControlC2::PAUSA_CONTROL);
    assert(!pausa.c.atomizador());
  }
  for (uint32_t fase : {10u, 1000u, 5000u}) {
    Banco cancelar;
    cancelar.iniciar(); cancelar.avanzar(fase); cancelar.pulsar();
    assert(cancelar.c.estado == ControlC2::DESPEJADO && !cancelar.c.atomizador());
    cancelar.avanzar(7000); assert(!cancelar.c.activo());
  }
  Banco vuelta(true, UINT32_MAX - 1000, UINT32_MAX - 10);
  vuelta.iniciar(); vuelta.avanzar(3000); assert(vuelta.c.atomizador());
  vuelta.avanzar(27000); assert(!vuelta.c.activo());

  GiroC2 g;
  g.iniciar(0, 0); g.actualizar(500, 2); assert(!g.correcto());
  g.actualizar(1000, 5); assert(g.correcto());
  g.actualizar(1500, 106); assert(!g.correcto());
  g.actualizar(2000, UINT32_MAX); assert(!g.correcto());
  g.iniciar(0, 0); g.actualizar(601, 12); assert(!g.correcto());

  BotonC2 held;
  held.iniciar(true, 0); assert(!held.actualizar(true, 1000));
  held.actualizar(false, 1010); assert(!held.actualizar(false, 1045));
  held.actualizar(true, 1050); assert(held.actualizar(true, 1085));
  assert(!held.actualizar(true, 5000));
  BotonC2 bounce;
  bounce.iniciar(false, 0);
  bounce.actualizar(true, 10); bounce.actualizar(false, 20); bounce.actualizar(true, 25);
  assert(!bounce.actualizar(true, 59)); assert(bounce.actualizar(true, 60));
  BotonC2 rollover;
  rollover.iniciar(false, UINT32_MAX - 20);
  rollover.actualizar(true, UINT32_MAX - 10);
  assert(!rollover.actualizar(true, 23)); assert(rollover.actualizar(true, 24));
  ControlC2 sinFuente(true);
  sinFuente.actualizar(0, false, 0, false);
  assert(sinFuente.estado == ControlC2::ESPERA);
  sinFuente.actualizar(10, true, 0, false);
  assert(sinFuente.estado == ControlC2::FALLO && sinFuente.motivo == ControlC2::ALIMENTACION);
  sinFuente.actualizar(20, true, 0, false);
  assert(sinFuente.estado == ControlC2::FALLO);
  sinFuente.actualizar(30, false, 0, true);
  assert(sinFuente.estado == ControlC2::FALLO);
  sinFuente.actualizar(40, true, 0, true);
  assert(sinFuente.estado == ControlC2::ESPERA && !sinFuente.activo());
  sinFuente.actualizar(50, true, 0, true);
  assert(sinFuente.estado == ControlC2::ARRANQUE);
  for (uint32_t fase : {10u, 1000u, 2990u, 3000u, 5000u, 22990u, 23000u, 25000u, 29990u}) {
    Banco perdido;
    perdido.iniciar(); perdido.avanzar(fase);
    perdido.c.actualizar(perdido.t + 10, true, perdido.n, false);
    assert(perdido.c.estado == ControlC2::FALLO && perdido.c.motivo == ControlC2::ALIMENTACION);
    assert(!perdido.c.atomizador() && !perdido.c.luz() && perdido.c.ventilador(perdido.t, 50) == 0);
    perdido.c.actualizar(perdido.t + 20, false, perdido.n, true);
    assert(perdido.c.estado == ControlC2::FALLO);  // Recovery never auto restarts.
    perdido.c.actualizar(perdido.t + 30, true, perdido.n, true);
    assert(perdido.c.estado == ControlC2::ESPERA);
  }
  volatile CapturaAlimentacionC2 captura;
  captura.observar(false); assert(!captura.fallo());  // Idle loss is not latched.
  captura.armar(true); assert(captura.permitir(true));
  captura.observar(false); assert(captura.fallo() && !captura.permitir(false));
  captura.observar(true); assert(captura.fallo() && !captura.permitir(true));
  captura.reconocer(true); assert(captura.fallo());  // Cannot clear while armed.
  captura.desarmar(); captura.reconocer(false); assert(captura.fallo());
  captura.reconocer(true); assert(!captura.fallo());
  captura.armar(false); assert(captura.fallo());  // Falling during arm is caught.
  for (uint32_t fase : {10u, 1000u, 2990u, 3000u, 5000u, 22990u, 23000u, 25000u, 29990u}) {
    Banco breve;
    volatile CapturaAlimentacionC2 evento;
    breve.iniciar(); breve.avanzar(fase); evento.armar(true);
    // A low interrupt occurs and PG recovers before the next main-loop read.
    evento.observar(false); evento.observar(true);
    assert(!evento.permitir(true));
    breve.c.actualizar(breve.t+10, false, breve.n, true, evento.fallo());
    assert(breve.c.estado==ControlC2::FALLO && breve.c.motivo==ControlC2::ALIMENTACION);
    breve.c.actualizar(breve.t+20, false, breve.n, true, evento.fallo());
    assert(breve.c.estado==ControlC2::FALLO);
    breve.c.actualizar(breve.t+30, true, breve.n, true, evento.fallo());
    assert(breve.c.estado==ControlC2::ESPERA);
    evento.desarmar(); evento.reconocer(true);
    breve.c.actualizar(breve.t+40, true, breve.n, true, evento.fallo());
    assert(breve.c.estado==ControlC2::ARRANQUE);
  }
  // Interrupt after an old snapshot but before the output write: live latch
  // vetoes the write despite that snapshot's good PG and active controller.
  volatile CapturaAlimentacionC2 carrera;
  carrera.armar(true); bool instantanea=carrera.permitir(true);
  assert(instantanea); carrera.observar(false); carrera.observar(true);
  assert(!carrera.permitir(true));
  std::cout << "PASS E6: brief PG events in nine phases, idle/arming/acknowledgement and stale-output race\n";
  std::cout << "PASS E5: supply loss in nine cycle positions, no-source start, recovery/acknowledgement\n";
  std::cout << "PASS C2: normal/dry cycles, 10 repeats, cancellation, no/stale/noisy tach, "
               "latched fault, acknowledgement, polling gap, timer/counter rollover, boot-held button\n";
}
