from entropyEvaluator import entropyEvaluator
from mlkem_evaluator import mlkemEvaluator
import numpy as np
from board import Board
from gpio import GPIO
import subprocess
import time


gpio_config_picoW = {
    "gen":{
        "lPort":0,
        "gpio": 15
    },
    "enc":{
        "lPort":1,
        "gpio": 14
    },
    "dec":{
        "lPort":2,
        "gpio": 13
    },
    "baseline":{
        "lPort":3,
        "gpio": 12
    }
}

gpio_config_pico2W = {
    "gen":{
        "lPort":0,
        "gpio": 15
    },
    "enc":{
        "lPort":1,
        "gpio": 14
    },
    "dec":{
        "lPort":2,
        "gpio": 13
    },
    "baseline":{
        "lPort":3,
        "gpio": 12
    }
}

PPK2_PORT = "COM12"
VOLTAGE = 3.3
UART_PORT = 'COM16'
BAUD_RATE = 115200
FLASHER = "OpenOCD"
PICO_W_TARGET_CFG = "target/rp2040.cfg"
PICO2_W_TARGET_CFG = "target/rp2350.cfg"


mlkem_result = r"\\wsl.localhost\Ubuntu\home\seanh\College\FYP\PicoW\mlkemResults"
buildFolder = r"\\wsl.localhost\Ubuntu\home\seanh\College\FYP\PicoW\build"


compileFlags = {
    'CPU_FREQ_KHZ':125000,
    'BASELINE_MODE':7,
    'POWER_MODE':0,
    'ITERATION_COUNT':100,
    'BASELINE_AVERAGE_FREQ':25,
    'BASELINE_WAIT_MS':25,
    'OPT_LVL':'O3',
    'DISABLE_CLOCKS':1
}

compileFlagsEntropy = {
    'TRNG_WAIT_CYCLES':25
}

picoW = Board("PicoW",int(VOLTAGE*1000),BAUD_RATE,FLASHER,PICO_W_TARGET_CFG,gpio_config_picoW)
pico2W = Board("Pico2W",int(VOLTAGE*1000),BAUD_RATE,FLASHER,PICO2_W_TARGET_CFG,gpio_config_pico2W)

mlkem_eval = mlkemEvaluator(pico2W,UART_PORT)
mlkem_eval.setCompileFlags(compileFlags)
mlkem_eval.evaluate(768,"All")


entropy_eval = entropyEvaluator(pico2W,UART_PORT)
entropy_eval.setCompileFlags(compileFlagsEntropy)
results = entropy_eval.evaluate()

#entropy_eval.compiler.checkCompileFlagsEntropy(entropy_eval.compileFlags)

# start = time.perf_counter()
# results = entropy_eval.runSequentialTest()
# end = time.perf_counter()
# print(f"Elapsed: {end - start:.4f} seconds")

# print(results)

# for sl in [512,768,1024]:
#     for pm in [0,1]:
#         for freq in [96,72,48,24]:
#             for dc in [0,1]:
#                 try:
#                     mlkem_eval.set_POWER_MODE(pm)
#                     mlkem_eval.set_CPU_FREQ(int(freq*1000))
#                     mlkem_eval.set_CLOCKS(dc)
                    
#                     mlkem_eval.set_OPT_LVL('O3')
#                     mlkem_eval.evaluate(sl,"All")
#                     mlkem_eval.set_OPT_LVL('O2')
#                     mlkem_eval.evaluate(sl,"All")
#                     mlkem_eval.set_OPT_LVL('O1')
#                     mlkem_eval.evaluate(sl,"All")

#                 except Exception as e:
#                     print(e)



# for i in range(3):
#     mlkem_eval.evaluate(768,"All")
# for i in range(3):
#     mlkem_eval.evaluate(1024,"All")





# entropy_dataset = r"\\wsl.localhost\Ubuntu\home\seanh\College\FYP\PicoW\entropyDatasets"
# entropy_result = r"\\wsl.localhost\Ubuntu\home\seanh\College\FYP\PicoW\entropyResults"

# nist_path = r"\\wsl.localhost\Ubuntu\home\seanh\College\FYP/SP800-90B_EntropyAssessment/cpp"



# entropy_eval = entropyEvaluator(targetBoard,PPK2_PORT,UART_PORT,buildFolder,entropy_dataset,entropy_result,nist_path)
# results = entropy_eval.evaluate()































