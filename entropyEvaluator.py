



import time
import serial
from debugDriver import DebugPort
from ppk2_api.ppk2_api import PPK2_API
import subprocess
import numpy as np
import json


class entropyEvaluator:
    def __init__(self,targetBoard,ppk2_port,uart_port,buildFolder,entropyDatasetFolder,resultsFolder,NIST_PATH):
        self.targetBoard = targetBoard
        self.PPK2_PORT = ppk2_port
        self.UART_PORT = uart_port
        self.ENTROPYFOLDER = entropyDatasetFolder
        self.BUILD_FOLDER = buildFolder
        self.RESULT_FOLDER = resultsFolder
        
        self.NIST_PATH = NIST_PATH
        self.BITS_PER_SAMPLE = targetBoard.BITS_PER_SAMPLE
        self.SEQ_OUTPUT_FILE_ORIG = self.ENTROPYFOLDER + "/" + self.targetBoard.boardID + "_seq_dataset_orig.bin"
        self.SEQ_OUTPUT_FILE_ORIG = self.SEQ_OUTPUT_FILE_ORIG.replace("\\", "/")
        self.RESTART_OUTPUT_FILE_ORIG = self.ENTROPYFOLDER + "/" + self.targetBoard.boardID + "_restart_matrix_orig.bin"
        self.RESTART_OUTPUT_FILE_ORIG = self.RESTART_OUTPUT_FILE_ORIG.replace("\\", "/")
        self.flasher = targetBoard.flasher
        self.VOLTAGE = targetBoard.voltage/1000
        self.BAUD_RATE = targetBoard.baud_rate
        self.dp = DebugPort(self.flasher)
        self.resultNum = 0



    def ppk2_init(self,PPK2_PORT):
        self.ppk2 = PPK2_API(PPK2_PORT) 
        self.clearPPK2_buffer()
        self.ppk2.get_modifiers() #Calibrates Device
        self.ppk2.use_source_meter()
        self.ppk2.set_source_voltage(int(self.VOLTAGE * 1000)) #Set voltage

    
    def turnOnPico(self):
        self.ppk2.toggle_DUT_power("ON")
        time.sleep(0.05)

    def turnOffPico(self):
        self.ppk2.toggle_DUT_power("OFF")
        time.sleep(0.05)

    def clearPPK2_buffer(self):
        #Clear any bits left in buffer
        self.ppk2.stop_measuring()
        while True:
            self.ppk2.ser.reset_input_buffer()
            time.sleep(0.1)
            if self.ppk2.ser.in_waiting == 0:
                break
            self.ppk2.ser.read(self.ppk2.ser.in_waiting)

    def uart_init(self,timeout=5):
        self.uart = serial.Serial(self.UART_PORT, self.BAUD_RATE, timeout=timeout)

    def cleanPath(self, path_str):
        clean = path_str.replace("\\", "/")
        prefix = "//wsl.localhost/Ubuntu"
        if clean.startswith(prefix):
            return clean[len(prefix):]
        return clean

    def runSequentialTest(self):
        SAMPLE_COUNT = 1000000
        READ_BYTES = int(SAMPLE_COUNT/8)

        self.turnOnPico()

        elf_path = self.BUILD_FOLDER + "/entropy_sequential_test.elf"
        elf_path = elf_path.replace("\\", "/")

        print(elf_path)    

        self.dp.programBoard(elf_path)
        #once board is flashed - turn it off
        self.turnOffPico()
        self.uart.reset_input_buffer()
        #Increase timeout as many bits need to be read at once
        self.uart.timeout = 20

        #self.uart.read(1) #To catch uart initialization
        failed = 0
        TEST_COMPLETE = False
        print("Starting Sequential Test")
        while not TEST_COMPLETE:
            try:
                if failed > 10:
                    raise RuntimeError("Sequential Entropy Test has failed more than 10 times\n")
                
                self.turnOnPico() #Turn on pico to start
                #Try read all the bytes
                raw_bytes = self.uart.read(READ_BYTES)
                
                if len(raw_bytes) != READ_BYTES:
                    print(f"READING FAILED !!!\nGot {len(raw_bytes)} bytes\n----Restarting Pico----\n")
                    self.turnOffPico() #Turn off pico to reset
                    failed += 1
                    
                else:
                    TEST_COMPLETE = True
                    #Save the raw bytes
                    with open(self.SEQ_OUTPUT_FILE_ORIG, "wb") as f:
                        f.write(raw_bytes)
                    print("Successfull - Read ",READ_BYTES,"bytes")
                    self.turnOffPico()

            except KeyboardInterrupt:
                print("\n--EXITING--\n")
                break
            except RuntimeError:
                break
        return TEST_COMPLETE

    def runRestartTest(self):
        SAMPLE_SIZE_BITS = 1
        SAMPLES_PER_RESTART = 1000
        SAMPLES_PER_RESTART_BYTES = int(SAMPLES_PER_RESTART*SAMPLE_SIZE_BITS/8)

        elf_path = self.BUILD_FOLDER + "/entropy_restart_test.elf"
        elf_path = elf_path.replace("\\", "/")

        self.turnOnPico()
        self.dp.programBoard(elf_path)
        self.turnOffPico()


        open(self.RESTART_OUTPUT_FILE_ORIG, "wb").close() #Wipe all data first

        print("Starting Restart Test")
        TEST_COMPLETE = False
        while not TEST_COMPLETE:
            try:
                failed = 0
                successfull = 0
                for count in range(1,1001):
                    READING_SUCCESSFULL = False
                    while(not READING_SUCCESSFULL):
                        self.uart.reset_input_buffer()
                        self.turnOnPico()
                        raw_bytes = self.uart.read(SAMPLES_PER_RESTART_BYTES)
                        
                        if len(raw_bytes) != SAMPLES_PER_RESTART_BYTES:
                            #print(f"READING {count} FAILED !!!\nGot {len(raw_bytes)} bytes\n----Restarting Pico----\n")
                            failed += 1
                            self.turnOffPico()
                            #time.sleep(0.05)
                        else:
                            READING_SUCCESSFULL = True
                            with open(self.RESTART_OUTPUT_FILE_ORIG, "ab") as f:
                                f.write(raw_bytes)

                            print(f"Sample {count} - succesfull")
                            successfull += 1
                            if successfull == 1000:
                                TEST_COMPLETE = True
                            self.turnOffPico()

            except KeyboardInterrupt:
                print("\n--EXITING--\n")
                break
        return TEST_COMPLETE
        


    def evaluate(self):
                
        try:
            self.uart_init()
            self.ppk2_init(self.PPK2_PORT)
            #Start Sequential Test First            
            success = self.runSequentialTest()
            if (success):
                #Start Restart Test            
                success = self.runRestartTest()
                if(success):
                    results = self.runNIST()
                    minEntropy = min(results)
                    #print("Min Entropy:",minEntropy)
                    return results
            else:
                raise RuntimeError("Entropy Tests Failed")
                
        except KeyboardInterrupt:
            print("Error")
            self.uart.close()
            self.ppk2.ser.close()
            return
        except Exception:
            self.uart.close()
            self.ppk2.ser.close()

    def expandBinaryFiles(self):
        #Convert every byte into into integer value and append to list
        seq_data = np.fromfile(self.SEQ_OUTPUT_FILE_ORIG, dtype=np.uint8)

        #Convert each integer value back into bits where each bit is an element of an array.
        #and each element of the array is 8 bits. So each bit gets epanded to a byte
        expanded_seq_data = np.unpackbits(seq_data)
        self.SEQ_OUTPUT_FILE_EXP = self.SEQ_OUTPUT_FILE_ORIG.replace("orig","exp")
        expanded_seq_data.tofile(self.SEQ_OUTPUT_FILE_EXP)

        #Repeat the same for the restart matrix
        restart_data = np.fromfile(self.RESTART_OUTPUT_FILE_ORIG, dtype=np.uint8)
        expanded_restart_data = np.unpackbits(restart_data)
        self.RESTART_OUTPUT_FILE_EXP = self.RESTART_OUTPUT_FILE_ORIG.replace("orig","exp")
        expanded_restart_data.tofile(self.RESTART_OUTPUT_FILE_EXP)


    def runNIST(self):
        print("Running NIST Tool")
        SEQ_TOOL_PATH = self.NIST_PATH + "/ea_non_iid"
        RESTART_TOOL_PATH = self.NIST_PATH + "/ea_restart"

        self.expandBinaryFiles()

        seq_tool = self.cleanPath(SEQ_TOOL_PATH)
        self.SEQ_OUTPUT_FILE_EXP = self.cleanPath(self.SEQ_OUTPUT_FILE_EXP)

        restart_tool = self.cleanPath(RESTART_TOOL_PATH)
        self.RESTART_OUTPUT_FILE_EXP = self.cleanPath(self.RESTART_OUTPUT_FILE_EXP)

        
        try:
            print("Calculating H_I")
            seq_result = subprocess.run(
                ["wsl",seq_tool, self.SEQ_OUTPUT_FILE_EXP, str(self.BITS_PER_SAMPLE)],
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
        except Exception:
            self.ppk2.ser.close()
            self.uart.close()
        try:
            print("Calculating H_min")
            restart_result = subprocess.run(
                ["wsl", restart_tool, "-n", self.RESTART_OUTPUT_FILE_EXP, str(self.BITS_PER_SAMPLE),str(h_i)],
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
                "H_c":h_c
            }

            #Save results to file
            outputFile = self.RESULT_FOLDER + "/entropyResult"
            
            outputFile += "-" + str(self.resultNum) + ".json"
            outputFile = outputFile.replace("\\", "/")
            
            with open(outputFile, "w", encoding="utf-8") as f:
                json.dump(results, f, indent=4)
            self.resultNum += 1
            return results
        except subprocess.CalledProcessError as e:
            print("EXIT CODE:", e.returncode)
            print("STDOUT:\n", e.stdout)
            print("STDERR:\n", e.stderr)
        except Exception:
            self.ppk2.ser.close()
            self.uart.close()
        finally:
            self.ppk2.ser.close()
            self.uart.close()
        







