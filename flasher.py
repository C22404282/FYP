
import subprocess



class FirmwareFlasher:
    def __init__(self,targetCfg):
        self.targetCfg = targetCfg

    def flash(self,firmwareImage):
        pass

class OpenOCDFlasher(FirmwareFlasher):
    def flash(self,firmwareImage):
        #Hardcoded to program PicoW - Will be be extended for other boards
        try:
            print("FIRMWARE IMAGE:",firmwareImage)
            subprocess.run([
                "openocd",
                "-f", "interface/cmsis-dap.cfg",
                "-f", f"{self.targetCfg}",
                "-c", "adapter speed 5000",
                "-c", f"program {firmwareImage} verify reset exit"
            ], check=True,capture_output=True)
        except subprocess.CalledProcessError as e:
            print("STDOUT:", e.stdout)
            print("STDERR:", e.stderr)
            raise



class ESPToolFlasher(FirmwareFlasher):
    def flash(self,firmwareImage):
        pass