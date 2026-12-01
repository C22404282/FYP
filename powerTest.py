import time
import threading

from ppk2_api.ppk2_api import PPK2_API


class PowerProfiler:
    conversion_factor = 1_000_000  # uA to mW

    def __init__(self, voltage_mv=3700):
        self.voltage_mv = voltage_mv
        self.total_power_mW = 0
        self.total_samples = 0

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
                if not samples:
                    continue

                average_current_uA = sum(samples) / len(samples)
                average_power_mW = (average_current_uA * self.voltage_mv) / self.conversion_factor
                formatted_power = round(average_power_mW, 2)

                with self.lock:
                    self.total_power_mW += formatted_power
                    self.total_samples += 1
                    average_of_averages_mW = self.total_power_mW / self.total_samples

                print(f"{formatted_power} mW, Avg: {average_of_averages_mW:.2f} mW")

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
        #self.proccessSamples()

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

    def proccessSamples(self,iterationCount,gpioConfig):
        all_samples = [(s, d) for s, d in zip(self.all_samples, self.all_digital) if d > 0]

        d0 = 1
        d1 = 2
        d2 = 4
        d3 = 8

        baselineDPin = gpioConfig.baseline[0]
        digitalSignal = 2**baselineDPin
        currentReadings = {}

        def getOp(dPin):
            for op in gpioConfig.opMapped:
                if gpioConfig.opMapped[op] == dPin or str(gpioConfig.opMapped[op]) == str(dPin):
                    return op
        def getDPin(op):
            for o in gpioConfig.opMapped:
                if o == op:
                    return gpioConfig.opMapped[o]

        for dPin in gpioConfig.dPins:
            currentReadings[str(2**int(dPin))] = []
        for sample, digital in all_samples:
            currentReadings[str(digital)].append(sample)

        baselinePin = getDPin('baseline')
        baselinePinI = str(2**int(baselinePin))

        print(baselinePin)
        avgBaseline = sum(currentReadings[baselinePinI])/len(currentReadings[baselinePinI])
        print(avgBaseline)
        for dPin in gpioConfig.dPins:
            dPinI = str(2**int(dPin))
            sumI = sum(currentI - avgBaseline for currentI in currentReadings[dPinI])

            energyUse_mJ = (3.3 * sumI * (1/100000))/1000
            energyUse_mJ /= iterationCount
            print(f"Average {getOp(dPin)}:",energyUse_mJ,"mJ")
            print(f"Average Excess I{getOp(dPin)}:",sumI,"uA ")
            print(f"Average I{getOp(dPin)}:",sum(currentI for currentI in currentReadings[dPinI]),"uA")
            print()

        # for dPin in currentReadings:
        #     if dPin == gpioConfig.baseline[0]:
        #         continue
        #     sumI = sum(currentI - avgBaslineI for currentI in currentReadings[dPin])
        #     energyUse_mJ = (3.3 * sumI * (1/100000))/1000
        #     energyUse_mJ /= iterationCount

        #     operation = [op for op in gpioConfig.opMapped if str(gpioConfig.opMapped[op]) == str(dPin)][0]
        #     print(operation,energyUse_mJ)
    





def main():
    sampler = PowerProfiler(voltage_mv=3300)
    sampler.start_sampling()
    input("Press Enter to exit...\n")
    sampler.stop_sampling()


if __name__ == "__main__":
    main()
