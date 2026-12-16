#pragma once
#include "../mlkem/mlkem_native.h"
#include <stdint.h> 
#include <stddef.h>
#include "hardware/structs/trng.h"
#include "hardware/structs/systick.h"
#include "pico/stdlib.h"
#include "../mlkem/src/kem.h"
#include "hardware/clocks.h"


#ifndef HELPER_FS_H
#define HELPER_FS_H
#endif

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

#ifndef TRNG_WAIT_CYCLES
#define TRNG_WAIT_CYCLES 25
#endif

#ifndef CHANGE_PIN
#define CHANGE_PIN KEYGEN_PIN
#endif

#ifndef BAUD_RATE
#define BAUD_RATE 115200
#endif

#ifndef MLKEM_OP
#define MLKEM_OP 7
#endif

//PICO-SDK Linker Symbol - Found in .map files
extern uint32_t __StackBottom;
extern uint32_t __StackTop;


static const uint8_t keyPairSignal  = KEYGEN_PIN;
static const uint8_t encSignal      = ENCAP_PIN;
static const uint8_t decSignal      = DECAP_PIN;
static const uint8_t baselineSignal = BASELINE_PIN;
static const uint8_t testSignal     = 6;


void disable_unused_clocks(void);

void configure_trng(void);

void trng_getBlock(uint8_t out[24]);

void configureGPIO(void);

void setTestParams(void);

int randombytes(uint8_t *out, size_t outlen);

void checkBaseline(uint8_t baselineSignal,uint16_t i);

static inline __attribute__((always_inline)) void paint_stack(void){
    uint32_t *p = &__StackBottom;
    uint32_t *sp;

    //Assembly to copy stack pointer register value into sp variable
    __asm volatile ("mov %0, sp" : "=r" (sp));

    // Paint from the bottom limit up to just below the current stack pointer
    while (p < (sp - 8)) {
        *p++ = KNOWN_PATTERN;
    }
}

static inline __attribute__((always_inline)) size_t max_stack_used(void){
    //Start from bottom
    uint32_t *stack = &__StackBottom;
    //Word = 32 bits (4-bytes)
    size_t total_words = 0x8000 / sizeof(uint32_t); // 8,192 words (32 KB)
    size_t unused_words = 0;

    // Count number of unused words from bottom to top using the known pattern
    while (unused_words < total_words && stack[unused_words] == KNOWN_PATTERN) {
        unused_words++;
    }
    size_t total_words_used = total_words - unused_words;

    //Multiply by 4 to convert to bytes
    return total_words_used * sizeof(uint32_t);
}

void enable_systick(void);





void keyGeneration(uint8_t keyPairSignal,uint8_t *publicKey,uint8_t *secretKey);
void encapsulation(uint8_t encSignal, uint8_t *cipherText, uint8_t *shared_secret_sender,uint8_t *publicKey);
void decapsulation(uint8_t decSignal, uint8_t *cipherText, uint8_t *shared_secret_recv, uint8_t *secretKey);





void static inline keyGeneration_timed(uint8_t keyPairSignal,uint8_t *publicKey,uint8_t *secretKey, uint32_t *cycles, size_t *stack){
    paint_stack();
    size_t baseline = max_stack_used();
    uint32_t start = systick_hw->cvr;
    __asm volatile ("" ::: "memory");
    gpio_put(keyPairSignal, true);  // SIGNAL KEYPAIR HIGH
    if (mlk_kem_keypair(publicKey, secretKey, NULL) == 0) {
        gpio_put(keyPairSignal, false);  // SIGNAL KEYPAIR LOW
    }
    else{
        while(true){};
    }
    __asm volatile ("" ::: "memory");
    *cycles = (start - systick_hw->cvr) & 0x00FFFFFF;
    *stack = max_stack_used() - baseline + 32;
}

void static inline encapsulation_timed(uint8_t encSignal, uint8_t *cipherText, uint8_t *shared_secret_sender,uint8_t *publicKey, uint32_t *cycles, size_t *stack){
    paint_stack();
    size_t baseline = max_stack_used();
    uint32_t start = systick_hw->cvr;
    __asm volatile ("" ::: "memory");
    gpio_put(encSignal, true);  // SIGNAL ENC HIGH
    if (mlk_kem_enc(cipherText, shared_secret_sender, publicKey, NULL) == 0) {
        gpio_put(encSignal, false);  // SIGNAL ENC LOW
    }
    else{
        while(true){};
    }
    __asm volatile ("" ::: "memory");
    *cycles = (start - systick_hw->cvr) & 0x00FFFFFF;
    *stack = max_stack_used() - baseline + 32;

}

void static inline decapsulation_timed(uint8_t decSignal, uint8_t *cipherText, uint8_t *shared_secret_recv, uint8_t *secretKey, uint32_t *cycles, size_t *stack){
    //-----------------------//
    //    DECAPSULATION
    //-----------------------//

    paint_stack();
    size_t baseline = max_stack_used();
    uint32_t start = systick_hw->cvr;
    __asm volatile ("" ::: "memory");
    gpio_put(decSignal, true);  // SIGNAL DEC HIGH
    if (mlk_kem_dec(shared_secret_recv, cipherText, secretKey, NULL) == 0) {
        gpio_put(decSignal, false);  // SIGNAL DEC LOW
    }
    else{
        while(true){};
    }
    __asm volatile ("" ::: "memory");
    *cycles = (start - systick_hw->cvr) & 0x00FFFFFF;
    *stack = max_stack_used() - baseline + 32;
}