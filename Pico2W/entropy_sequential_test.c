#include <stdio.h>
#include "pico/stdlib.h"
#include "hardware/structs/trng.h"
#include <string.h>
#include "hardware/clocks.h"
#include "hardware/uart.h"


#ifndef TRNG_WAIT_CYCLES
#define TRNG_WAIT_CYCLES 25
#endif

#ifndef BAUD_RATE
#define BAUD_RATE 115200
#endif


static inline void configure_trng(){
    //Set cycles between samples
    trng_hw->sample_cnt1 = TRNG_WAIT_CYCLES;
    trng_hw->trng_debug_control = 0x7 << 1;
    trng_hw->rnd_source_enable = 1; 
}

static inline void trng_get_bytes_24(uint8_t out[24]) {
    while ((trng_hw->rng_isr & 0x1) == 0);
    //READ 192-bits (24 Bytes) at a time
    for (int block = 0; block < 6; block++) {
        uint32_t word = trng_hw->ehr_data[block];
        out[block * 4 + 0] = (uint8_t)(word & 0xFF);
        out[block * 4 + 1] = (uint8_t)((word >> 8) & 0xFF);
        out[block * 4 + 2] = (uint8_t)((word >> 16) & 0xFF);
        out[block * 4 + 3] = (uint8_t)((word >> 24) & 0xFF);
    }
    trng_hw->rng_icr = 0x1;
}

int randombytes(uint8_t *out, size_t outlen) {
    size_t num_blocks = outlen / 24;
    size_t remBytes   = outlen % 24;

    for (size_t i = 0; i < num_blocks; i++) {
        trng_get_bytes_24(&out[i * 24]);
    }
    if (remBytes > 0) {
        uint8_t tmp_bytes[24];
        trng_get_bytes_24(tmp_bytes);
        memcpy(&out[num_blocks * 24], tmp_bytes, remBytes);
    }

    return 0;
}


int main(){
    //Allow UART to start reading
    configure_trng();

    //Initialize UART
    uart_init(uart0, BAUD_RATE);
    gpio_set_function(0, GPIO_FUNC_UART);


    uint8_t randomBytes[127];
    
    randomBytes[0] = 0xAB;
    randomBytes[1] = 0xAB;
    
    //Send 125 bytes 1000 times
    for(uint16_t i = 0;i < 1000;i++){
        randombytes(&randomBytes[2],125);
        uart_write_blocking(uart0, randomBytes, 127);
        uart_tx_wait_blocking(uart0);
    }
    return 0;
}