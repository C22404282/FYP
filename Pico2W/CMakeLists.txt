cmake_minimum_required(VERSION 3.13)

set(CMAKE_C_STANDARD 11)
set(CMAKE_CXX_STANDARD 17)

set(PICO_SDK_PATH "/home/seanh/College/FYP/pico-sdk")
set(PICO_BOARD pico2_w CACHE STRING "Board type")

include(pico_sdk_import.cmake)

if (PICO_SDK_VERSION_STRING VERSION_LESS "2.0.0")
  message(FATAL_ERROR "Raspberry Pi Pico SDK version 2.0.0 (or later) required for Pico 2 W. Your version is ${PICO_SDK_VERSION_STRING}")
endif()

project(pico2W C CXX ASM)

# Initialise the Raspberry Pi Pico SDK
pico_sdk_init()

file(GLOB MLKEM_SOURCES 
    # "../mlkem/src/*.c"
    # "../mlkem/src/fips202/*.c"
    "${CMAKE_CURRENT_LIST_DIR}/../mlkem/mlkem_native.c"
)


add_executable(entropy_restart_test entropy_restart_test.c)
add_executable(entropy_sequential_test entropy_sequential_test.c)
add_executable(staticCurrent staticCurrent.c)

set(ALL_TARGETS entropy_restart_test entropy_sequential_test staticCurrent)

if(DEFINED POWER_MODE)
    target_compile_definitions(staticCurrent PRIVATE
        POWER_MODE=${POWER_MODE}
    )
endif()


set(MLKEM_LEVELS 512 768 1024)
set(MLKEM_OPS all gen enc dec)

foreach(LEVEL ${MLKEM_LEVELS})
    foreach(OP ${MLKEM_OPS})


        if(OP STREQUAL "all")
            set(TARGET_NAME "MLKEM${LEVEL}")
            set(OP_MASK 7)
        elseif(OP STREQUAL "gen")
            set(TARGET_NAME "MLKEM${LEVEL}_${OP}")
            set(OP_MASK 1)
        elseif(OP STREQUAL "enc")
            set(TARGET_NAME "MLKEM${LEVEL}_${OP}")
            set(OP_MASK 2)
        elseif(OP STREQUAL "dec")
            set(TARGET_NAME "MLKEM${LEVEL}_${OP}")
            set(OP_MASK 4)
        endif()

        add_executable(${TARGET_NAME} mlkem.c helper_fs.c ${MLKEM_SOURCES})

        #Set mlkem security level and stack size to 32KB 
        target_compile_definitions(${TARGET_NAME} PRIVATE 
            MLK_CONFIG_PARAMETER_SET=${LEVEL} 
            MLKEM_OP=${OP_MASK}
            PICO_STACK_SIZE=0x8000 
        )


        if(DEFINED ITERATION_COUNT)
            target_compile_definitions(${TARGET_NAME} PRIVATE
                ITERATION_COUNT=${ITERATION_COUNT}
            )
        endif()
        if(DEFINED BASELINE_AVERAGE_FREQ)
            target_compile_definitions(${TARGET_NAME} PRIVATE
                BASELINE_AVERAGE_FREQ=${BASELINE_AVERAGE_FREQ}
            )
        endif()

        if(DEFINED KEYGEN_PIN)
            target_compile_definitions(${TARGET_NAME} PRIVATE
                KEYGEN_PIN=${KEYGEN_PIN}
            )
        endif()

        if(DEFINED ENCAP_PIN)
            target_compile_definitions(${TARGET_NAME} PRIVATE
                ENCAP_PIN=${ENCAP_PIN}
            )
        endif()

        if(DEFINED DECAP_PIN)
            target_compile_definitions(${TARGET_NAME} PRIVATE
                DECAP_PIN=${DECAP_PIN}
            )
        endif()

        if(DEFINED BASELINE_PIN)
            target_compile_definitions(${TARGET_NAME} PRIVATE
                BASELINE_PIN=${BASELINE_PIN}
            )
        endif()

        if(DEFINED BASELINE_MODE)
            target_compile_definitions(${TARGET_NAME} PRIVATE
                BASELINE_MODE=${BASELINE_MODE}
            )
        endif()

        if(DEFINED CPU_FREQ_KHZ)
            target_compile_definitions(${TARGET_NAME} PRIVATE
                CPU_FREQ_KHZ=${CPU_FREQ_KHZ}
            )
        endif()

        if(DEFINED POWER_MODE)
            target_compile_definitions(${TARGET_NAME} PRIVATE
                POWER_MODE=${POWER_MODE}
            )
        endif()

        if(DEFINED BASELINE_WAIT_MS)
            target_compile_definitions(${TARGET_NAME} PRIVATE
                BASELINE_WAIT_MS=${BASELINE_WAIT_MS}
            )
        endif()

        if(DEFINED CHANGE_PIN)
            target_compile_definitions(${TARGET_NAME} PRIVATE
                CHANGE_PIN=${CHANGE_PIN}
            )
        endif()
        
        if(DEFINED DISABLE_CLOCKS)
            target_compile_definitions(${TARGET_NAME} PRIVATE
                DISABLE_CLOCKS=${DISABLE_CLOCKS}
            )
        endif()

        if(DEFINED BAUD_RATE)
            target_compile_definitions(${TARGET_NAME} PRIVATE
                BAUD_RATE=${BAUD_RATE}
            )
        endif()

        if(DEFINED OPT_LVL)
            target_compile_options(${TARGET_NAME} PRIVATE "-${OPT_LVL}")
        endif()
        

        #Use custom linker where stack_dummy lives in RAM
        pico_add_linker_script_override_path(${TARGET_NAME} ${CMAKE_CURRENT_LIST_DIR})
        #pico_set_binary_type(${TARGET_NAME} copy_to_ram)
        list(APPEND ALL_TARGETS ${TARGET_NAME})
    endforeach()
endforeach()


foreach(TARGET_NAME ${ALL_TARGETS})
    if(DEFINED TRNG_WAIT_CYCLES)
        target_compile_definitions(entropy_restart_test PRIVATE
            TRNG_WAIT_CYCLES=${TRNG_WAIT_CYCLES}
        )
        target_compile_definitions(entropy_sequential_test PRIVATE
            TRNG_WAIT_CYCLES=${TRNG_WAIT_CYCLES}
        )
    endif()
    
    if(DEFINED BAUD_RATE)
        target_compile_definitions(${TARGET_NAME} PRIVATE
            BAUD_RATE=${BAUD_RATE}
        )
    endif()

    pico_set_program_name(${TARGET_NAME} "${TARGET_NAME}")
    pico_set_program_version(${TARGET_NAME} "0.1")

    pico_enable_stdio_usb(${TARGET_NAME} 1)
    pico_enable_stdio_uart(${TARGET_NAME} 1)

    target_link_libraries(${TARGET_NAME}
        pico_stdlib 
        pico_cyw43_arch_none
        hardware_clocks
    )

    target_include_directories(${TARGET_NAME} PRIVATE
        ${CMAKE_CURRENT_LIST_DIR}
        ${CMAKE_CURRENT_LIST_DIR}/../mlkem
        ${CMAKE_CURRENT_LIST_DIR}/../mlkem/src
        ${CMAKE_CURRENT_LIST_DIR}/../mlkem/src/fips202
        ${CMAKE_CURRENT_LIST_DIR}/../mlkem/src/native
    )
    pico_add_extra_outputs(${TARGET_NAME})

    
endforeach()

#Unset to remove from next builds
#unset(ITERATION_COUNT CACHE)
#unset(BASELINE_AVERAGE_FREQ CACHE)

