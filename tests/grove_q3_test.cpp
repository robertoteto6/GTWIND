#include <cassert>
#include <iostream>
#include "../firmware/gtwind_c3_q3/supervisor_grove.h"
int main() {
  assert(!AjustesGroveQ3::HABILITAR_BANCO_SECO);
  SupervisorGroveQ3 s;
  unsigned nuevo,t,l,b,pg,f,seco,boton,evento,reset;
  for (unsigned n=0;n<32;++n) {
    bool v=permisoFinalGrove(n&1,n&2,n&4,n&8,n&16);
    assert(v==bool((n&1)&&(n&2)&&(n&4)&&!(n&8)&&(n&16)));
    assert(!permisoFinalGrove(n&1,n&2,n&4,n&8));
  }
  while (std::cin>>nuevo>>t>>l>>b>>pg>>f>>seco>>boton>>evento>>reset) {
    if (nuevo) s=SupervisorGroveQ3();
    SupervisorGroveQ3::Entradas i;
    i.logica=l;i.buck=b;i.pg=pg;i.fault_n=f;i.banco_seco=seco;
    i.boton=boton;i.evento=evento;i.reset=reset;
    s.actualizar(t,i);
    assert(!s.senalGrove());
    std::cout<<int(s.estado)<<' '<<s.solicitar()<<'\n';
  }
}
