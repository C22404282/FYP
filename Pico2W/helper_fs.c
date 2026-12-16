#include "../mlkem/mlkem_native.h" 
#include "../mlkem/src/kem.h"
#include <stdint.h>
#include <stdio.h>
#include "pico/stdlib.h"
#include "hardware/structs/systick.h"
#include <inttypes.h>
#include "pico/cyw43_arch.h"
#include "hardware/structs/clocks.h"
#include "helper_fs.h"
#include "hardware/structs/systick.h"
#include "../mlkem/mlkem_native.h"
#include "hardware/clocks.h"





void disable_unused_clocks(void) {
    //printf("Tying to disabled clocks\n");
    uint32_t mask0 =
        CLOCKS_WAKE_EN0_CLK_ADC_BITS            | // ADC
        CLOCKS_WAKE_EN0_CLK_SYS_ADC_BITS        | //
        CLOCKS_WAKE_EN0_CLK_SYS_I2C0_BITS       | // I2C0 & I2C1
        CLOCKS_WAKE_EN0_CLK_SYS_I2C1_BITS       | //
        CLOCKS_WAKE_EN0_CLK_SYS_JTAG_BITS       | // JTAG debugger
        //CLOCKS_WAKE_EN0_CLK_SYS_PLL_USB_BITS    | // USB PLL clock gate
        CLOCKS_WAKE_EN0_CLK_SYS_PWM_BITS        | // PWM
        CLOCKS_WAKE_EN0_CLK_SYS_SHA256_BITS     | // Hardware SHA256
        CLOCKS_WAKE_EN0_CLK_SYS_HSTX_BITS       | // High-Speed TX
        CLOCKS_WAKE_EN0_CLK_HSTX_BITS;            //

    uint32_t mask1 =
        CLOCKS_WAKE_EN1_CLK_PERI_SPI0_BITS      | // SPI0 & SPI1
        CLOCKS_WAKE_EN1_CLK_SYS_SPI0_BITS       | //
        CLOCKS_WAKE_EN1_CLK_PERI_SPI1_BITS      | //
        CLOCKS_WAKE_EN1_CLK_SYS_SPI1_BITS       | //
        CLOCKS_WAKE_EN1_CLK_PERI_UART1_BITS     | // UART1
        CLOCKS_WAKE_EN1_CLK_SYS_UART1_BITS      | //
        CLOCKS_WAKE_EN1_CLK_SYS_USBCTRL_BITS    | // USB Controller
        CLOCKS_WAKE_EN1_CLK_USB_BITS            | //
        CLOCKS_WAKE_EN1_CLK_SYS_TBMAN_BITS;       // Testbench Manager
        //CLOCKS_WAKE_EN1_CLK_SYS_TRNG_BITS;        // Hardware TRNG

    clocks_hw->wake_en0  &= ~mask0;
    //printf("MASK0 set\n");
    clocks_hw->wake_en1  &= ~mask1;
    //printf("MASK1 set\n");
    clocks_hw->sleep_en0 &= ~mask0;
    clocks_hw->sleep_en1 &= ~mask1;
}



inline void configure_trng(){
    //Set cycles between samples
    trng_hw->sample_cnt1 = TRNG_WAIT_CYCLES;
    trng_hw->trng_debug_control = 0x7 << 1;
    trng_hw->rnd_source_enable = 1; 
}

inline void trng_getBlock(uint8_t out[24]) {
    //printf("TRNG_getBlock Start\n");
    while ((trng_hw->rng_isr & 0x1) == 0); //WAIT TILL READY
    //printf("READY\n");
    //READ 192-bits (24 Bytes) at a time
    for (int block = 0; block < 6; block++) {
        uint32_t word = trng_hw->ehr_data[block];
        out[block * 4 + 0] = (uint8_t)(word & 0xFF);
        out[block * 4 + 1] = (uint8_t)((word >> 8) & 0xFF);
        out[block * 4 + 2] = (uint8_t)((word >> 16) & 0xFF);
        out[block * 4 + 3] = (uint8_t)((word >> 24) & 0xFF);
    }
    //RESET READY STATE
    trng_hw->rng_icr = 0x1;
}

