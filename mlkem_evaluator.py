
import time
import serial
from debugProbe import DebugProbe
from ppk2_api.ppk2_api import PPK2_API
import json
import threading
import subprocess
from gpio import GPIO
from powerProfiler import PowerProfiler
import traceback
from compiler import Compiler
from pathlib import Path
from board import Board

class mlkemEvaluator:
    def __init__(self,board:Board,uartPort):
        self.targetBoard = board
        self.resultNum = 0
        
        self.compileFlags = {}
        self.setDefaultCompileFlags()
        self.setupFolders()
        self.compiler = Compiler(self.BUILD_FOLDER)
        self.dp = DebugProbe(uartPort)

    def setDefaultCompileFlags(self):
        if self.targetBoard.ID == "PicoW":
            #Default PICO W Config
            self.compileFlags = {
                'CPU_FREQ_KHZ':125000,
                'BASELINE_MODE':3,
                'POWER_MODE':1,
                'ITERATION_COUNT':1000,
                'BASELINE_AVERAGE_FREQ':250,
                'BASELINE_WAIT_MS':25,
                'OPT_LVL':'O3',
                'DISABLE_CLOCKS':1,
                'ROSC_WAIT_CYCLES':1,
                'BAUD_RATE':self.targetBoard.BAUD_RATE,
                'MLKEM_OP':7 #KEYGEN+ENC+DEC
            }
        if self.targetBoard.ID == "Pico2W":
            #Default PICO2 W Config
            self.compileFlags = {
                'CPU_FREQ_KHZ':125000,
                'BASELINE_MODE':3,
                'POWER_MODE':1,
                'ITERATION_COUNT':1000,
                'BASELINE_AVERAGE_FREQ':250,
                'BASELINE_WAIT_MS':25,
                'OPT_LVL':'O3',
                'DISABLE_CLOCKS':1,
                'TRNG_WAIT_CYCLES':1,
                'BAUD_RATE':self.targetBoard.BAUD_RATE,
                'MLKEM_OP':7 #KEYGEN+ENC+DEC
            }
    def set_CPU_FREQ(self,val):
        if val < 24000:
            print("CPU FREQ TOO LOW")
            return
        self.compileFlags['CPU_FREQ_KHZ'] = val

    def set_POWER_MODE(self,val):
        if val < 0 or val > 2:
            print("INVALID POWER_MODE")
            return
        self.compileFlags['POWER_MODE'] = val

    def set_OPT_LVL(self,val):
        if val not in ['O1','O2','O3']:
            raise ValueError("The selected OPT_LVL is invalid - Got:",val)
        self.compileFlags['OPT_LVL'] = val

    def set_CLOCKS(self,val):
        if val not in [0,1]:
            raise ValueError("The selected DISABLE_CLOCKS value is invalid - Got:",val)
        self.compileFlags['DISABLE_CLOCKS'] = val

    def setupFolders(self):
        print("CURR PATH:",Path.cwd())
        print("Creating Folders")

        targetFolder = Path.cwd() / str(self.targetBoard.ID)
        print(targetFolder)
        if not targetFolder.is_dir():
            raise IsADirectoryError(f"No base folder for target board:{self.targetBoard.ID}")
        
        self.RESULTS_FOLDER = Path.cwd() / self.targetBoard.ID / 'mlkemResults'
        self.RESULTS_FOLDER.mkdir(parents=True, exist_ok=True)

        self.BUILD_FOLDER = Path.cwd() / self.targetBoard.ID / 'build'
        self.BUILD_FOLDER.mkdir(parents=True, exist_ok=True)
       
        self.STATIC_FILE = self.BUILD_FOLDER.parent / "staticCurrent.json"


    def setCompileFlags(self,flags):
        for flag in self.compileFlags:
            if flag in flags:
                self.compileFlags[flag] = flags[flag]
    

    def printResults(self,results):
        ops = ['KeyPair Generation','Encapsulation','Decapsulation']
        print(f"Algorithm:{results['algorithm']}")
        print(f"Iterations:{results['iterations']}")
        for key in results:
            for op in ops:
                if key in op.lower():
                    print(f"{op}:")
                    print(f" --Average Cycles: {round(results[key]['avg_cycles'])}")
                    print(f" --Peak Stack Usage: {results[key]['stackUsage']}")
        print("\n")

    
    def evaluate(self,securityLevel,operation='All'):

        if securityLevel not in [512,768,1024]:
            raise ValueError(f"MLKEM - Evaluate(): Security Level must match 512|768|1024. Got - {securityLevel}")
        if operation not in ['All','gen','enc','dec']:
            raise ValueError(f"MLKEM - Evaluate(): Operation {operation} is not valid.")
        baseName = 'MLKEM' + str(securityLevel)

        firmwareImage = baseName + ".elf" if operation == "All" else baseName + "_" + operation + ".elf"
        firmwareImage = self.BUILD_FOLDER / firmwareImage
        print("firmwareImage is",firmwareImage)
        try:
            self.compiler.checkCompileFlags(self.targetBoard.gpio,self.compileFlags)

            sampler = PowerProfiler(self.compileFlags,voltage_mv=3300)

            if self.compileFlags['BASELINE_MODE'] & 4 and self.compileFlags['POWER_MODE'] != 0:
                if not sampler.getStaticCurrent(self.STATIC_FILE,self.compileFlags['POWER_MODE']):
                    print("SELF STATIC:",self.STATIC_FILE)
                    sampler.calculateStaticCurrent(self.STATIC_FILE,self.targetBoard,self.compileFlags['POWER_MODE'])
            
            #Reset samples to remove old values
            sampler.resetSamples()
            sampler.turnOnBoard()
            #If last flash firmware doesnt match - reflash
            if not (self.targetBoard.checkIsFlashed(firmwareImage)):
                print(str(firmwareImage))
                print("FIRMWARE MISMATCH -> FLASHING BOARD")
                time.sleep(0.5) # Wait for Debug Probe 
                #Flash Board
                self.targetBoard.program(firmwareImage)
                sampler.turnOffBoard()    

            sampler.turnOnBoard()
            sampler.start_sampling()
            iterationCount = self.compileFlags['ITERATION_COUNT']

            print(f"Test Start: Running mlkem{securityLevel} {operation} {iterationCount} times ")
            
            performance_metrics = self.dp.readMetrics(iterationCount,operation,self.targetBoard)    
            sampler.stop_sampling()
            sampler.turnOffBoard()
            energy_metrics = sampler.proccessSamples(self.targetBoard.gpio,iterationCount=iterationCount)

            #Merge energy and performance metrics
            allMetrics = {op: performance_metrics[op] | energy_metrics[op] for op in performance_metrics}

            results = {
                "algorithm": "ML-KEM-" + str(securityLevel),
                "target_board":self.targetBoard.ID,
                **({"operation": operation} if operation != "All" else {}),
                **self.compileFlags,
                **allMetrics
            }
            
            
            resultCount = sum(1 for item in self.RESULTS_FOLDER.iterdir() if item.is_file())

            outputFile = "mlkem" + str(securityLevel)
            if operation != "All":
                outputFile += "_" + operation
            outputFile += "-" + str(resultCount) + ".json"
            outputFile = self.RESULTS_FOLDER / outputFile
            
            if '\\' in str(outputFile):
                outputFile = Path(outputFile).as_posix()
            
            with open(outputFile, "w", encoding="utf-8") as f:
                json.dump(results, f, indent=4)
            
            print("Saved Results to:",str(outputFile))
            return results
                
        except Exception as e:
            print(e)
            print("An Error Occurred")
            traceback.print_exc()
            return







