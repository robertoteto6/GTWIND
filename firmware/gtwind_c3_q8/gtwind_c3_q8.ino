#include <Arduino.h>
#include "driver/gpio.h"
#include "driver/ledc.h"
#include "esp_task_wdt.h"
#include "control.h"
#include "boton.h"
#include "alimentacion.h"
#include "modular.h"
#include "perfil.h"

#if !CONFIG_IDF_TARGET_ESP32S3
#error "GTWIND C3-Q8 requires an ESP32-S3"
#endif

using namespace PinesC3;
ControlC3 control;
BotonC3 boton;
VentanaBusQ8 bus;
CapturaAlimentacionC3 captura;
volatile uint32_t pulsos=0;
portMUX_TYPE pulsosMux=portMUX_INITIALIZER_UNLOCKED;

// The only ISR counts tach edges. The bus is sampled in loop(), so no output is
// written from an interrupt and the latch is only touched by the main task.
void ARDUINO_ISR_ATTR giro(void*) {
  portENTER_CRITICAL_ISR(&pulsosMux);
  pulsos=pulsos+1;
  portEXIT_CRITICAL_ISR(&pulsosMux);
}

void salidaVentilador(uint8_t porcentaje) {
  // Explicit endpoints avoid the LEDC maximum-duty overflow corner case and
  // leave the pin low while the fan relay is open.
  if (porcentaje==0 || porcentaje==100) {
    ESP_ERROR_CHECK(ledc_stop(LEDC_LOW_SPEED_MODE,LEDC_CHANNEL_0,porcentaje==100));
  } else {
    ESP_ERROR_CHECK(ledc_set_duty(LEDC_LOW_SPEED_MODE,LEDC_CHANNEL_0,dutyVentiladorQ8(porcentaje,PWM_BITS)));
    ESP_ERROR_CHECK(ledc_update_duty(LEDC_LOW_SPEED_MODE,LEDC_CHANNEL_0));
  }
}

void setup() {
  // Relay inputs are active high: every command starts low and stays low on reset.
  gpio_config_t cfg={};
  cfg.pin_bit_mask=(1ULL<<MIST)|(1ULL<<LIGHT)|(1ULL<<FAN_ENABLE)|(1ULL<<FAN)|(1ULL<<STATUS_LED);
  cfg.mode=GPIO_MODE_OUTPUT;
  ESP_ERROR_CHECK(gpio_config(&cfg));
  gpio_set_level(gpio_num_t(MIST),0);
  gpio_set_level(gpio_num_t(LIGHT),0);
  gpio_set_level(gpio_num_t(FAN_ENABLE),0);
  gpio_set_level(gpio_num_t(FAN),0);
  gpio_set_level(gpio_num_t(STATUS_LED),0);
  // Button to GND and open-collector tach: both rely on the internal pull-up to 3.3 V.
  cfg.pin_bit_mask=(1ULL<<TACH)|(1ULL<<BUTTON);
  cfg.mode=GPIO_MODE_INPUT;cfg.pull_up_en=GPIO_PULLUP_ENABLE;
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
  // Arduino attachInterrupt performs pin alias translation; the gpio ISR below
  // uses native GPIO numbers, independent of board numbering preferences.
  esp_err_t service=gpio_install_isr_service(ESP_INTR_FLAG_IRAM);
  if (service!=ESP_OK && service!=ESP_ERR_INVALID_STATE) ESP_ERROR_CHECK(service);
  ESP_ERROR_CHECK(gpio_set_intr_type(gpio_num_t(TACH),GPIO_INTR_NEGEDGE));
  ESP_ERROR_CHECK(gpio_isr_handler_add(gpio_num_t(TACH),giro,nullptr));
  esp_task_wdt_config_t watchdog={};watchdog.timeout_ms=1000;watchdog.trigger_panic=true;
  esp_err_t wd=esp_task_wdt_init(&watchdog);
  if (wd==ESP_ERR_INVALID_STATE) ESP_ERROR_CHECK(esp_task_wdt_reconfigure(&watchdog));
  else ESP_ERROR_CHECK(wd);
  ESP_ERROR_CHECK(esp_task_wdt_add(nullptr));
  analogReadResolution(12);
  // Radio stacks are never started; no sleep, Wi-Fi or Bluetooth control path.
}

void loop() {
  uint32_t n;
  portENTER_CRITICAL(&pulsosMux);
  n=pulsos;
  portEXIT_CRITICAL(&pulsosMux);
  bool pg=bus.actualizar(analogReadMilliVolts(BUS_SENSE));
  captura.observar(pg);
  uint32_t ahora=millis();
  control.actualizar(ahora,boton.actualizar(gpio_get_level(gpio_num_t(BUTTON))==0,ahora),n,pg,captura.fallo());
  uint8_t ajuste=20+(uint32_t(analogRead(SPEED))*60)/4095;
  salidaVentilador(control.ventilador(ahora,ajuste));
  if (control.activo()) captura.armar(pg);
  else {
    captura.desarmar();
    if (control.estado==ControlC3::ESPERA) captura.reconocer(pg);
  }
  bool permitir=control.activo() && captura.permitir(pg);
  gpio_set_level(gpio_num_t(LIGHT),permitir && control.luz());
  gpio_set_level(gpio_num_t(FAN_ENABLE),permitir);
  gpio_set_level(gpio_num_t(MIST),permitir && control.atomizador());
  gpio_set_level(gpio_num_t(STATUS_LED),indicadorQ8(control.estado,control.motivo,ahora));
  ESP_ERROR_CHECK(esp_task_wdt_reset());
  delay(1);
}
