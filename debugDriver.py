import subprocess


class DebugPort:
    def __init__(self,flasher):
        self.flasher = flasher
        return
    
    def programBoard(self,elf_file):
        self.flasher.flash(elf_file)
        
    