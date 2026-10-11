#pragma once

// Call every method inside the same ESP32 portMUX critical section. The
// flags are also accessed by the PG GPIO ISR. A captured fault survives PG recovery.
class CapturaAlimentacionC3 {
 public:
  inline __attribute__((always_inline)) void observar(bool pg) volatile {
    if (armada && !pg) capturada = true;
  }
  inline __attribute__((always_inline)) void armar(bool pg) volatile {
    armada = true;
    observar(pg);
  }
  inline __attribute__((always_inline)) void desarmar() volatile { armada = false; }
  inline __attribute__((always_inline)) void reconocer(bool pg) volatile {
    if (!armada && pg) capturada = false;
  }
  inline __attribute__((always_inline)) bool fallo() const volatile { return capturada; }
  inline __attribute__((always_inline)) bool permitir(bool pg) const volatile { return armada && pg && !capturada; }
 private:
  bool armada = false, capturada = false;
};
