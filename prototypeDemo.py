from entropyEvaluator import entropyEvaluator
from mlkem_evaluator import mlkemEvaluator
import numpy as np
from boardConfig import BoardConfig
from gpio import GPIO
import subprocess


gpio_config = {
    "0":{
        "operation":"KeyPair Gen",
        "gpio": 15
    },
    "1":{
        "operation":"Encap",
        "gpio": 14
    },
    "2":{
        "operation":"Decap",
        "gpio": 13
    },
    "3":{
        "operation":"baseline",
        "gpio": 12
    }
}

gpio_config = {
    "KeyGen":{
        "lPort":0,
        "gpio": 15
    },
    "Encap":{
        "lPort":1,
        "gpio": 14
    },
    "Decap":{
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


gpio = GPIO(gpio_config)



mlkem_result = r"\\wsl.localhost\Ubuntu\home\seanh\College\FYP\PicoW\mlkemResults"
buildFolder = r"\\wsl.localhost\Ubuntu\home\seanh\College\FYP\PicoW\build"



targetBoard = BoardConfig("PicoW",VOLTAGE*1000,BAUD_RATE,FLASHER,PICO_W_TARGET_CFG,gpio)

mlkem_eval = mlkemEvaluator(targetBoard,PPK2_PORT,UART_PORT,buildFolder,mlkem_result)
results = mlkem_eval.evaluate(512,25,2500,"All")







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

