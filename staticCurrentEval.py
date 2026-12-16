
import time
import serial
from debugDriver import DebugPort
from ppk2_api.ppk2_api import PPK2_API
import json
import threading
import subprocess
from gpio import GPIO
from powerProfiler import PowerProfiler
import traceback
from compiler import Compiler
from flasher import OpenOCDFlasher



PICO_W_TARGET_CFG = "target/rp2040.cfg"


all_samples = []
all_digital = []
sampler = PowerProfiler({},voltage_mv=3300)
flasher = OpenOCDFlasher(PICO_W_TARGET_CFG)

dp = DebugPort(flasher)

fileElf = r"//wsl.localhost/Ubuntu/home/seanh/College/FYP/PicoW/build/staticCurrent.elf"

fileElf = fileElf.replace("\\","/")

sampler.turnOnPico()
dp.programBoard(fileElf)

sampler.turnOffPico()

sampler.turnOnPico()

sampler.start_sampling()
time.sleep(4)
sampler.stop_sampling()

samples = sampler.all_samples
digital = sampler.all_digital
#print(digital)


current = {
    125:[],
    120:[],
    96:[],
    72:[],
    48:[],
    24:[]
}


idx = -1
changeHigh = False
logSample = False
started = False


reset = False
c = 0

for s,d in zip(sampler.all_samples, sampler.all_digital):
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
            print(idx)
            if idx == 6:
                break
        else:
            continue

    if logSample:
        if d == 4:
            logSample = False
            changeHigh = True
        else:
            current[list(current.keys())[idx]].append(s)

for freq in current:
    current[freq] = current[freq][20:-5]
    print(freq,sum(current[freq])/len(current[freq]))
    current[freq] = sum(current[freq])/len(current[freq])



x = list(current.keys())

y = list(current.values())


meanX = sum(x)/len(x)
meanY = sum(y)/len(y)

xy = sum((freq - meanX) * (i - meanY) for freq, i in zip(x, y))
xF2 = sum((freq - meanX)**2 for freq in x)

m = xy/xF2

print("1 Y-Intercept =",meanY-(m*meanX))

c = 0
yVals = []

total = 0

for x1,y1 in zip(x,y):
    if c < len(x) -1:
        
        i = x.index(x1)
        x2 = x[i+1]
        y2 = y[i+1]
        print(x1,x2)
        m = (y2-y1)/(x2-x1)
        print(c,"Y-Intercept =",y2-(m*x2))
        total += y2-(m*x2)
    c+=1

print(total/len(x))
