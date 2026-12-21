#pragma once
#include <stdint.h>
// Stable seed 100, offspring 1730 in generation 96. Untrained state at boot.
constexpr unsigned Policy = 6, Slots = 8, Window = 8, Threshold = 60;
// Composition seed 401, selected from the training objective only.
constexpr uint16_t Tables = 30440;
