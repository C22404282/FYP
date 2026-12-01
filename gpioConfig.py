
class GPIOConfig:
    def __init__(self):
        self.operations = []
        self.dPins = []
        self.opMapped = {}

    def changeLogicPort(self,gpio,op,logicPort):
        if op == "KeyPair Gen":
            self.keyGen = [logicPort,gpio]
            
        elif op == 'Encap':
            self.encap = [logicPort,gpio]

        elif op == 'Decap':
            self.decap = [logicPort,gpio]

        elif op == 'baseline':
            self.baseline = [logicPort,gpio]


    def configure(self,config):
        for logicPort in config:
            if int(logicPort) > 7 or int(logicPort) < 0:
                raise ValueError("GPIOConfig Error: Logic Port must be from 0 to 7")
            else:
                if config[logicPort]['operation'] == 'KeyPair Gen':
                    self.keyGen = [int(logicPort),config[logicPort]['gpio']]
                    print("keyGen Set")
                    self.operations.append("KeyPair Gen")
                    self.dPins.append(logicPort)
                    self.opMapped['KeyPair Gen'] = logicPort
                elif config[logicPort]['operation'] == 'Encap':
                    self.encap = [int(logicPort),config[logicPort]['gpio']]
                    self.operations.append("Encap")
                    self.dPins.append(logicPort)
                    self.opMapped['Encap'] = logicPort
                elif config[logicPort]['operation'] == 'Decap':
                    self.decap = [int(logicPort),config[logicPort]['gpio']]
                    self.operations.append("Decap")
                    self.dPins.append(logicPort)
                    self.opMapped['Decap'] = logicPort
                elif config[logicPort]['operation'] == 'baseline':
                    self.baseline = [int(logicPort),config[logicPort]['gpio']]
                    self.dPins.append(logicPort)
                    self.opMapped['baseline'] = logicPort
        