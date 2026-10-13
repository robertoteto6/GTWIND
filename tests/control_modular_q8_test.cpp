#include <cassert>
#include <iostream>
#include <limits>
#include "../firmware/gtwind_c3_q8/modular.h"
#include "../firmware/gtwind_c3_q8/boton.h"
#include "../firmware/gtwind_c3_q8/alimentacion.h"
#include "../firmware/gtwind_c3_q8/perfil.h"

// Same order of calls as loop() in the sketch, with synthetic bus, tach and button.
struct Banco {
  ControlC3 control;
  VentanaBusQ8 bus;
  CapturaAlimentacionC3 captura;
  uint32_t origin=0,t=0,adc=2400;
  bool tach=true,luz=false,fan=false,mist=false;
  explicit Banco(uint32_t base=0):origin(base) { run(200); }
  void step(uint32_t elapsed,bool press=false) {
    t=elapsed;
    bool pg=bus.actualizar(adc);
    captura.observar(pg);
    control.actualizar(origin+t,press,tach?t/50:0,pg,captura.fallo());
    if(control.activo())captura.armar(pg);
    else {captura.desarmar();if(control.estado==ControlC3::ESPERA)captura.reconocer(pg);}
    bool permitir=control.activo()&&captura.permitir(pg);
    luz=permitir&&control.luz();fan=permitir;mist=permitir&&control.atomizador();
  }
  void run(uint32_t end) { while(t<end)step(t+1); }
  void press() { step(t+1,true); }
};

