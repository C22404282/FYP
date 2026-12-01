#include <stdint.h>
#include <stdio.h>
#include "../mlkem/mlkem_native.h" 
#include "../mlkem/src/kem.h"
#include "pico/rand.h"
#include "pico/stdlib.h"
#include "hardware/structs/systick.h"
#include <inttypes.h>
#include "hardware/rosc.h"
#include "pico/cyw43_arch.h"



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






//PICO-SDK Linker Symbol - Found in .map files
extern uint32_t __StackBottom;
extern uint32_t __StackTop;

#define KNOWN_PATTERN 0xDEADBEEFu

#ifndef ROSC_WAIT_CYCLES
#define ROSC_WAIT_CYCLES 25
#endif

void paint_stack(void) {
    uint32_t *p = &__StackBottom;
    uint32_t *sp;

    //Assembly to copy stack pointer register value into sp variable
    __asm volatile ("mov %0, sp" : "=r" (sp));

    // Paint from the bottom limit up to just below the current stack pointer
    while (p < (sp - 8)) {
        *p++ = KNOWN_PATTERN;
    }
}

size_t max_stack_used(void) {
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


void enable_systick() {
    systick_hw->csr = 0x5;        // Enable SysTick with CPU clock
    systick_hw->rvr = 0x00FFFFFF; // Set wrap-around to max
}


inline uint8_t rosc_get_byte(void) {
    uint8_t byte = 0;
    for (int bit = 0; bit < 8; bit++) {
        byte = (byte << 1) | (rosc_hw->randombit & 1u);
        rosc_hw->count = ROSC_WAIT_CYCLES; //Wait for X (def=25) cycles to allow for jitter
        while (rosc_hw->count != 0) {
            tight_loop_contents();//NOP
        }
    }
    return byte;
}

int randombytes(uint8_t *out, size_t outlen) {
    for (size_t i = 0; i < outlen; i++) {
        out[i] = rosc_get_byte();
    }
    return 0;
}

void main(){
    //sleep_ms(5000);

    cyw43_arch_init();

    cyw43_arch_gpio_put(1, true);
    sleep_ms(3000);
    //cyw43_arch_gpio_put(1, false);


    enable_systick();

    //Setup GPIO PINS
    uint8_t keyPairSignal = KEYGEN_PIN;
    uint8_t encSignal = ENCAP_PIN;
    uint8_t decSignal = DECAP_PIN;
    uint8_t testSignal = 6; //Unused GPIO
    uint8_t baselineSignal = BASELINE_PIN;


    gpio_init(keyPairSignal);
    gpio_set_dir(keyPairSignal, GPIO_OUT);

    gpio_init(encSignal);
    gpio_set_dir(encSignal, GPIO_OUT);

    gpio_init(decSignal);
    gpio_set_dir(decSignal, GPIO_OUT);

    gpio_init(testSignal);
    gpio_set_dir(testSignal, GPIO_OUT);

    gpio_init(baselineSignal);
    gpio_set_dir(baselineSignal, GPIO_OUT);

    //Initialize UART
    uart_init(uart0, 115200);
    gpio_set_function(0, GPIO_FUNC_UART);

    //Define arrays required for the operations.
    //Using static to avoid stack allocation.
    static uint8_t publicKey[MLKEM_PUBLICKEYBYTES(MLK_CONFIG_PARAMETER_SET)];
    static uint8_t secretKey[MLKEM_SECRETKEYBYTES(MLK_CONFIG_PARAMETER_SET)];
    static uint8_t cipherText[MLKEM_CIPHERTEXTBYTES(MLK_CONFIG_PARAMETER_SET)];
    static uint8_t shared_secret_sender[MLKEM_BYTES];
    static uint8_t shared_secret_recv[MLKEM_BYTES];


    //Calculate timer overhead
    uint32_t overhead_start = systick_hw->cvr;
    __asm volatile ("" ::: "memory");
    gpio_put(testSignal, true);
    if(100 == 100);
    gpio_put(testSignal, false); 
    __asm volatile ("" ::: "memory");
    uint32_t overhead_end = systick_hw->cvr;
    uint32_t timer_overhead = (overhead_start - overhead_end) & 0x00FFFFFF;
    

    size_t baseline;
    static char json_buffer[256];

    //gpio_put(baselineSignal, true);
    for(uint16_t i = 0;i < ITERATION_COUNT;i++){

        //-----------------------//
        //    KEY-GENERATION
        //-----------------------//
        paint_stack();
        baseline = max_stack_used();
        uint32_t gen_start = systick_hw->cvr;
        __asm volatile ("" ::: "memory");
        gpio_put(keyPairSignal, true);  // SIGNAL KEYPAIR HIGH
        if (mlk_kem_keypair(publicKey, secretKey, NULL) == 0) {
            gpio_put(keyPairSignal, false);  // SIGNAL KEYPAIR LOW
        }
        else{
            while(true){};
        }
        __asm volatile ("" ::: "memory");
        uint32_t gen_cycles = (gen_start - systick_hw->cvr) & 0x00FFFFFF;
        size_t gen_stack = max_stack_used() - baseline;
        
        //-----------------------//
        //    ENCAPSULATION
        //-----------------------//
        paint_stack();
        baseline = max_stack_used();
        uint32_t enc_start = systick_hw->cvr;
        __asm volatile ("" ::: "memory");
        gpio_put(encSignal, true);  // SIGNAL ENC HIGH
        if (mlk_kem_enc(cipherText, shared_secret_sender, publicKey, NULL) == 0) {
            gpio_put(encSignal, false);  // SIGNAL ENC LOW
        }
        else{
            while(true){};
        }
        __asm volatile ("" ::: "memory");
        uint32_t enc_cycles = (enc_start - systick_hw->cvr) & 0x00FFFFFF;
        size_t enc_stack = max_stack_used() - baseline;


        //-----------------------//
        //    DECAPSULATION
        //-----------------------//
        paint_stack();
        baseline = max_stack_used();
        uint32_t dec_start = systick_hw->cvr;
        __asm volatile ("" ::: "memory");
        gpio_put(decSignal, true);  // SIGNAL DEC HIGH
        if (mlk_kem_dec(shared_secret_recv, cipherText, secretKey, NULL) == 0) {
            gpio_put(decSignal, false);  // SIGNAL DEC LOW
        }
        else{
            while(true){};
        }
        __asm volatile ("" ::: "memory");
        uint32_t dec_cycles = (dec_start - systick_hw->cvr) & 0x00FFFFFF;
        size_t dec_stack = max_stack_used() - baseline;

        if (memcmp(shared_secret_recv, shared_secret_sender, MLKEM_BYTES) != 0) {
           while(true){};
        }

        //SEND RESULTS OVER UART IN JSON FORMAT
        snprintf(json_buffer, sizeof(json_buffer),"{\"gen_cycles\":%lu,\"enc_cycles\":%lu,\"dec_cycles\":%lu,\"overhead\":%lu,\"gen_stack\":%u,\"enc_stack\":%u,\"dec_stack\":%u}\n",
        (unsigned long)gen_cycles,
        (unsigned long)enc_cycles,
        (unsigned long)dec_cycles,
        (unsigned long)timer_overhead,
        (unsigned int)gen_stack,
        (unsigned int)enc_stack,
        (unsigned int)dec_stack);

        uart_puts(uart0, json_buffer);

        if((i % BASELINE_AVERAGE_FREQ) == 0){
            __asm volatile ("" ::: "memory");
            gpio_put(baselineSignal, true);
            //busy_wait_us_32(150000);
            sleep_ms(25);
            gpio_put(baselineSignal, false);
            __asm volatile ("" ::: "memory");
        }
    }
    return;
}

