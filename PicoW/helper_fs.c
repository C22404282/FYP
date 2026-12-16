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



void configure_rosc() {

    //Set to medium range first - Uses 6 of 8 stages
    rosc_write(&rosc_hw->ctrl, 
        (ROSC_CTRL_ENABLE_VALUE_ENABLE << ROSC_CTRL_ENABLE_LSB) | 
        ROSC_CTRL_FREQ_RANGE_VALUE_MEDIUM);

    //Set to high range next - Uses stages 4 to 7
    rosc_write(&rosc_hw->ctrl, 
    ROSC_CTRL_FREQ_RANGE_VALUE_HIGH);
    
    rosc_write(&rosc_hw->freqb,
    (0x9696 << 16) |   // Password
    (0x7 << 0) |  //Set stage 4 to quadruple strength
    (0x7 << 4) |  //Set stage 5 to quadruple strength
    (0x7 << 8) |  //Set stage 6 to quadruple strength
    (0x7 << 12)   //Set stage 7 to quadruple strength
    );  

    //Wait until ROSC stabilizes
    while (!(rosc_hw->status & ROSC_STATUS_STABLE_BITS)) {
        tight_loop_contents(); //NOP
    }
}


void disable_unused_clocks(void) {

    uint32_t mask0 =
        CLOCKS_WAKE_EN0_CLK_ADC_ADC_BITS     | // ADC
        CLOCKS_WAKE_EN0_CLK_SYS_ADC_BITS     |
        CLOCKS_WAKE_EN0_CLK_SYS_I2C0_BITS    | // I2C0 & I2C1
        CLOCKS_WAKE_EN0_CLK_SYS_I2C1_BITS    |
        CLOCKS_WAKE_EN0_CLK_SYS_JTAG_BITS    | // JTAG debugger
        //CLOCKS_WAKE_EN0_CLK_SYS_PIO1_BITS    | // PIO1
        CLOCKS_WAKE_EN0_CLK_SYS_PLL_USB_BITS | // USB PLL clock gate
        CLOCKS_WAKE_EN0_CLK_SYS_PWM_BITS     | // PWM
        CLOCKS_WAKE_EN0_CLK_RTC_RTC_BITS     | // Real-Time Clock
        CLOCKS_WAKE_EN0_CLK_SYS_RTC_BITS     |
        CLOCKS_WAKE_EN0_CLK_PERI_SPI0_BITS   | // SPI0 & SPI1
        CLOCKS_WAKE_EN0_CLK_SYS_SPI0_BITS    |
        CLOCKS_WAKE_EN0_CLK_PERI_SPI1_BITS   |
        CLOCKS_WAKE_EN0_CLK_SYS_SPI1_BITS;
    uint32_t mask1 =
        CLOCKS_WAKE_EN1_CLK_PERI_UART1_BITS  | // UART1
        CLOCKS_WAKE_EN1_CLK_SYS_UART1_BITS   |
        CLOCKS_WAKE_EN1_CLK_SYS_USBCTRL_BITS | // USB Controller
        CLOCKS_WAKE_EN1_CLK_USB_USBCTRL_BITS |
        CLOCKS_WAKE_EN1_CLK_SYS_TBMAN_BITS;     // Testbench Manager


    // Core memory, bus, GPIO, and ROSC clocks
    clocks_hw->wake_en0 &= ~mask0;

    clocks_hw->wake_en1 &= ~mask1;

    clocks_hw->sleep_en0 &= ~mask0;

    clocks_hw->sleep_en1 &= ~mask1;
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

inline int randombytes(uint8_t *out, size_t outlen) {
    for (size_t i = 0; i < outlen; i++) {
        out[i] = rosc_get_byte();
    }
    return 0;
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

    #if (DISABLE_CLOCKS == 1)
        disable_unused_clocks();
    #endif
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