void configureGPIO(){

    //Setup GPIO PINS
    #if (MLKEM_OP & 1)
        gpio_init(keyPairSignal);
        gpio_set_dir(keyPairSignal, GPIO_OUT);
    #endif

    #if (MLKEM_OP & 2)
        gpio_init(encSignal);
        gpio_set_dir(encSignal, GPIO_OUT);
    #endif

    #if (MLKEM_OP & 4)
        gpio_init(decSignal);
        gpio_set_dir(decSignal, GPIO_OUT);
    #endif
    
    gpio_init(testSignal);
    gpio_set_dir(testSignal, GPIO_OUT);

    gpio_init(baselineSignal);
    gpio_set_dir(baselineSignal, GPIO_OUT);

}



void setTestParams(){
    //printf("Setting Params\n");
    //SET CPU FREQ
    #if (CPU_FREQ_KHZ != 125000)
        if(set_sys_clock_khz(CPU_FREQ_KHZ,true)){
        }
        else{
            //IF CPU FREQ NOT SET -> LOOP and signal baseline over and over
            while(true){
                gpio_put(baselineSignal, true);
                sleep_ms(10);
                gpio_put(baselineSignal, false);
            }
        }
    #endif
    //printf("Set CPU Freq\n");
    //Set mode to PMW
    #if (POWER_MODE == 1)
        if (cyw43_arch_init()) {
            while(true){
                gpio_put(baselineSignal, true);
                sleep_ms(10);
                gpio_put(baselineSignal, false);
            }
        }
        cyw43_arch_gpio_put(1, true);
    #endif
    //printf("Set POWER_MODEm Setting CLOCKS = %d\n",DISABLE_CLOCKS);
    #if (DISABLE_CLOCKS == 1)
        //printf("Calling disable clocks\n");
        disable_unused_clocks();
    #endif
    //printf("DISABLED CLOCKS\n");
}




int randombytes(uint8_t *out, size_t outlen) {
    size_t num_blocks = outlen / 24;
    size_t remBytes   = outlen % 24;

    for (size_t i = 0; i < num_blocks; i++) {
        trng_getBlock(&out[i * 24]);
    }
    if (remBytes > 0) {
        uint8_t tmp_bytes[24];
        trng_getBlock(tmp_bytes);
        memcpy(&out[num_blocks * 24], tmp_bytes, remBytes);
    }
    return 0;
}



void checkBaseline(uint8_t baselineSignal,uint16_t i){
    #if !(BASELINE_MODE & 8)
        if((i % BASELINE_AVERAGE_FREQ) == 0){
            //SLEEP MODE
            #if (BASELINE_MODE & 1)
                gpio_put(baselineSignal, true);
                sleep_ms(BASELINE_WAIT_MS);
                gpio_put(baselineSignal, false);
            #endif

            //IF 2 BASELINES -> SWITCH SIGNAL
            #if (BASELINE_MODE & 3)
                gpio_set_mask(BASELINE_SWITCH);    
                sleep_ms(1);      
                gpio_clr_mask(BASELINE_SWITCH);
            #endif

            //ACTIVE MODE
            #if (BASELINE_MODE & 2)
                gpio_put(baselineSignal, true);
                busy_wait_us_32(BASELINE_WAIT_MS*1000); //1000x - uS->mS
                gpio_put(baselineSignal, false);
            #endif
        }
    #endif
}



void enable_systick() {
    systick_hw->csr = 0x5;        // Enable SysTick with CPU clock
    systick_hw->rvr = 0x00FFFFFF; // Set wrap-around to max
}
void keyGeneration(uint8_t keyPairSignal,uint8_t *publicKey,uint8_t *secretKey){
    if (mlk_kem_keypair(publicKey, secretKey, NULL) == 0) {
        return;
    }
    else{
        while(true){};
    }
}

void encapsulation(uint8_t encSignal, uint8_t *cipherText, uint8_t *shared_secret_sender,uint8_t *publicKey){
    if (mlk_kem_enc(cipherText, shared_secret_sender, publicKey, NULL) == 0) {
        return;
    }
    else{
        while(true){};
    }
}


