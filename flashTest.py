PPK2_PORT = "COM12"
VOLTAGE = 3.3
UART_PORT = 'COM16'
BAUD_RATE = 115200
FLASHER = "OpenOCD"
PICO_W_TARGET_CFG = "target/rp2040.cfg"

import json
from ppk2_api.ppk2_api import PPK2_API
import subprocess
import time
import serial

def flash(firmwareImage):
    #Hardcoded to program PicoW - Will be be extended for other boards
    subprocess.run([
        "openocd",
        "-f", "interface/cmsis-dap.cfg",
        "-f", f"target/rp2350.cfg",
        "-c", "adapter speed 5000",
        "-c", f"program {firmwareImage} verify reset exit"
    ], check=True)

#fileElf = r"//wsl.localhost/Ubuntu/home/seanh/College/FYP/PicoW/build/staticCurrent.elf"

fileElf = r"//wsl.localhost/Ubuntu/home/seanh/College/FYP/Pico2W/build/staticCurrent.elf"
fileElf = r"//wsl.localhost/Ubuntu/home/seanh/College/FYP/Pico2W/build/MLKEM512.elf"


fileElf = fileElf.replace("\\","/")

flash(fileElf)

# with serial.Serial(UART_PORT, BAUD_RATE, timeout=3) as ser:
#     print(ser.in_waiting)
#     ser.reset_input_buffer()
#     try:
#         for i in range(10):
#             #raw_bytes = ser.read(4)
#             # if len(raw_bytes) == 4:
#             #     print(raw_bytes)
#             #     freq_khz = int.from_bytes(raw_bytes, byteorder='little', signed=False)
#             #     print(f"Sample {i + 1}: {freq_khz} kHz ({freq_khz / 1000:.3f} MHz)") #Convert to Mhz
#             raw_bytes = ser.readline()  # Read until /n
#             bytes = raw_bytes.decode("utf-8").strip()
#             data = json.loads(bytes)
#             print(data)
#     except Exception as e:
#         print(e)


