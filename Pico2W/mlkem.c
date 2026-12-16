#include "../mlkem/mlkem_native.h"
#include "helper_fs.h"
#include "pico/stdlib.h"
#include <stdio.h>

#include <string.h>

static char json_buffer[256];


void main(){
    // stdio_init_all();

    // // Optional: pause until you open the serial monitor in Windows so you don't miss early prints
    // while (!stdio_usb_connected()) {
    //     sleep_ms(100);
    // }

    // printf("BAUD_RATE=%d\nCPU_FREQ=%d\n",BAUD_RATE,CPU_FREQ_KHZ);

    enable_systick();
    //printf("Enabled Systick\n");
    configureGPIO();
    //printf("GPIO Configured\n");


    //printf("UART Setup\n");

    setTestParams();
    //printf("Set Test Config\n");

    //Initialize UART
    uart_init(uart0, BAUD_RATE);
    gpio_set_function(0, GPIO_FUNC_UART);

    configure_trng();
    //printf("Configuring TRNG\n");
    //Define arrays required for the operations.
    //Using static to avoid stack allocation.
    static uint8_t publicKey[MLKEM_PUBLICKEYBYTES(MLK_CONFIG_PARAMETER_SET)];
    static uint8_t secretKey[MLKEM_SECRETKEYBYTES(MLK_CONFIG_PARAMETER_SET)];
    static uint8_t cipherText[MLKEM_CIPHERTEXTBYTES(MLK_CONFIG_PARAMETER_SET)];
    static uint8_t shared_secret_sender[MLKEM_BYTES];
    static uint8_t shared_secret_recv[MLKEM_BYTES];
    

    sleep_ms(2000);//Wait to allow Python to start
    //Calculate timer overhead
    uint32_t overhead_start = systick_hw->cvr;
    __asm volatile ("" ::: "memory");
    gpio_put(testSignal, true);
    if(100 == 100);
    gpio_put(testSignal, false); 
    __asm volatile ("" ::: "memory");
    uint32_t overhead_end = systick_hw->cvr;
    uint32_t timer_overhead = (overhead_start - overhead_end) & 0x00FFFFFF;

    //printf("Measured Timer Overhead: %d\n",timer_overhead);

    static char json_buffer[256];

    //printf("Trying to run Pre-quesitions\n");
    #if !(MLKEM_OP & 7)
        #if (MLKEM_OP & 2)

            keyGeneration(keyPairSignal,publicKey,secretKey);
            //printf("KenGen - PRE\n");
        #endif
        #if (MLKEM_OP & 4)
            keyGeneration(keyPairSignal,publicKey,secretKey);
            //printf("KenGen - PRE\n");
            encapsulation(encSignal,cipherText,shared_secret_sender,publicKey);
            //printf("Encap - PRE\n");
        #endif
    #endif
    //printf("Pre-questions done - Start MLKEM\n");
    for(uint16_t i = 1;i < ITERATION_COUNT+1;i++){
        int ops = 0;
        int jsonPos = 0;
        jsonPos += snprintf(json_buffer + jsonPos, sizeof(json_buffer) - jsonPos, "{");
        #if (MLKEM_OP & 1)
            size_t gen_stack;
            uint32_t gen_cycles;
            ops++;
            //printf("KEYGEN TIMED\n");
            keyGeneration_timed(keyPairSignal,publicKey,secretKey,&gen_cycles,&gen_stack);
            jsonPos += snprintf(json_buffer + jsonPos, sizeof(json_buffer) - jsonPos,
            "\"gen_cycles\":%lu,\"gen_stack\":%u,",
            (unsigned long)gen_cycles, (unsigned int)gen_stack);
        #endif

        #if (MLKEM_OP & 2)
            size_t enc_stack;
            uint32_t enc_cycles;
            //printf("ENCAP TIMED\n");
            encapsulation_timed(encSignal,cipherText,shared_secret_sender,publicKey,&enc_cycles,&enc_stack);
            ops++;
            
            jsonPos += snprintf(json_buffer + jsonPos, sizeof(json_buffer) - jsonPos,
            "\"enc_cycles\":%lu,\"enc_stack\":%u,",
            (unsigned long)enc_cycles, (unsigned int)enc_stack);
        #endif

        #if (MLKEM_OP & 4)
            size_t dec_stack;
            uint32_t dec_cycles;
            //printf("DECAP TIMED\n");
            decapsulation_timed(decSignal,cipherText,shared_secret_recv,secretKey,&dec_cycles,&dec_stack);
            ops++;
            jsonPos += snprintf(json_buffer + jsonPos, sizeof(json_buffer) - jsonPos,
            "\"dec_cycles\":%lu,\"dec_stack\":%u,",
            (unsigned long)dec_cycles, (unsigned int)dec_stack);
        #endif
        if(ops == 3){
            //printf("RUN SUCCESS - %d",i);
        }
        else{
            //printf("Failed - %d,OPS=%d",i,ops);
        }
        jsonPos += snprintf(json_buffer + jsonPos, sizeof(json_buffer) - jsonPos,
        "\"overhead\":%lu,\"iteration\":%u}\n",
        (unsigned long)timer_overhead,
        (unsigned int)i);

        #if ((MLKEM_OP & 2) && (MLKEM_OP & 4))
            if (memcmp(shared_secret_recv, shared_secret_sender, MLKEM_BYTES) != 0) {
                while(true){
                    gpio_put(baselineSignal, true);
                    sleep_ms(10);
                    gpio_put(baselineSignal, false);
                };
            }
        #endif

        uart_puts(uart0, json_buffer);
        checkBaseline(baselineSignal,i);
    }
    return;
}

