#include <cassert>
#include <iostream>
#include <limits>
#include "../firmware/gtwind_c3_q5/coordinador.h"
#include "../firmware/gtwind_c3_q5/latido.h"
#include "../firmware/gtwind_c3_q5/boton.h"
#include "../firmware/gtwind_c3_q5/perfil.h"

struct Banco {
  CoordinadorQ5 s;
  CoordinadorQ5::Entradas i;
  uint32_t origin=0,t=0;
  Banco(uint32_t base=0):origin(base) { i.banco_seco=true;step(0);step(100); }
  void step(uint32_t elapsed,bool press=false) {
    t=elapsed;i.pulsacion=press;i.pulsos=elapsed/50;
    s.actualizar(origin+elapsed,i);
  }
  void run(uint32_t end) { while(t<end)step(t+10); }
  void start() {step(t+10,true);}
  void ready() {start();run(t+3000);assert(s.solicitar());}
};
int main(){
  static_assert(!AjustesQ5::HABILITAR_BANCO_SECO && !AjustesQ5::HABILITAR_WDI && !AjustesC3::HABILITAR_NIEBLA,"Permissions must remain OFF");
  static_assert(PinesC3::WDI==4 && PinesC3::GROVE_REQUEST==9 && PinesC3::GROVE_FAULT_N==2,"GPIO contract");
  unsigned scenarios=0;
  // Valid fan start is necessary before any request; it is not airflow evidence.
  for(uint32_t base : {uint32_t(0),std::numeric_limits<uint32_t>::max()-1500}){
    Banco b(base);b.start();b.run(3100);assert(!b.s.solicitar());
    b.step(3110);assert(b.s.solicitar());assert(!b.s.control.atomizador());
    b.run(4110);assert(!b.s.solicitar());assert(b.s.control.estado==ControlC3::DESPEJADO);
    b.run(11110);assert(!b.s.ventilacion());scenarios++;
  }
  // No tach pulse, excessive count, or missed sampling stops the shared cycle.
  for(int kind=0;kind<3;kind++){
    CoordinadorQ5 s;CoordinadorQ5::Entradas i;i.banco_seco=true;
    s.actualizar(0,i);s.actualizar(100,i);i.pulsacion=true;s.actualizar(110,i);i.pulsacion=false;
    if(kind==2)s.actualizar(300,i);
    else for(uint32_t t=120;t<=3110;t+=10){i.pulsos=kind==0?0:t;s.actualizar(t,i);assert(!s.solicitar());}
    assert(s.control.estado==ControlC3::FALLO);scenarios++;
  }
  // Pulse cancellation changes to purge; it never leaves Grove requested.
  {Banco b;b.ready();b.step(b.t+10,true);assert(!b.s.solicitar());assert(b.s.control.estado==ControlC3::DESPEJADO);scenarios++;}
  // Instantaneous and captured PG/Grove faults: no auto restart, ack then new start.
  for(int kind=0;kind<4;kind++){
    Banco b;b.ready();
    if(kind==0)b.i.pg=false;
    if(kind==1)b.i.fault_n=false;
    if(kind==2)b.i.evento_pg=true;
    if(kind==3)b.i.evento_grove=true;
    b.step(b.t+10);assert(!b.s.solicitar());assert(!b.s.ventilacion());
    b.i.pg=true;b.i.fault_n=true;b.i.evento_pg=false;b.i.evento_grove=false;
    b.step(b.t+10);b.step(b.t+10,true);assert(b.s.control.estado==ControlC3::FALLO);
    b.run(b.t+100);assert(b.s.control.estado==ControlC3::FALLO);
    b.step(b.t+10,true);assert(b.s.control.estado==ControlC3::ESPERA);assert(!b.s.solicitar());
    b.start();assert(b.s.control.estado==ControlC3::ARRANQUE);assert(!b.s.solicitar());scenarios++;
  }
  // Permission removal latches; enabling halfway through a fan-only cycle cannot start a load.
  {Banco b;b.ready();b.i.banco_seco=false;b.step(b.t+10);assert(!b.s.solicitar());assert(!b.s.ventilacion());scenarios++;}
  {Banco b;b.i.banco_seco=false;b.start();b.i.banco_seco=true;b.run(b.t+3000);assert(!b.s.solicitar());scenarios++;}
  // Delivered default remains fan-only even when the synthetic tach is valid.
  {Banco b;b.i.banco_seco=AjustesQ5::HABILITAR_BANCO_SECO;b.start();b.run(b.t+3000);assert(!b.s.solicitar());scenarios++;}
  // A held button at boot needs a debounced release then a new press.
  {BotonC3 button;button.iniciar(true,0);assert(!button.actualizar(true,200));
   assert(!button.actualizar(false,210));assert(!button.actualizar(false,250));
   assert(!button.actualizar(true,260));assert(button.actualizar(true,300));scenarios++;}
  // Heartbeat stops after an unfinished/late cycle, at either output phase, including rollover.
  for(uint32_t base:{uint32_t(0),std::numeric_limits<uint32_t>::max()-50}){
    for(uint32_t step:{uint32_t(1),uint32_t(7),uint32_t(10)}){
      LatidoQ5 h;h.iniciar(base);uint32_t lastFall=0;bool prev=true;unsigned falls=0;
      for(uint32_t t=step;t<=2000;t+=step){
        assert(h.observar(base+t));assert(h.completar(base+t));
        if(prev&&!h.alto()){if(falls)assert(t-lastFall<=48);lastFall=t;falls++;}prev=h.alto();
      }
      assert(falls>20);const bool frozen=h.alto();assert(!h.observar(base+2100));
      assert(!h.completar(base+2101));assert(h.alto()==frozen);assert(!h.correcto());scenarios++;
    }
  }
  {LatidoQ5 h;assert(!h.completar(0));h.iniciar(0);assert(h.completar(10));assert(!h.completar(21));assert(!h.completar(22));scenarios++;}
  {Banco b;b.ready();b.i.latido_correcto=false;b.step(b.t+10);assert(!b.s.solicitar());assert(!b.s.ventilacion());b.step(b.t+200,true);assert(b.s.control.motivo==ControlC3::LATIDO);scenarios++;}
  // All final-write combinations, including a fault arriving after controller update.
  for(unsigned n=0;n<128;n++){
    bool ok=permisoFinalQ5(n&1,n&2,n&4,n&8,n&16,n&32,n&64);
    assert(ok==bool((n&1)&&(n&2)&&(n&4)&&(n&8)&&!(n&16)&&(n&32)&&(n&64)));
    assert(!permisoFinalQ5(n&1,n&2,n&4,n&8,n&16,n&32));
  }
  std::cout<<"{\"revision\":\"C3-Q5\",\"resultado\":\"superado\",\"historias_logicas\":"<<scenarios
    <<",\"combinaciones_puerta\":128,\"tipo_evidencia\":\"pruebas de software con entradas sinteticas\",\"ensayos_fisicos\":0}\n";
}
