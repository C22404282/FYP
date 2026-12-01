
class GPIO:
    def __init__(self,config):
        self.operations = config
        self.configure(config)

    def changeLogicPort(self,logicPort,gpio=None,op=None):
        try:
            if logicPort < 0 or logicPort > 7:
                raise ValueError("Logic Port must be between 0 and 7 (incl)")
            if op:
                self.operations[op]['lPort'] = logicPort
            if gpio is not None:
                for opn in self.operations:
                    tGpio = self.operations[opn]['gpio']
                    if tGpio == gpio:
                        self.operations[opn]['lPort'] = logicPort
        except Exception as e:
            print("GPIOConfig:",e)


    def configure(self,config):
        self.operations = config

    def getLogicPort(self,operation=None,gpio=None):
        if operation:
            return self.operations[operation]['lPort']
        if gpio:
            for op in self.operations:
                if(gpio == self.operations[op]['gpio']):
                    return self.operations[op]['lPort']


    def getGPIOPin(self,operation):
        return self.operations[operation]['gpio']
    
    def getOperation(self,lPort=None,gpio=None,bitMask=None):
        if lPort is not None:
            for op in self.operations:
                lPort_t = self.operations[op]['lPort']
                if lPort_t == lPort:
                    return op
        if gpio is not None:
            for op in self.operations:
                gpio_t = self.operations[op]['gpio']
                if gpio_t == gpio:
                    return op
        if bitMask is not None:
            lPort = bitMask.bit_length() - 1
            return self.getOperation(lPort=lPort)
        
    def getBitMask(self,operation=None,lPort=None):
        if operation:
            return 1 << self.operations[operation]['lPort']
        if lPort:
            return 1 << lPort

    def getOperations(self):
        return list(self.operations.keys())
    
    def getLogicPorts(self):
        lPorts = []
        for op in self.operations:
            lPorts.append(self.operations[op]['lPort'])
        return lPorts