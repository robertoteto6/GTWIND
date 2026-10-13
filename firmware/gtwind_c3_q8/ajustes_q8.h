#pragma once
#include <stdint.h>

// Trial settings contrasted with data/electronica-modular-q8.json on every run.
// Nominal divider of the generic 0-25 V module (30k/7.5k); nothing here is measured.
namespace AjustesQ8 {
constexpr uint32_t DIVISOR_MILESIMAS = 5000;
constexpr uint32_t BUS_MIN_MV = 9500, BUS_MAX_MV = 14500;
constexpr uint8_t MUESTRAS_FALLO = 3;
constexpr uint16_t MUESTRAS_VALIDO = 100;
}
