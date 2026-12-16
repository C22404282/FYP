import subprocess
import serial
import json

class DebugProbe:
    def __init__(self,uartPort):
        self.UART_PORT = uartPort
        self.uart = None
        return
    
    def readMetrics(self,iterationCount,operation,targetBoard,timeout=5):
        metrics = {}
        ops = ['gen','enc','dec'] if operation == "All" else [operation]

        for op in ops:
            metrics[op] = {
                'cycles':[],
                'stackUsage':0  
            }
        with serial.Serial(self.UART_PORT, targetBoard.BAUD_RATE, timeout=timeout) as uart:
            uart.set_buffer_size(rx_size=262144)
            print("Before start waiting -",uart.in_waiting)
            for i in range(iterationCount):
                #print("Iteration",i)
                raw_bytes = uart.readline()  # Read until /n

                print("RAW_BYTES FIRTS 10:",raw_bytes[:10])
                print("FIRST 2:",raw_bytes[:2])
                print("FIRST 2 DECODED:",raw_bytes[:2].decode("utf-8").strip())
                if raw_bytes[:1] == b'\x00':
                    raw_bytes = raw_bytes[1:]
                
                bytes = raw_bytes.decode("utf-8").strip()
                print(f"\rITERATION:{i+1} - \n",bytes,end="",flush=True)
                data = json.loads(bytes)
                #print("data loaded")
                if operation != "All":
                    opCycles = operation + "_cycles"
                    metrics[operation]['cycles'].append(data[opCycles] - data['overhead'])
                else:
                    metrics['gen']['cycles'].append(data['gen_cycles'] - data['overhead'])
                    metrics['enc']['cycles'].append(data['enc_cycles'] - data['overhead'])
                    metrics['dec']['cycles'].append(data['dec_cycles'] - data['overhead'])

                #Only execute once as stack use doesnt change
                if i == 1:
                    if operation != "All":
                        opStack = operation + "_stack"
                        metrics[operation]['stackUsage'] = data[opStack]
                    else:
                        metrics['gen']['stackUsage'] = data['gen_stack']
                        metrics['enc']['stackUsage'] = data['enc_stack']
                        metrics['dec']['stackUsage'] = data['dec_stack']
        print()
        results = {}

        for op in ops:
            results[op] = {}
            results[op]['avg_cycles'] = sum(metrics[op]["cycles"])/len(metrics[op]["cycles"])
            results[op]['stackUsage'] = metrics[op]["stackUsage"]
        
        return results

    def initUART(self,targetBoard,timeout=5):
        self.uart = serial.Serial(self.UART_PORT, targetBoard.BAUD_RATE, timeout=timeout)

    def deinitUART(self):
        if getattr(self, "uart", None) is not None:
            if self.uart.is_open:
                self.uart.reset_input_buffer()
                self.uart.reset_output_buffer()
                self.uart.close()
            self.uart = None

    def resetInputBuffer(self):
        self.uart.reset_input_buffer()

    def readBytes(self,numBytes):

        sync_pattern=b"\xAB\xAB"
        window = bytearray()
        #print(self.uart.in_waiting)
        while True:
            b = self.uart.read(1)
            if not b:  # Timed out before finding sync pattern
                print(f"SYNC FAILED !!! Timed out waiting for {sync_pattern.hex()}\n----Restarting Board----\n")
                return False, b""
            window.extend(b)
            #print(f"\r{window}",end="",flush=True)
            if len(window) > len(sync_pattern):
                window.pop(0)
            if bytes(window) == sync_pattern:
                #print("Got Sync Pattern")
                #print(bytes(window))
                #print(self.uart.in_waiting)
                break
        print()

        success = False
        raw_bytes = None
        #self.uart.reset_input_buffer()
        
        raw_bytes = self.uart.read(numBytes)
        if len(raw_bytes) != numBytes:
            print(f"READING FAILED !!!\nGot {len(raw_bytes)}/{numBytes} bytes\n----Restarting Board----\n")
        else:
            #print("FIRST 2 BYTES:",raw_bytes[:2])
            success = True
        return success,raw_bytes

    