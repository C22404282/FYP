#include "helper_fs.h"
#include "hardware/regs/clocks.h"
#include "hardware/structs/clocks.h"
#include "pico/stdlib.h"
#include <stdio.h>
#include "hardware/clocks.h"

#ifndef POWER_MODE
#define POWER_MODE 1
#endif


#ifndef KEYGEN_PIN
#define KEYGEN_PIN 15
#endif

void disable_unused_clocks(void) {
    uint32_t mask0 =
        CLOCKS_WAKE_EN0_CLK_ADC_BITS            | // ADC
        CLOCKS_WAKE_EN0_CLK_SYS_ADC_BITS        | //
        CLOCKS_WAKE_EN0_CLK_SYS_I2C0_BITS       | // I2C0 & I2C1
        CLOCKS_WAKE_EN0_CLK_SYS_I2C1_BITS       | //
        CLOCKS_WAKE_EN0_CLK_SYS_JTAG_BITS       | // JTAG debugger
        // CLOCKS_WAKE_EN0_CLK_SYS_PIO1_BITS    | // Leave PIO1 enabled if used by CYW43
        CLOCKS_WAKE_EN0_CLK_SYS_PIO2_BITS       | // PIO2
        CLOCKS_WAKE_EN0_CLK_SYS_PLL_USB_BITS    | // USB PLL clock gate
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
        CLOCKS_WAKE_EN1_CLK_SYS_TBMAN_BITS      | // Testbench Manager
        CLOCKS_WAKE_EN1_CLK_SYS_TRNG_BITS;        // Hardware TRNG

    clocks_hw->wake_en0  &= ~mask0;
    clocks_hw->wake_en1  &= ~mask1;
    clocks_hw->sleep_en0 &= ~mask0;
    clocks_hw->sleep_en1 &= ~mask1;
}


void main(){

    //disable_unused_clocks();
    //Setup GPIO PINS
    uint8_t changeSignal = KEYGEN_PIN;

    gpio_init(changeSignal);
    gpio_set_dir(changeSignal, GPIO_OUT);

    //Set mode to PMW
    #if (POWER_MODE == 1)
        if (cyw43_arch_init()) {
            while(true){
                gpio_put(changeSignal, true);
                sleep_ms(10);
                gpio_put(changeSignal, false);
            }
        }
        cyw43_arch_gpio_put(1, true);
    #endif

    static char json_buffer[256];

    gpio_put(changeSignal, true);
    set_sys_clock_khz(125000,true);
    sleep_ms(10);
    gpio_put(changeSignal, false);

    sleep_ms(100); //Runs at current frequency

    gpio_put(changeSignal, true);
    set_sys_clock_khz(120000,true);
    sleep_ms(10);
    gpio_put(changeSignal, false);

    sleep_ms(100); //Runs at current frequency

    gpio_put(changeSignal, true);
    set_sys_clock_khz(96000,true);
    sleep_ms(10);
    gpio_put(changeSignal, false);

    sleep_ms(100); //Runs at current frequency

    gpio_put(changeSignal, true);
    set_sys_clock_khz(72000,true);
    sleep_ms(10);
    gpio_put(changeSignal, false);

    sleep_ms(100); //Runs at current frequency

    gpio_put(changeSignal, true);
    set_sys_clock_khz(48000,true);
    sleep_ms(10);
    gpio_put(changeSignal, false);

    sleep_ms(100); //Runs at current frequency

    gpio_put(changeSignal, true);
    set_sys_clock_khz(24000,true);
    sleep_ms(10);
    gpio_put(changeSignal, false);
    sleep_ms(100); //Runs at current frequency

    gpio_put(changeSignal, true);

    return;
}

