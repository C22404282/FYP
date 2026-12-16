#pragma once

#ifndef ITERATION_COUNT
#define ITERATION_COUNT 1000
#endif

#ifndef BASELINE_AVERAGE_FREQ
#define BASELINE_AVERAGE_FREQ 250
#endif


#ifndef KEYGEN_PIN
#define KEYGEN_PIN 13
#endif

#ifndef ENCAP_PIN
#define ENCAP_PIN 12
#endif

#ifndef DECAP_PIN
#define DECAP_PIN 14
#endif

#ifndef BASELINE_PIN
#define BASELINE_PIN 15
#endif

#ifndef BASELINE_SWITCH
#define BASELINE_SWITCH ((1u << KEYGEN_PIN) | (1u << BASELINE_PIN))
#endif


#ifndef DISABLE_CLOCKS
#define DISABLE_CLOCKS 0 
#endif

#ifndef POWER_MODE
#define POWER_MODE 0 
#endif

//125MHz default 
#ifndef CPU_FREQ_KHZ
#define CPU_FREQ_KHZ 125000
#endif

#ifndef BASELINE_MODE
#define BASELINE_MODE 0 
#endif

#ifndef BASELINE_WAIT_MS
#define BASELINE_WAIT_MS 15
#endif

#define KNOWN_PATTERN 0xDEADBEEFu

#ifndef ROSC_WAIT_CYCLES
#define ROSC_WAIT_CYCLES 25
#endif

#ifndef CHANGE_PIN
#define CHANGE_PIN KEYGEN_PIN
#endif