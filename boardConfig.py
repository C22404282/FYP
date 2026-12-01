from gpio import GPIO
from flasher import *

class BoardConfig:
    def __init__(self,bID,voltage_mv,baud_rate,flasher,target_cfg,gpio,bits_per_sample=1):
        '''
        :input Flasher options = ['OpenOCD','ESPTool']
        '''
        self.boardID = bID
        self.voltage = voltage_mv
        self.baud_rate = baud_rate
        self.target_cfg = target_cfg
        self.gpio = gpio
        self.BITS_PER_SAMPLE = bits_per_sample

        if flasher == "OpenOCD":
            self.flasher = OpenOCDFlasher(target_cfg)
        elif flasher == "ESPTool":
            self.flasher = ESPToolFlasher(target_cfg)

