from gpio import GPIO
from flasher import *
from pathlib import Path
class Board:
    def __init__(self,bID,voltage_mv,baud_rate,flasher,target_cfg,gpioConfig,bits_per_sample=1):
        '''
        :input Flasher options = ['OpenOCD','ESPTool']
        '''
        self.ID = bID
        self.VOLTAGE_MV = voltage_mv
        self.BAUD_RATE = baud_rate
        self.TARGET_CFG = target_cfg
        self.BITS_PER_SAMPLE = bits_per_sample
        self.gpio = GPIO(gpioConfig)
        if flasher == "OpenOCD":
            self.flasher = OpenOCDFlasher(target_cfg)
        elif flasher == "ESPTool":
            self.flasher = ESPToolFlasher(target_cfg)
        self.lastFirmwareImage = None

    def checkIsFlashed(self,firmwareImage:Path):
        if isinstance(self.flasher, OpenOCDFlasher):
            cmd = [
                "openocd",
                "-f", "interface/cmsis-dap.cfg",
                "-f", self.TARGET_CFG,
                "-c", "adapter speed 5000",
                "-c", f'init; halt; verify_image "{firmwareImage.resolve().as_posix()}"; reset run; exit'
            ]
        else:
            cmd = [
                "esptool",
                "--chip", "esp32c6",
                "--port", self.PORT,          
                "--before", "no-reset",       
                "--after", "no-reset",  
                "verify-flash",
                "0x10000",
                str(firmwareImage.resolve())
            ]
        result = subprocess.run(cmd, capture_output=True,text=True)
        if result.returncode == 0:
            self.lastFirmwareImage = firmwareImage
            print("Last Firmware Matched -> No need to reflash")
            return True

        errors = [
            line for line in result.stderr.splitlines()
            if line.startswith(("Error:", "Warn :"))
        ]
        #print("\n".join(errors) or "Unknown OpenOCD error")
        if 'Error: unable to find a matching CMSIS-DAP device' in errors:
            raise EnvironmentError("OpenOCD could not find Debug Probe - Plug it out/in and try again.")
        
        return False
        

    def program(self,firmwareImg):

        if '\\' in str(firmwareImg):
            firmwareImg = Path(firmwareImg).as_posix()
        print("Flashing Firmware Image - ",firmwareImg)
        self.flasher.flash(firmwareImg)
        print("Done flashing")
        self.lastFirmwareImage = firmwareImg