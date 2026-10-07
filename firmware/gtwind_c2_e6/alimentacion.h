#pragma once

// Call main-side methods with interrupts disabled on the Uno. The byte-sized
// flags are also accessed by PCINT0. A captured fault survives PG recovery.
class CapturaAlimentacionC2 {
 public:
  void observar(bool pg) volatile {
    if (armada && !pg) capturada = true;
  }
  void armar(bool pg) volatile {
    armada = true;
    observar(pg);
  }
  void desarmar() volatile { armada = false; }
  void reconocer(bool pg) volatile {
    if (!armada && pg) capturada = false;
  }
  bool fallo() const volatile { return capturada; }
  bool permitir(bool pg) const volatile { return armada && pg && !capturada; }
 private:
  bool armada = false, capturada = false;
};
