#include <stdint.h>
#include <stdio.h>
#include "../mlkem/mlkem_native.h" 
#include "../mlkem/src/kem.h"
#include "pico/rand.h"
#include "pico/stdlib.h"
#include "hardware/structs/systick.h"
#include <inttypes.h>
#include "hardware/rosc.h"


#ifndef ITERATION_COUNT
#define ITERATION_COUNT 100
#endif

#ifndef BASELINE_AVERAGE_FREQ
#define BASELINE_AVERAGE_FREQ 250
#endif


//PICO-SDK Linker Symbol - Found in .map files
extern uint32_t __StackBottom;
extern uint32_t __StackTop;

#define KNOWN_PATTERN 0xDEADBEEFu


#ifndef ROSC_WAIT_CYCLES
#define ROSC_WAIT_CYCLES 25
#endif

uint32_t randCount = 0;

void enable_systick() {
    systick_hw->csr = 0x5;        // Enable SysTick with CPU clock
    systick_hw->rvr = 0x00FFFFFF; 
}

inline uint8_t rosc_get_byte(void) {
    randCount++;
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

    enable_systick();

    uint8_t testSignal = 6; //Unused GPIO

    gpio_init(testSignal);
    gpio_set_dir(testSignal, GPIO_OUT);


    //Initialize UART
    uart_init(uart0, 115200);
    gpio_set_function(0, GPIO_FUNC_UART);


    static uint8_t publicKey[MLKEM_PUBLICKEYBYTES(MLK_CONFIG_PARAMETER_SET)];
    static uint8_t secretKey[MLKEM_SECRETKEYBYTES(MLK_CONFIG_PARAMETER_SET)];
    static uint8_t cipherText[MLKEM_CIPHERTEXTBYTES(MLK_CONFIG_PARAMETER_SET)];
    static uint8_t shared_secret_sender[MLKEM_BYTES];

    //Calculate timer overhead
    uint32_t empty_start = systick_hw->cvr;
    __asm volatile ("" ::: "memory");
    gpio_put(testSignal, true);
    if(100 == 100);
    gpio_put(testSignal, false);
    __asm volatile ("" ::: "memory");
    uint32_t empty_end = systick_hw->cvr;
    uint32_t timer_overhead = (empty_start - empty_end) & 0x00FFFFFF;
    

    mlk_kem_keypair(publicKey, secretKey, NULL);
    uint32_t randCountBaseline = randCount;
    static char json_buffer[256];

    for(uint16_t i = 0;i < ITERATION_COUNT;i++){
        randCount = 0;
        uint32_t enc_start = systick_hw->cvr;
        __asm volatile ("" ::: "memory");
        if (mlk_kem_enc(cipherText, shared_secret_sender, publicKey, NULL) == 0) {
        }
        else{
            while(true){};
        }
        __asm volatile ("" ::: "memory");
        uint32_t enc_cycles = (enc_start - systick_hw->cvr) & 0x00FFFFFF;
        uint32_t randCountFinal = randCount;
        
        //SEND RESULTS OVER UART IN JSON FORMAT
        snprintf(json_buffer, sizeof(json_buffer),"{\"enc_cycles\":%lu,\"overhead\":%lu,\"randCount\":%u}\n",
        (unsigned long)enc_cycles,
        (unsigned long)timer_overhead,
        (unsigned int)randCountFinal);

        uart_puts(uart0, json_buffer);
    }
    return;
}

