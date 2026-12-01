import time
import threading

from ppk2_api.ppk2_api import PPK2_API


class PowerProfiler:

    def __init__(self, voltage_mv=3300):
        self.voltage_mv = voltage_mv

        self.lock = threading.Lock()
        self.ppk2 = None
        self.sampling_thread = None
        self.sampling_enabled = False
        self.all_samples = []
        self.all_digital = []

    def _connect_ppk2(self):
        ppk2s_connected = []
        #After reset, the PPK2 can take a moment to reappear on the system. We wait for it to show up for a few seconds before giving up.
        for _ in range(10):
            ppk2s_connected = PPK2_API.list_devices()
            print(f"PPK2 devices found: {ppk2s_connected}")
            if ppk2s_connected:
                break
            time.sleep(0.5)

        if not ppk2s_connected:
            raise ConnectionError("No PPK2 devices found!")

        print(ppk2s_connected)
        # Just select the first available PPK2 device
        for ppk2_port_tuple in ppk2s_connected:
            ppk2_port = ppk2_port_tuple #Just get the port part of the tuple
            print(f"Connecting to {ppk2_port}")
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
        

    def _run_sampling(self):
        try:
            if self.ppk2 == None:
                self._setup_ppk2()
            while self.sampling_enabled:
                time.sleep(0.01)
                read_data = self.ppk2.get_data()

                if read_data == b"":
                    continue

                samples, raw_digital = self.ppk2.get_samples(read_data)
                self.all_samples.extend(samples)
                self.all_digital.extend(raw_digital)
                print("samples:",len(self.all_samples))
                if not samples:
                    continue

        except Exception as e:
            self.sampling_enabled = False
            print(f"An error occurred: {e}")

    def start_sampling(self):
        self.sampling_enabled = True
        self.sampling_thread = threading.Thread(target=self._run_sampling, daemon=True)
        self.sampling_thread.start()

    def stop_sampling(self):
        self.sampling_enabled = False
        self.sampling_thread.join()
        self.ppk2.toggle_DUT_power("OFF")
        self.ppk2.stop_measuring()

    def turnOffPico(self):
        if self.ppk2 == None:
            self._setup_ppk2()
        self.ppk2.toggle_DUT_power("OFF")
        time.sleep(0.05)
    def turnOnPico(self):
        if self.ppk2 == None:
            self._setup_ppk2()
        self.ppk2.toggle_DUT_power("ON")
        time.sleep(0.05)

    def proccessSamples(self,iterationCount,gpio,sampleRate=100000):
        print("SAMPLES LEN:",len(self.all_samples))
        #Get only samples where LogicPin was HIGH
        all_samples = [(s, d) for s, d in zip(self.all_samples, self.all_digital) if d > 0]
        print("ALL SAMPLES LEN:",len(all_samples))
        d0 = 1
        d1 = 2
        d2 = 4
        d3 = 8

        currentReadings = {}
        for op in gpio.getOperations():
            currentReadings[op] = []
        for sample, digital in all_samples:
            op = gpio.getOperation(bitMask = digital)
            currentReadings[op].append(sample)
        

        baselineLPort = gpio.getLogicPort(operation='baseline')
        print("Baseline lPort:",baselineLPort)
        avgBaseline = sum(currentReadings['baseline'])/len(currentReadings['baseline'])
        print("Avg Baseline I:", avgBaseline,'uA')

        results = {}
        #Convert mV to V
        voltage = self.voltage_mv/1000

        for op in currentReadings:
            #Get total Excess Current in uA
            exs_sumI_uA = sum(currentI - avgBaseline for currentI in currentReadings[op])

            #Get total Current in uA
            sumI_uA = sum(currentI for currentI in currentReadings[op])

            #Calculate Average Current
            avg_exs_I_uA = exs_sumI_uA / len(currentReadings[op])
            avg_I_uA = sumI_uA / len(currentReadings[op])


            #Convert from uA to A
            exs_sumI_A = exs_sumI_uA/1000000
            sumI_A = sumI_uA/1000000


            #Calculate Energy
            exs_energy_J = voltage * exs_sumI_A * 1/sampleRate
            exs_energy_uJ = exs_energy_J * 1000000

            energy_J = voltage * sumI_A * 1/sampleRate
            energy_uJ = energy_J * 1000000


            print(f"------{op.upper()}------")
            print(f"Energy: {energy_uJ} uJ")
            print(f"Excess Energy: {exs_energy_uJ} uJ")
            print()
            print(f"Avg Current: {avg_I_uA} uA")
            print(f"Excess Avg Current: {avg_exs_I_uA} uA")
            print()


            results[op] = {
                'energyExcess':exs_energy_uJ,
                'energy':energy_uJ,
                'avg_currentExcess':avg_exs_I_uA,
                'avg_current':avg_I_uA,
            }
        return results
    


def main():
    sampler = PowerProfiler(voltage_mv=3300)
    sampler.start_sampling()
    input("Press Enter to exit...\n")
    sampler.stop_sampling()


if __name__ == "__main__":
    main()
