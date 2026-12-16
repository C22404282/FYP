import time
import threading
from pathlib import Path
from ppk2_api.ppk2_api import PPK2_API
import json

class PowerProfiler:

    def __init__(self, flags,voltage_mv=3300):
        self.voltage_mv = voltage_mv
        self.compileFlags = flags
        self.lock = threading.Lock()
        self.ppk2 = None
        self.sampling_thread = None
        self.sampling_enabled = False
        self.all_samples = []
        self.all_digital = []
        self.staticBaseline = 0


    def _connect_ppk2(self):
        ppk2s_connected = []
        #After reset, the PPK2 can take a moment to reappear on the system. We wait for it to show up for a few seconds before giving up.
        for _ in range(10):
            ppk2s_connected = PPK2_API.list_devices()
            #print(f"PPK2 devices found: {ppk2s_connected}")
            if ppk2s_connected:
                break
            time.sleep(0.5)

        if not ppk2s_connected:
            raise ConnectionError("No PPK2 devices found!")

        #print(ppk2s_connected)
        # Just select the first available PPK2 device
        for ppk2_port_tuple in ppk2s_connected:
            ppk2_port = ppk2_port_tuple #Just get the port part of the tuple
            #print(f"Connecting to {ppk2_port}")
            try:
                self.ppk2 = PPK2_API(ppk2_port, timeout=1, write_timeout=1, exclusive=True)
                self.ppk2.get_modifiers()
                return
            except Exception:
                print(f"Failed to connect to {ppk2_port}")
                self.ppk2.stop_measuring()
                time.sleep(0.15)
                while self.ppk2.ser.in_waiting > 0:
                    self.ppk2.ser.read(self.ppk2.ser.in_waiting)
                    time.sleep(0.05)
                self.ppk2.get_modifiers()
                print("Recovered PPK2 successfully!")
                return

        raise ConnectionError("Could not initialize any detected PPK2 device.")
        

    def _setup_ppk2(self):
        self._connect_ppk2()
        
        self.ppk2.set_source_voltage(self.voltage_mv)
        self.ppk2.use_source_meter()
        self.ppk2.toggle_DUT_power("ON")

        self.ppk2.start_measuring()
        print("Initialized Power Profiler")
        
    def resetSamples(self):
        self.all_samples = []
        self.all_digital = []

    def _run_sampling(self):
        print("STARTING SAMPLER - Sample Len:",len(self.all_samples))
        try:
            noneCount = 0
            if self.ppk2 == None:
                self._setup_ppk2()
            else:
                self.ppk2.start_measuring()

            while self.sampling_enabled:
                time.sleep(0.01)
                read_data = self.ppk2.get_data()

                if read_data == b"":
                    noneCount += 1
                    #print(f"\rSamples: {len(self.all_samples)}| EmptyCount: {noneCount}", end="", flush=True)
                    continue

                samples, raw_digital = self.ppk2.get_samples(read_data)
                self.all_samples.extend(samples)
                self.all_digital.extend(raw_digital)
                #print(f"\rSamples: {len(self.all_samples)}| EmptyCount: {noneCount}", end="", flush=True)
                if not samples:
                    continue

        except Exception as e:
            self.sampling_enabled = False
            print(f"An error occurred: {e}")
        finally:
            print("\n")

    def start_sampling(self):
        self.sampling_enabled = True
        self.sampling_thread = threading.Thread(target=self._run_sampling, daemon=True)
        self.sampling_thread.start()

    def stop_sampling(self):
        self.sampling_enabled = False
        self.sampling_thread.join()
        self.ppk2.toggle_DUT_power("OFF")
        self.ppk2.stop_measuring()

    def turnOffBoard(self):
        if self.ppk2 == None:
            self._setup_ppk2()
        self.ppk2.toggle_DUT_power("OFF")
        time.sleep(0.008)

    def turnOnBoard(self):
        if self.ppk2 == None:
            self._setup_ppk2()
        self.ppk2.toggle_DUT_power("ON")
        time.sleep(0.008)

    def saveStaticCurrent(self,file_path,data):

        oldData = None
        if file_path.exists():
            with file_path.open("r", encoding="utf-8") as f:
                oldData = json.load(f)

        if oldData:
            if len(oldData):
                for val in oldData:
                    if val['POWER_MODE'] == data['POWER_MODE']:
                        val['StaticCurrent'] = data['StaticCurrent']
                        with file_path.open("w", encoding="utf-8") as f:
                            json.dump(oldData, f, indent=2, ensure_ascii=False)
                        return
                oldData.append(data)
                with file_path.open("w", encoding="utf-8") as f:
                    json.dump(oldData, f, indent=2, ensure_ascii=False)

                        
        else:
            writeData = [data]
            with file_path.open("w", encoding="utf-8") as f:
                json.dump(writeData, f, indent=2, ensure_ascii=False)



    def getStaticCurrent(self,file_path,power_mode):
        print("Getting Static Current")
        data = None
        if file_path.exists():
            with file_path.open("r", encoding="utf-8") as f:
                data = json.load(f)
            if data:
                for val in data:
                    if val['POWER_MODE'] == power_mode:
                        #print(val)
                        #print(val.keys())
                        self.staticBaseline = val['StaticCurrent']
                        return self.staticBaseline
        else:
            print("Static Current NOT FOUND")
            return None
       
    
    def calculateStaticCurrent(self,file_path:Path,targetBoard:Board,power_mode):
        print("Calculating Static Current - PowerMode:",power_mode)
        #file_path = Path(self.BUILD_FOLDER).parent / "staticCurrent.txt"

        fileElf = file_path.parent / 'build'/'staticCurrent.elf'
        
        #fileElf = fileElf.replace("\\","/")
        

        def run():

            self.turnOnBoard()
            targetBoard.program(fileElf)
            self.start_sampling()
            time.sleep(5)
            self.stop_sampling()
            
            self.turnOffBoard()

            samples = self.all_samples
            digital = self.all_digital
            idx = -1
            changeHigh = False
            logSample = False
            started = False

            reset = False
            current = {
                125:[],
                120:[],
                96:[],
                72:[],
                48:[],
                24:[]
            }
            print("NEW LEN",len(samples))

            high = [d for d in digital if d > 0]
            if not len(high):
                print("NO GPIO TOGGLES")
            for s,d in zip(samples,digital):
                if not reset:
                    if d == 0:
                        reset = True
                    else:
                        continue
                
                if not started:
                    if d == 4:
                        idx = -1
                        changeHigh = True
                        started = True
                    else:
                        continue
                if changeHigh:
                    if d == 0:
                        logSample = True
                        changeHigh = False
                        idx += 1
                        
                        if idx == 6:
                            break
                        print(f"Getting current for {list(current.keys())[idx]}")
                    else:
                        continue

                if logSample:
                    if d == 4:
                        logSample = False
                        changeHigh = True
                    else:
                        current[list(current.keys())[idx]].append(s)

            print("CURRENT:")
            for freq in current:
                print(f"{freq} len: {len(current[freq])}")
            for freq in current:
                if len(current[freq]) == 0:
                    raise RuntimeError("PowerProfiler: Missing current values for static baseline")
                current[freq] = current[freq][20:-5]
                #print(freq,sum(current[freq])/len(current[freq]))
                current[freq] = sum(current[freq])/len(current[freq])
            x = list(current.keys())
            y = list(current.values())

            count = 0
            total = 0

            for x1,y1 in zip(x,y):
                if count < len(x) -1:
                    print(x1,y1)
                    i = x.index(x1)
                    x2 = x[i+1]
                    y2 = y[i+1]
                    print(x1,x2)
                    if y2 > y1:
                        print(f"Current was higher @{x2}Mhz than @{x1}Mhz: Diff ({y2-y1})")
                        return 0
                    m = (y2-y1)/(x2-x1)
                    print(count,"Y-Intercept =",y2-(m*x2))
                    if y2-(m*x2) < 0:
                        print("GOT NEGATIVE Y_INTERCEPT RESTARTING")
                        return 0
                    total += y2-(m*x2)
                count+=1
            
            data = {
                'POWER_MODE':power_mode,
                'StaticCurrent':total/(len(x)-1)
            }
            self.saveStaticCurrent(file_path,data)
            self.staticBaseline = total/(len(x)-1)
            return 1

        count = 1
        success = run()
        while not success:
            count += 1
            print("CALCULATING STATIC VALUE -",count)
            time.sleep(0.5)
            success = run()
        #if not run():
         #   run()
        
        return self.staticBaseline
        
    


    def proccessSamples(self,gpio,sampleRate=100000,iterationCount=100):
        print("SAMPLES LEN:",len(self.all_samples))
        #Get only samples where LogicPin was HIGH
        all_samples = [(s, d) for s, d in zip(self.all_samples, self.all_digital) if d > 0]
        print("ALL SAMPLES LEN:",len(all_samples))

        d0 = 1
        d1 = 2
        d2 = 4
        d3 = 8

        baselineMode = self.compileFlags['BASELINE_MODE']
        currentReadings = {}

        for op in gpio.getOperations():
            currentReadings[op] = []

        if baselineMode in (3,7):
            currentReadings['baseline_sleep'] = []
            currentReadings['baseline_active'] = []

        baseline_idx = 0


        switchBaseline = gpio.getBitMask(operation='gen') + gpio.getBitMask(operation='baseline')
        switchHigh = False
        for sample, digital in all_samples:

            if digital == switchBaseline:
                if not switchHigh:
                    switchHigh = True
                    baseline_idx += 1 #Set to 1 on first baseline
                    print("Switching Baseline")
            else:
                switchHigh = False
                op = gpio.getOperation(bitMask = digital)

                if op == "baseline":
                    if baselineMode in (3,7):
                        if baseline_idx % 2 == 0: #First reading
                            currentReadings['baseline_sleep'].append(sample)
                        else: #Second reading
                            currentReadings['baseline_active'].append(sample)
                    elif baselineMode in (1,2):
                        if baselineMode == 1:
                            currentReadings['baseline_sleep'].append(sample)
                        else:
                            currentReadings['baseline_active'].append(sample)
                else:
                    currentReadings[op].append(sample)

        

        baselineAverages = {}
        baselineLPort = gpio.getLogicPort(operation='baseline')
        print("Baseline lPort:",baselineLPort)

        #CALCULATE BASELINE AVERAGES
        if baselineMode == 8:
            pass
        elif baselineMode not in range(1,8):
            raise ValueError("Power Profile: BASELINE_MODE must be between 1 and 8!")
        else:

            if (baselineMode & 1):
                #SLEEP (1)
                avgBaseline_sleep = sum(currentReadings['baseline_sleep'])/len(currentReadings['baseline_sleep'])
                baselineAverages['Sleep'] = avgBaseline_sleep
            if (baselineMode & 2):
                #ACTIVE (2)
                avgBaseline_active = sum(currentReadings['baseline_active'])/len(currentReadings['baseline_active'])
                baselineAverages['Active'] = avgBaseline_active
            if (baselineMode & 4) and self.compileFlags['POWER_MODE'] != 0:
                #STATIC (4)
                baselineAverages['Static'] = self.staticBaseline

        print("BASELINE CURRENT VALUES:")
        for baseline in baselineAverages:
            print(baseline,baselineAverages[baseline])
        print()
        energyValues = {}
        results = {}
        #Convert mV to V
        voltage = self.voltage_mv/1000
        for op in currentReadings:
            if "base" in str(op)[:5]:
                continue
            energyValues[op] = {}


            #Sum current values
            print("op:",op)
            if len(currentReadings[op]) == 0:
                print(f"{op} has no current values!")
                continue
            
            avg_time_ms = len(currentReadings[op]) * (1/sampleRate) * 1000 / iterationCount
            
            sumI_uA = sum(currentReadings[op])
            #Average Current values
            avg_I_uA = sumI_uA / len(currentReadings[op])

            #Convet to A
            sumI_A = sumI_uA/1000000

            energy_J = voltage * sumI_A * 1/sampleRate
            energy_uJ = energy_J * 1000000
            energyValues[op]['Energy'] = energy_uJ/iterationCount
            energyValues[op]['Time_ms'] = avg_time_ms
            
            for baseline in baselineAverages:
                #print("Calculating Baseline:",baseline)
                avgBaseline = baselineAverages[baseline]
                #Sum current samples - baseline
                sumI_uA = sum(currentI - avgBaseline for currentI in currentReadings[op])
                #Convert to A
                sumI_A = sumI_uA/1000000
                
                #Calculate Energy
                energy_J = voltage * sumI_A * 1/sampleRate
                energy_uJ = energy_J * 1000000
                energyValues[op][baseline] = energy_uJ / iterationCount
                #print("Baseline",baseline,'Energy:',energyValues[op][baseline],'uJ')

            results[op] = {
                **energyValues[op]
            }
            print(f"------{op.upper()}------")
            print(f"Energy: {energyValues[op]['Energy']} uJ")
            for baseline in baselineAverages:
                print(f"Energy_{baseline}: {energyValues[op][baseline]} uJ")
            print()
            print(f"Avg Current: {avg_I_uA} uA")
            print()
            
        return results
    

