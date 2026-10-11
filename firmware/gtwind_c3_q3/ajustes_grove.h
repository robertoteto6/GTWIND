#pragma once
#include <stdint.h>
namespace AjustesGroveQ3 {
constexpr bool HABILITAR_BANCO_SECO = false;
constexpr uint32_t estabilidad_ms = 100;
constexpr uint32_t en_bajo_rearme_ms = 20;
constexpr uint32_t confirmacion_fault_alto_ms = 20;
constexpr uint32_t espera_rearme_max_ms = 500;
constexpr uint32_t observacion_arranque_ms = 50;
constexpr uint32_t ciclo_seco_max_ms = 1000;
}