int main(){
  static_assert(!AjustesC3::HABILITAR_NIEBLA,"Fog must remain OFF");
  static_assert(PinesC3::BUTTON==5 && PinesC3::MIST==6 && PinesC3::LIGHT==7 && PinesC3::FAN_ENABLE==8 &&
    PinesC3::TACH==10 && PinesC3::FAN==18 && PinesC3::SPEED==1 && PinesC3::BUS_SENSE==2,"GPIO contract");
  static_assert(dutyVentiladorQ8(20,10)==204 && dutyVentiladorQ8(50,10)==512 && dutyVentiladorQ8(80,10)==819,"PWM is not inverted");
  unsigned scenarios=0;
  // Bus window: nominal 12 V is valid only after it has been stable; limits are inclusive.
  {VentanaBusQ8 b;for(int i=0;i<99;i++)assert(!b.actualizar(2400));assert(b.actualizar(2400));assert(b.milivoltios()==12000);
   assert(b.actualizar(1900)&&b.actualizar(2900));scenarios++;}
  // Two stray samples are tolerated; the third consecutive one is a fault, on either side.
  for(uint32_t bad:{uint32_t(0),uint32_t(920),uint32_t(1899),uint32_t(2901),uint32_t(3100),std::numeric_limits<uint32_t>::max()}){
    VentanaBusQ8 b;for(int i=0;i<100;i++)b.actualizar(2400);
    assert(b.actualizar(bad)&&b.actualizar(bad));assert(b.actualizar(2400));
    assert(b.actualizar(bad)&&b.actualizar(bad));assert(!b.actualizar(bad));
    // Recovery needs the whole stability count again, restarted by any bad sample.
    for(int i=0;i<99;i++)assert(!b.actualizar(2400));
    assert(!b.actualizar(bad));for(int i=0;i<99;i++)assert(!b.actualizar(2400));assert(b.actualizar(2400));scenarios++;
  }
  // Dry cycle 3/20/7 s: fan and light follow the cycle, fog never requested. Also across millis() rollover.
  for(uint32_t base:{uint32_t(0),std::numeric_limits<uint32_t>::max()-1500}){
    Banco b(base);assert(!b.fan&&!b.luz&&!b.mist);
    b.press();assert(b.control.estado==ControlC3::ARRANQUE&&b.fan&&b.luz&&!b.mist);
    assert(b.control.ventilador(base+b.t,50)==100);b.run(b.t+1100);assert(b.control.ventilador(base+b.t,50)==50);
    assert(b.control.ventilador(base+b.t,5)==20&&b.control.ventilador(base+b.t,95)==80);
    b.run(3300);assert(b.control.estado==ControlC3::NIEBLA&&b.fan&&b.luz&&!b.mist);
    b.run(23300);assert(b.control.estado==ControlC3::DESPEJADO&&b.fan&&!b.mist);
    b.run(30300);assert(b.control.estado==ControlC3::ESPERA&&!b.fan&&!b.luz&&!b.mist);
    assert(b.control.ventilador(base+b.t,50)==0);scenarios++;
  }
  // A second press cancels into the purge; nothing restarts by itself afterwards.
  {Banco b;b.press();b.run(5000);b.step(b.t+1,false);b.press();assert(b.control.estado==ControlC3::DESPEJADO);
   b.run(b.t+7100);assert(b.control.estado==ControlC3::ESPERA&&!b.fan);scenarios++;}
  // Starting without a valid bus (USB only, wrong adapter) is a latched supply fault.
  for(uint32_t adc:{uint32_t(0),uint32_t(920),uint32_t(3100)}){
    Banco b;b.adc=adc;b.run(b.t+10);b.press();
    assert(b.control.estado==ControlC3::FALLO&&b.control.motivo==ControlC3::ALIMENTACION&&!b.fan&&!b.luz&&!b.mist);scenarios++;
  }
  // Bus leaving the window in any active state opens every relay within three samples and latches.
  for(uint32_t when:{uint32_t(1000),uint32_t(10000),uint32_t(26000)})for(uint32_t adc:{uint32_t(1500),uint32_t(3000)}){
    Banco b;b.press();b.run(when);assert(b.fan);b.adc=adc;b.step(b.t+1);b.step(b.t+1);assert(b.fan);
    b.step(b.t+1);assert(!b.fan&&!b.luz&&!b.mist);b.step(b.t+1);
    assert(b.control.estado==ControlC3::FALLO&&b.control.motivo==ControlC3::ALIMENTACION);
    // The bus coming back does not restart: stable bus, one press to acknowledge, another to start.
    b.adc=2400;b.run(b.t+50);b.press();assert(b.control.estado==ControlC3::FALLO&&!b.fan);
    b.run(b.t+200);assert(b.control.estado==ControlC3::FALLO&&!b.fan);
    b.press();assert(b.control.estado==ControlC3::ESPERA&&!b.fan);
    b.run(b.t+10);b.press();assert(b.control.estado==ControlC3::ARRANQUE&&b.fan);scenarios++;
  }
  // No tach pulses: the cycle ends in a latched fault at the end of the start window.
  {Banco b;b.tach=false;b.press();b.run(2900);assert(b.fan);b.run(3300);
   assert(b.control.estado==ControlC3::FALLO&&b.control.motivo==ControlC3::SIN_GIRO&&!b.fan&&!b.luz);scenarios++;}
  // A stalled control loop is a fault of its own.
  {Banco b;b.press();b.run(1000);b.step(b.t+150);assert(b.control.estado==ControlC3::FALLO&&b.control.motivo==ControlC3::PAUSA_CONTROL&&!b.fan);scenarios++;}
  // Held or bouncing button: one debounced press, re-armed only after release.
  {BotonC3 k;k.iniciar(true,0);assert(!k.actualizar(true,100));assert(!k.actualizar(false,110));assert(!k.actualizar(false,150));
   assert(!k.actualizar(true,160));assert(!k.actualizar(false,170));assert(!k.actualizar(true,180));assert(k.actualizar(true,220));
   assert(!k.actualizar(true,5000));scenarios++;}
  // Status LED: steady in a cycle, short flash waiting, 2/3/4 counted flashes per fault reason.
  {assert(indicadorQ8(ControlC3::ARRANQUE,ControlC3::NINGUNO,123)&&indicadorQ8(ControlC3::DESPEJADO,ControlC3::NINGUNO,999));
   assert(indicadorQ8(ControlC3::ESPERA,ControlC3::NINGUNO,2010)&&!indicadorQ8(ControlC3::ESPERA,ControlC3::NINGUNO,2100));
   int expected[]={0,2,3,4};
   for(int m=1;m<=3;m++){
     unsigned rises=0;bool prev=false;uint32_t period=uint32_t(expected[m])*400+1400;
     for(uint32_t t=0;t<period;t++){bool on=indicadorQ8(ControlC3::FALLO,ControlC3::Motivo(m),t);if(on&&!prev)rises++;prev=on;}
     assert(rises==unsigned(expected[m]));
   }
   scenarios++;}
  std::cout<<"{\"revision\":\"C3-Q8\",\"resultado\":\"superado\",\"historias_logicas\":"<<scenarios
    <<",\"tipo_evidencia\":\"pruebas de software con entradas sinteticas\",\"ensayos_fisicos\":0}\n";
}
