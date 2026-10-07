#include <assert.h>
#include <iostream>
#include "../firmware/gtwind_c1/ciclo.h"

int main() {
  Ciclo c;
  assert(!c.atomizador() && !c.extractor());
  c.actualizar(0, true);
  assert(c.estado == Ciclo::ARRANQUE && c.extractor() && !c.atomizador());
  c.actualizar(2999, false); assert(!c.atomizador());
  c.actualizar(3000, false); assert(c.atomizador());
  c.actualizar(22999, false); assert(c.atomizador());
  c.actualizar(23000, false); assert(c.estado == Ciclo::DESPEJADO && !c.atomizador());
  c.actualizar(24000, true); assert(c.estado == Ciclo::DESPEJADO);
  c.actualizar(30000, false); assert(c.estado == Ciclo::ESPERA && !c.luz());
  for (int i = 0; i < 10; ++i) {
    uint32_t t = 60000 + i * 60000;
    c.actualizar(t, true); c.actualizar(t + 3000, false); assert(c.atomizador());
    c.actualizar(t + 30000, false); assert(c.estado == Ciclo::ESPERA);
  }
  c.actualizar(700000, true); c.actualizar(701000, true);
  assert(c.estado == Ciclo::DESPEJADO && !c.atomizador());
  c.actualizar(708000, false); assert(c.estado == Ciclo::ESPERA);
  c.actualizar(800000, true); c.actualizar(805000, true); assert(!c.atomizador());
  c.actualizar(812000, false); assert(c.estado == Ciclo::ESPERA);
  c.actualizar(900000, true); c.actualizar(935000, false);
  assert(c.estado == Ciclo::ESPERA);  // Delayed polling cannot extend mist.
  Ciclo wrap;
  uint32_t start = UINT32_MAX - 1000;
  wrap.actualizar(start, true); wrap.actualizar(start + uint32_t(3000), false);
  assert(wrap.atomizador());
  wrap.actualizar(start + uint32_t(30000), false); assert(!wrap.extractor());
  Boton b;
  b.iniciar(true, 0); assert(!b.actualizar(true, 100));
  b.actualizar(false, 101); assert(!b.actualizar(false, 136));
  b.actualizar(true, 200); assert(!b.actualizar(true, 234));
  assert(b.actualizar(true, 235)); assert(!b.actualizar(true, 1000));
  b.actualizar(false, 1001); b.actualizar(true, 1005); b.actualizar(false, 1010);
  assert(!b.actualizar(false, 1045));
  b.actualizar(true, 1050); assert(b.actualizar(true, 1085));
  Boton bounce;
  bounce.iniciar(false, 0);
  bounce.actualizar(true, 10); bounce.actualizar(false, 20); bounce.actualizar(true, 25);
  assert(!bounce.actualizar(true, 59)); assert(bounce.actualizar(true, 60));
  std::cout << "PASS: cycle, cancellation, 10 repeats, debounce, boot-held button, delayed polling, rollover\n";
}
