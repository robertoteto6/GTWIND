#include <Arduino.h>
#include "driver/gpio.h"
#include "driver/ledc.h"
#include "esp_task_wdt.h"
#include "hal/gpio_ll.h"
#include "soc/gpio_struct.h"
#include "control.h"
#include "boton.h"
#include "alimentacion.h"
#include "perfil.h"
#include "coordinador.h"
#include "latido.h"

#if !CONFIG_IDF_TARGET_ESP32S3
#error "GTWIND C3-Q5 requires an ESP32-S3"
#endif

using namespace PinesC3;
CoordinadorQ5 coordinador;
LatidoQ5 latido;
volatile bool eventoGrove=false,eventoPG=false;

BotonC3 boton;
volatile CapturaAlimentacionC3 captura;
volatile uint32_t pulsos=0;
portMUX_TYPE salidaMux=portMUX_INITIALIZER_UNLOCKED;

// All ISR/main access to the latch, counter and energising writes shares this
// cross-core lock. No Arduino, logging or LEDC API is called in an ISR.
void ARDUINO_ISR_ATTR cambioPG(void*) {
  portENTER_CRITICAL_ISR(&salidaMux);
  bool pg=gpio_ll_get_level(&GPIO,POWER_GOOD)!=0;
  captura.observar(pg);
  if (!pg) eventoPG=true;
  if (!pg || captura.fallo()) {
    gpio_ll_set_level(&GPIO,GROVE_REQUEST,0);
    gpio_ll_set_level(&GPIO,FAN_ENABLE,0);
    gpio_ll_set_level(&GPIO,MIST,0);
    gpio_ll_set_level(&GPIO,LIGHT,0);
  }
  portEXIT_CRITICAL_ISR(&salidaMux);
}
void ARDUINO_ISR_ATTR falloGrove(void*) {
  portENTER_CRITICAL_ISR(&salidaMux);
  eventoGrove=true;
  gpio_ll_set_level(&GPIO,GROVE_REQUEST,0);
  gpio_ll_set_level(&GPIO,MIST,0);
  portEXIT_CRITICAL_ISR(&salidaMux);
}
void ARDUINO_ISR_ATTR giro(void*) {
  portENTER_CRITICAL_ISR(&salidaMux);
  pulsos=pulsos+1;
  portEXIT_CRITICAL_ISR(&salidaMux);
}

void salidaVentilador(uint8_t porcentaje) {
  // The external transistor inverts: GPIO HIGH requests stopped fan PWM.
  // Explicit endpoints avoid the LEDC maximum-duty overflow corner case.
  if (porcentaje==0 || porcentaje==100) {
    ESP_ERROR_CHECK(ledc_stop(LEDC_LOW_SPEED_MODE,LEDC_CHANNEL_0,porcentaje==0));
  } else {
    uint32_t duty=((1u<<PWM_BITS)*(100-porcentaje))/100;
    ESP_ERROR_CHECK(ledc_set_duty(LEDC_LOW_SPEED_MODE,LEDC_CHANNEL_0,duty));
    ESP_ERROR_CHECK(ledc_update_duty(LEDC_LOW_SPEED_MODE,LEDC_CHANNEL_0));
  }
}

