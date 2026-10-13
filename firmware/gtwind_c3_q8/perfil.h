#pragma once
#include <stdint.h>

// These are ESP32 GPIO numbers, not header positions or Arduino aliases.
// Nano builds MUST select PinNumbers=byGPIONumber.
#if defined(ARDUINO_NANO_ESP32) && !defined(BOARD_USES_HW_GPIO_NUMBERS)
#error "Select PinNumbers=byGPIONumber for the Nano ESP32 profile"
#endif
namespace PinesC3 {
#if defined(ARDUINO_NANO_ESP32)
constexpr const char* PROFILE="Nano ESP32 ABX00083 sobre adaptador de bornas";
#else
constexpr const char* PROFILE="ESP32-S3 N16R8 banco, carrier desconocido";
#endif
// Same positions as C3-E1 for every signal both revisions share. GPIO17 (PG) is
// not used: no supervisor exists here, BUS_SENSE reads the 12 V divider instead.
constexpr uint8_t BUTTON=5, MIST=6, LIGHT=7, FAN_ENABLE=8;
constexpr uint8_t TACH=10, FAN=18, SPEED=1, BUS_SENSE=2, STATUS_LED=48;
constexpr uint32_t PWM_HZ=25000;
constexpr uint8_t PWM_BITS=10;
}
