#include <stdint.h>
#include <stdio.h>
#include "pico/stdlib.h"
#include "mlkem.h"
#include "pico/cyw43_arch.h"
#include "hardware/clocks.h"



void disable_unused_clocks(void) {
    // Core memory, bus, GPIO, and ROSC clocks
    clocks_hw->wake_en0 &= ~(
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
        CLOCKS_WAKE_EN0_CLK_SYS_SPI1_BITS
    );

    clocks_hw->wake_en1 &= ~(
        CLOCKS_WAKE_EN1_CLK_PERI_UART1_BITS  | // UART1
        CLOCKS_WAKE_EN1_CLK_SYS_UART1_BITS   |
        CLOCKS_WAKE_EN1_CLK_SYS_USBCTRL_BITS | // USB Controller
        CLOCKS_WAKE_EN1_CLK_USB_USBCTRL_BITS |
        CLOCKS_WAKE_EN1_CLK_SYS_TBMAN_BITS     // Testbench Manager
    );

    clocks_hw->sleep_en0 &= ~(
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
        CLOCKS_WAKE_EN0_CLK_SYS_SPI1_BITS
    );

    clocks_hw->sleep_en1 &= ~(
        CLOCKS_WAKE_EN1_CLK_PERI_UART1_BITS  | // UART1
        CLOCKS_WAKE_EN1_CLK_SYS_UART1_BITS   |
        CLOCKS_WAKE_EN1_CLK_SYS_USBCTRL_BITS | // USB Controller
        CLOCKS_WAKE_EN1_CLK_USB_USBCTRL_BITS |
        CLOCKS_WAKE_EN1_CLK_SYS_TBMAN_BITS     // Testbench Manager
    );
}


void main(){
    
    disable_unused_clocks();
    //Setup GPIO PINS
    uint8_t changeSignal = KEYGEN_PIN;


    gpio_init(changeSignal);
    gpio_set_dir(changeSignal, GPIO_OUT);


    static char json_buffer[256];

    cyw43_arch_init();
    cyw43_arch_gpio_put(1, true);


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