# def flash(firmwareImage):
#     #Hardcoded to program PicoW - Will be be extended for other boards
#     subprocess.run([
#         "openocd",
#         "-f", "interface/cmsis-dap.cfg",
#         "-f", f"target/rp2040.cfg",#"",
#         "-c", "adapter speed 5000",
#         "-c", f"program {firmwareImage} verify reset exit"
#     ], check=True,capture_output=True)

# flash(fileElf)


#mlkem_eval.turnOnPico()
#mlkem_eval.dp.programBoard(fileElf)




# mlkem512_avgCycles = {
#     'gen':[],
#     'enc':[],
#     'dec':[]
# }
# mlkem768_avgCycles = {
#     'gen':[],
#     'enc':[],
#     'dec':[]
# }
# mlkem1024_avgCycles = {
#     'gen':[],
#     'enc':[],
#     'dec':[]
# }

# for i in range(10):
#     results = mlkem_eval.evaluate(512,1000,2500,"All")
#     mlkem512_avgCycles['gen'].append(results['gen']['avg_cycles'])
#     mlkem512_avgCycles['enc'].append(results['enc']['avg_cycles'])
#     mlkem512_avgCycles['dec'].append(results['dec']['avg_cycles'])

# for i in range(10):
#     results = mlkem_eval.evaluate(768,1000,2500,"All")
#     mlkem768_avgCycles['gen'].append(results['gen']['avg_cycles'])
#     mlkem768_avgCycles['enc'].append(results['enc']['avg_cycles'])
#     mlkem768_avgCycles['dec'].append(results['dec']['avg_cycles'])

# for i in range(10):
#     results = mlkem_eval.evaluate(1024,1000,2500,"All")
#     mlkem1024_avgCycles['gen'].append(results['gen']['avg_cycles'])
#     mlkem1024_avgCycles['enc'].append(results['enc']['avg_cycles'])
#     mlkem1024_avgCycles['dec'].append(results['dec']['avg_cycles'])

# data = mlkem512_avgCycles['gen']
# mean = np.mean(data)
# std = np.std(data, ddof=0)
# rstd = (std / mean) * 100
# print("MLKEM512_GEN - RSTD:",rstd)

# data = mlkem512_avgCycles['enc']
# mean = np.mean(data)
# std = np.std(data, ddof=0)
# rstd = (std / mean) * 100
# print("MLKEM512_ENC - RSTD:",rstd)

# data = mlkem512_avgCycles['dec']
# mean = np.mean(data)
# std = np.std(data, ddof=0)
# rstd = (std / mean) * 100
# print("MLKEM512_DEC - RSTD:",rstd)

# data = mlkem768_avgCycles['gen']
# mean = np.mean(data)
# std = np.std(data, ddof=0)
# rstd = (std / mean) * 100
# print("MLKEM768_GEN - RSTD:",rstd)

# data = mlkem768_avgCycles['enc']
# mean = np.mean(data)
# std = np.std(data, ddof=0)
# rstd = (std / mean) * 100
# print("MLKEM768_ENC - RSTD:",rstd)

# data = mlkem768_avgCycles['dec']
# mean = np.mean(data)
# std = np.std(data, ddof=0)
# rstd = (std / mean) * 100
# print("MLKEM768_DEC - RSTD:",rstd)

# data = mlkem1024_avgCycles['gen']
# mean = np.mean(data)
# std = np.std(data, ddof=0)
# rstd = (std / mean) * 100
# print("MLKEM1024_GEN - RSTD:",rstd)

# data = mlkem1024_avgCycles['enc']
# mean = np.mean(data)
# std = np.std(data, ddof=0)
# rstd = (std / mean) * 100
# print("MLKEM1024_ENC - RSTD:",rstd)

# data = mlkem1024_avgCycles['dec']
# mean = np.mean(data)
# std = np.std(data, ddof=0)
# rstd = (std / mean) * 100
# print("MLKEM1024_DEC - RSTD:",rstd)



# results = mlkem_eval.evaluate(768,1000,2500,"All")
# print("RESULTS")
# mlkem_eval.printResults(results)


# results = mlkem_eval.evaluate(1024,1000,2500,"All")
# print("RESULTS")
# mlkem_eval.printResults(results)


#entropy_eval = entropyEvaluator(targetBoard,PPK2_PORT,VOLTAGE,UART_PORT,BAUD_RATE,buildFolder,entropy_dataset,entropy_result,nist_path)

#entropy_eval.evaluate()

