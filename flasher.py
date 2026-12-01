
import subprocess



class FirmwareFlasher:
    def __init__(self,targetCfg):
        self.targetCfg = targetCfg

    def flash(self,firmwareImage):
        pass

class OpenOCDFlasher(FirmwareFlasher):
    def flash(self,firmwareImage):
        #Hardcoded to program PicoW - Will be be extended for other boards
        subprocess.run([
            "openocd",
            "-f", "interface/cmsis-dap.cfg",
            "-f", f"{self.targetCfg}",#"target/rp2040.cfg",
            "-c", "adapter speed 5000",
            "-c", f"program {firmwareImage} verify reset exit"
        ], check=True,capture_output=True)


class ESPToolFlasher(FirmwareFlasher):
    def flash(self,firmwareImage):
        pass