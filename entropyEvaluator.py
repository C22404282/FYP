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
import numpy as np



class entropyEvaluator:
    def __init__(self,targetBoard:Board,uart_port):
        self.targetBoard = targetBoard

        self.compileFlags = {}
        self.setDefaultCompileFlags()

        self.dp = DebugProbe(uart_port)

        self.setupFolders()
        self.compiler = Compiler(self.BUILD_FOLDER)

        self.BITS_PER_SAMPLE = targetBoard.BITS_PER_SAMPLE
    
        self.resultNum = 0

    def setCompileFlags(self,flags):
        for flag in self.compileFlags:
            if flag in flags:
                self.compileFlags[flag] = flags[flag]
    
    def setDefaultCompileFlags(self):
        if self.targetBoard.ID == "PicoW":
            #Default PICO W Config
            self.compileFlags = {
                "ROSC_WAIT_CYCLES":25,
                "BAUD_RATE":self.targetBoard.BAUD_RATE
            }
        if self.targetBoard.ID == "Pico2W":
            #Default PICO2 W Config
            self.compileFlags = {
                "TRNG_WAIT_CYCLES":25,
                "BAUD_RATE":self.targetBoard.BAUD_RATE
            }
    

    def setupFolders(self):
        print("CURR PATH:",Path.cwd())
        print("Creating Folders")

        targetFolder = Path.cwd() / self.targetBoard.ID
        if not targetFolder.is_dir():
            raise IsADirectoryError(f"No base folder for target board:{self.targetBoard}")


        self.DATASET_FOLDER = Path.cwd() / self.targetBoard.ID / 'entropyDatasets'
        self.DATASET_FOLDER.mkdir(parents=True, exist_ok=True)

        self.RESULTS_FOLDER = Path.cwd() / self.targetBoard.ID / 'entropyResults'
        self.RESULTS_FOLDER.mkdir(parents=True, exist_ok=True)


        self.BUILD_FOLDER = Path.cwd() / self.targetBoard.ID / 'build'
        self.BUILD_FOLDER.mkdir(parents=True, exist_ok=True)

        self.NIST_PATH = Path.cwd() / 'SP800-90B_EntropyAssessment'/ 'cpp'
        if not self.NIST_PATH.is_dir():
            raise IsADirectoryError(f"Cannot find NIST SP 800-90B:{self.NIST_PATH}")

        self.SEQ_OUTPUT_FILE_ORIG = self.DATASET_FOLDER / f"{self.targetBoard.ID}_seq_dataset_orig.bin"
    
        self.RESTART_OUTPUT_FILE_ORIG = self.DATASET_FOLDER / f"{self.targetBoard.ID}_restart_matrix_orig.bin"


    def runSequentialTest(self):
        print("Running seq test")
        SAMPLE_COUNT = 1000000
        READ_BYTES = int(SAMPLE_COUNT/8)

        sampler = PowerProfiler(self.compileFlags,voltage_mv=self.targetBoard.VOLTAGE_MV)
        print("Sampler set")
        sampler.turnOnBoard()
        print("BOARD On")
        firmware = self.BUILD_FOLDER / "entropy_sequential_test.elf"

        self.targetBoard.program(firmware)
        #once board is flashed - turn it off
        sampler.turnOffBoard()

        failed = 0

        TEST_COMPLETE = False
        print("Starting Sequential Test")
        self.dp.initUART(self.targetBoard,timeout=20)
        while not TEST_COMPLETE:
            try:
                if failed > 10:
                    self.dp.deinitUART()
                    raise RuntimeError("Sequential Entropy Test has failed more than 10 times\n")
                
                
                self.dp.resetInputBuffer()
                sampler.turnOnBoard() #Turn on board to start
                start = time.perf_counter()
                #Try read all the bytes
                success, raw_bytes = self.dp.readBytes(READ_BYTES)
                if not success:
                    sampler.turnOffBoard() #Turn off board to reset
                    failed += 1
                else:
                    TEST_COMPLETE = True
                    end = time.perf_counter()
                    print(f"Sequential Test Took: {end - start:.4f} seconds")
                    #Save the raw bytes
                    with open(self.SEQ_OUTPUT_FILE_ORIG, "wb") as f:
                        f.write(raw_bytes)
                    print("Successfull - Read ",READ_BYTES,"bytes")
                    sampler.turnOffBoard()

            except KeyboardInterrupt:
                self.dp.deinitUART()
                print("\n--EXITING--\n")
                break
            except RuntimeError:
                self.dp.deinitUART()
                break
        self.dp.deinitUART()
        return TEST_COMPLETE

    def runRestartTest(self):


        SAMPLE_SIZE_BITS = 1
        SAMPLES_PER_RESTART = 1000
        SAMPLES_PER_RESTART_BYTES = int(SAMPLES_PER_RESTART*SAMPLE_SIZE_BITS/8)

        sampler = PowerProfiler(self.compileFlags,voltage_mv=self.targetBoard.VOLTAGE_MV)

        firmware = self.BUILD_FOLDER / "entropy_restart_test.elf"

        sampler.turnOnBoard()
        self.targetBoard.program(firmware)

        sampler.turnOffBoard()

        open(self.RESTART_OUTPUT_FILE_ORIG, "wb").close() #Wipe all data first


        print("Starting Restart Test")
        TEST_COMPLETE = False
        self.dp.initUART(self.targetBoard,timeout=3)
        self.dp.resetInputBuffer()
        while not TEST_COMPLETE:
            try:
                failed = 0
                successfull = 0
                restart_buffer = bytearray()
                start = time.perf_counter()
                for count in range(1,1001):
                    READING_SUCCESSFULL = False
                    while(not READING_SUCCESSFULL):
                        #print("Waiting:",self.dp.uart.in_waiting)
                        sampler.turnOnBoard()
                        success, raw_bytes = self.dp.readBytes(SAMPLES_PER_RESTART_BYTES)
                        if not success:
                            sampler.turnOffBoard() #Turn off board to reset
                            #self.dp.resetInputBuffer()
                            failed += 1
                        else:
                            READING_SUCCESSFULL = True
                            restart_buffer.extend(raw_bytes)
                            print(f"\rSample {count} - succesfull",end="",flush=True)
                            successfull += 1
                            if successfull == 1000:
                                TEST_COMPLETE = True
                            sampler.turnOffBoard()
                            #self.dp.resetInputBuffer()
                end = time.perf_counter()
                print()
                print(f"Restart Test Took: {end - start:.4f} seconds")
                

            except KeyboardInterrupt:
                print("\n--EXITING--\n")
                self.dp.deinitUART()
                break
            except Exception as e:
                self.dp.deinitUART()
                print(e)

        with open(self.RESTART_OUTPUT_FILE_ORIG, "wb") as f:
            f.write(restart_buffer)

        self.dp.deinitUART()
        return TEST_COMPLETE
        

    def evaluate(self):    
        
        try:
            print("Start Entropy Evaluation\n")

            print("Check compile Flags")
            #SET COMPILER FLAGS
            self.compiler.checkCompileFlagsEntropy(self.compileFlags)

            print("Start Seq")
            #Start Sequential Test First            
            success = self.runSequentialTest()
            if (success):
                #Start Restart Test            
                success = self.runRestartTest()
                if(success):
                    results = self.runNIST()
                    minEntropy = min(results.values())
                    print("Min Entropy:",minEntropy)
                    return results
                else:
                    raise RuntimeError("Restart Entropy Test Failed")
            else:
                raise RuntimeError("Sequential Entropy Test Failed")
        except Exception as e:
            print(e)
        except KeyboardInterrupt:
            print("Key Interupt")
            return
        return 1

    def expandBinaryFiles(self):
        #Convert every byte into into integer value and append to list
        seq_data = np.fromfile(self.SEQ_OUTPUT_FILE_ORIG, dtype=np.uint8)

        #Convert each integer value back into bits where each bit is an element of an array.
        #and each element of the array is 8 bits. So each bit gets epanded to a byte
        expanded_seq_data = np.unpackbits(seq_data)
        self.SEQ_OUTPUT_FILE_EXP = self.DATASET_FOLDER / f"{self.targetBoard.ID}_seq_dataset_exp.bin"
        expanded_seq_data.tofile(self.SEQ_OUTPUT_FILE_EXP)

        #Repeat the same for the restart matrix
        restart_data = np.fromfile(self.RESTART_OUTPUT_FILE_ORIG, dtype=np.uint8)
        expanded_restart_data = np.unpackbits(restart_data)
        self.RESTART_OUTPUT_FILE_EXP = self.DATASET_FOLDER / f"{self.targetBoard.ID}_restart_matrix_exp.bin"
        expanded_restart_data.tofile(self.RESTART_OUTPUT_FILE_EXP)
    
    def to_wsl_path(self, path_obj):
        s = str(path_obj)
        if s.startswith(r"\\wsl.localhost\Ubuntu"):
            return s.replace(r"\\wsl.localhost\Ubuntu", "").replace("\\", "/")
        p = Path(path_obj).resolve()
        drive = p.drive[0].lower()
        rest = p.as_posix().split(":", 1)[1]
        return f"/mnt/{drive}{rest}"

    def runNIST(self):
        print("Running NIST Tool")

        SEQ_TOOL_PATH = self.to_wsl_path(self.NIST_PATH / "ea_non_iid")
        RESTART_TOOL_PATH = self.to_wsl_path(self.NIST_PATH / "ea_restart")
        
        self.expandBinaryFiles()

        seq_file = self.to_wsl_path(self.SEQ_OUTPUT_FILE_EXP)
        restart_file = self.to_wsl_path(self.RESTART_OUTPUT_FILE_EXP)
        
        try:
            print("Calculating H_I")
            seq_result = subprocess.run(
                ["wsl",SEQ_TOOL_PATH, seq_file, str(self.BITS_PER_SAMPLE)],
                capture_output=True,
                text=True,
                check=True
            )
            seqOutput = seq_result.stdout
            h_i = float(seqOutput[seqOutput.index(":") + 2:])
            print("Entropy_Original =",h_i)

        except subprocess.CalledProcessError as e:
            print("EXIT CODE:", e.returncode)
            print("STDOUT:\n", e.stdout)
            print("STDERR:\n", e.stderr)
        except Exception as e:
            print(e)
            
        try:
            print("Calculating H_min")
            restart_result = subprocess.run(
                ["wsl", RESTART_TOOL_PATH, "-n", restart_file, str(self.BITS_PER_SAMPLE),str(h_i)],
                capture_output=True,
                text=True,
                check=True
            )
            restartOutput = restart_result.stdout
            h_rI = restartOutput.index("H_r:")
            h_cI = restartOutput.index("H_c:")

            #Extract entropy values
            h_r = float(restartOutput[h_rI + 5:h_rI + 13])
            h_c = float(restartOutput[h_cI + 5:h_cI + 13])

            print("H_r =",h_r)
            print("H_c =",h_c)
            print("H_min = ",min(h_i,h_r,h_c))
            results = {
                "H_i":h_i,
                "H_r":h_r,
                "H_c":h_c,
                'WAIT_CYCLES': self.compileFlags['TRNG_WAIT_CYCLES'] if 'TRNG_WAIT_CYCLES' in self.compileFlags else self.compileFlags['ROSC_WAIT_CYCLES']
            }

            resultCount = sum(1 for item in self.RESULTS_FOLDER.iterdir() if item.is_file())
            #Save results to file
            outputFile = self.RESULTS_FOLDER / f"entropyResult{resultCount}.json"
            print(f"Saved results to file {outputFile}")
            with open(outputFile, "w", encoding="utf-8") as f:
                json.dump(results, f, indent=4)
            
            return results
        except subprocess.CalledProcessError as e:
            print("EXIT CODE:", e.returncode)
            if e.returncode == 255:
                h_rI = restartOutput.index("H_r:")
                h_cI = restartOutput.index("H_c:")
    
                #Extract entropy values
                h_r = float(restartOutput[h_rI + 5:h_rI + 13])
                h_c = float(restartOutput[h_cI + 5:h_cI + 13])
                print("RESTART DATASET FAILED")
                print("H_r =",h_r)
                print("H_c =",h_c)
                print("H_min = ",min(h_i,h_r,h_c))
            print("STDOUT:\n", e.stdout)
            print("STDERR:\n", e.stderr)
        except Exception as e:
            print(e)
        