void setup() {
  // Preload the request latch low before making GPIO9 an output.
  gpio_set_level(gpio_num_t(GROVE_REQUEST),0);
  gpio_config_t cfg={};
  cfg.pin_bit_mask=(1ULL<<MIST)|(1ULL<<LIGHT)|(1ULL<<FAN_ENABLE)|(1ULL<<FAN)|(1ULL<<GROVE_REQUEST);
  cfg.mode=GPIO_MODE_OUTPUT;
  ESP_ERROR_CHECK(gpio_config(&cfg));
  gpio_set_level(gpio_num_t(GROVE_REQUEST),0);
  gpio_set_level(gpio_num_t(MIST),0);
  gpio_set_level(gpio_num_t(LIGHT),0);
  gpio_set_level(gpio_num_t(FAN_ENABLE),0);
  gpio_set_level(gpio_num_t(FAN),1);
  cfg.pin_bit_mask=(1ULL<<TACH)|(1ULL<<POWER_GOOD)|(1ULL<<GROVE_FAULT_N);
  cfg.mode=GPIO_MODE_INPUT;
  ESP_ERROR_CHECK(gpio_config(&cfg));
  cfg.pin_bit_mask=1ULL<<BUTTON;cfg.pull_up_en=GPIO_PULLUP_ENABLE;
  ESP_ERROR_CHECK(gpio_config(&cfg));
  boton.iniciar(gpio_get_level(gpio_num_t(BUTTON))==0,millis());
  ledc_timer_config_t timer={};
  timer.speed_mode=LEDC_LOW_SPEED_MODE;
  timer.duty_resolution=ledc_timer_bit_t(PWM_BITS);
  timer.timer_num=LEDC_TIMER_0;timer.freq_hz=PWM_HZ;timer.clk_cfg=LEDC_USE_APB_CLK;
  ESP_ERROR_CHECK(ledc_timer_config(&timer));
  ledc_channel_config_t channel={};
  channel.gpio_num=FAN;channel.speed_mode=LEDC_LOW_SPEED_MODE;
  channel.channel=LEDC_CHANNEL_0;channel.timer_sel=LEDC_TIMER_0;
  ESP_ERROR_CHECK(ledc_channel_config(&channel));salidaVentilador(0);
  // Arduino attachInterrupt performs pin alias translation; gpio ISRs below
  // use native GPIO numbers, independent of board numbering preferences.
  esp_err_t service=gpio_install_isr_service(ESP_INTR_FLAG_IRAM);
  if (service!=ESP_OK && service!=ESP_ERR_INVALID_STATE) ESP_ERROR_CHECK(service);
  ESP_ERROR_CHECK(gpio_set_intr_type(gpio_num_t(POWER_GOOD),GPIO_INTR_ANYEDGE));
  ESP_ERROR_CHECK(gpio_isr_handler_add(gpio_num_t(POWER_GOOD),cambioPG,nullptr));
  ESP_ERROR_CHECK(gpio_set_intr_type(gpio_num_t(TACH),GPIO_INTR_NEGEDGE));
  ESP_ERROR_CHECK(gpio_isr_handler_add(gpio_num_t(TACH),giro,nullptr));
  ESP_ERROR_CHECK(gpio_set_intr_type(gpio_num_t(GROVE_FAULT_N),GPIO_INTR_NEGEDGE));
  ESP_ERROR_CHECK(gpio_isr_handler_add(gpio_num_t(GROVE_FAULT_N),falloGrove,nullptr));
  esp_task_wdt_config_t watchdog={};watchdog.timeout_ms=1000;watchdog.trigger_panic=true;
  esp_err_t wd=esp_task_wdt_init(&watchdog);
  if (wd==ESP_ERR_INVALID_STATE) ESP_ERROR_CHECK(esp_task_wdt_reconfigure(&watchdog));
  else ESP_ERROR_CHECK(wd);
  ESP_ERROR_CHECK(esp_task_wdt_add(nullptr));
  analogReadResolution(12);
  if (AjustesQ5::HABILITAR_WDI) {
    // No falling edge at initialization. WDI requires a new, unimplemented link.
    gpio_set_level(gpio_num_t(WDI),1);
    cfg={};cfg.pin_bit_mask=1ULL<<WDI;cfg.mode=GPIO_MODE_OUTPUT;
    ESP_ERROR_CHECK(gpio_config(&cfg));
  }
  latido.iniciar(millis());
  // Radio stacks are never started; no sleep, Wi-Fi or Bluetooth control path.
}

void loop() {
  uint32_t n;bool pg,fault_n,event,pgEvent;
  portENTER_CRITICAL(&salidaMux);
  n=pulsos;pg=gpio_ll_get_level(&GPIO,POWER_GOOD)!=0;
  captura.observar(pg);
  fault_n=gpio_ll_get_level(&GPIO,GROVE_FAULT_N)!=0;
  event=eventoGrove;eventoGrove=false;pgEvent=eventoPG;eventoPG=false;
  portEXIT_CRITICAL(&salidaMux);
  uint32_t ahora=millis();
  bool pulsacion=boton.actualizar(gpio_get_level(gpio_num_t(BUTTON))==0,ahora);
  CoordinadorQ5::Entradas entradas;
  entradas.pg=pg;entradas.fault_n=fault_n;entradas.evento_pg=pgEvent;
  entradas.evento_grove=event;entradas.pulsacion=pulsacion;entradas.pulsos=n;
  entradas.latido_correcto=latido.observar(ahora);
  coordinador.actualizar(ahora,entradas);
  uint8_t ajuste=20+(uint32_t(analogRead(SPEED))*60)/4095;
  salidaVentilador(coordinador.ventilador(ahora,ajuste));
  portENTER_CRITICAL(&salidaMux);
  bool actual=gpio_ll_get_level(&GPIO,POWER_GOOD)!=0;
  if (coordinador.ventilacion()) captura.armar(actual);
  else {
    captura.desarmar();
    if (coordinador.control.estado==ControlC3::ESPERA) captura.reconocer(actual);
  }
  bool faultActual=gpio_ll_get_level(&GPIO,GROVE_FAULT_N)!=0;
  bool sano=latido.observar(millis());
  bool permitir=coordinador.ventilacion() && captura.permitir(actual) && sano && faultActual && !eventoGrove && !eventoPG;
  gpio_ll_set_level(&GPIO,LIGHT,permitir && coordinador.control.luz());
  gpio_ll_set_level(&GPIO,FAN_ENABLE,permitir);
  gpio_ll_set_level(&GPIO,GROVE_REQUEST,permisoFinalQ5(coordinador.solicitar(),permitir,actual,faultActual,eventoGrove||eventoPG,sano));
  gpio_ll_set_level(&GPIO,MIST,0);
  portEXIT_CRITICAL(&salidaMux);
  ESP_ERROR_CHECK(esp_task_wdt_reset());
  // No heartbeat until supervision, locked output writes and task-WDT feed succeed.
  portENTER_CRITICAL(&salidaMux);
  bool completo=latido.completar(millis());
  if (!completo) {
    gpio_ll_set_level(&GPIO,GROVE_REQUEST,0);gpio_ll_set_level(&GPIO,FAN_ENABLE,0);
    gpio_ll_set_level(&GPIO,LIGHT,0);gpio_ll_set_level(&GPIO,MIST,0);
  } else if (AjustesQ5::HABILITAR_WDI) gpio_ll_set_level(&GPIO,WDI,latido.alto());
  portEXIT_CRITICAL(&salidaMux);
  delay(1);
}
