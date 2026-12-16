import subprocess
import os


class Compiler:
    def __init__(self,buildFolder):
        self.BUILD_FOLDER = buildFolder

    def get_cmake_var(self,name):
        #print("Getting CMAKE VAR:",name)
        #Get variable from cmakecache
        cache_path = self.BUILD_FOLDER / "CMakeCache.txt"
        with open(cache_path) as f:
            for line in f:
                if line.startswith(f"{name}:"):
                    return line.split("=",1)[1].strip()
        return None
    
    def compile(self,compileFlags):
        #print("Recompiling")
        cmd = ["wsl", "--cd", self.BUILD_FOLDER, "cmake"]
        for flag in compileFlags:
            cmd.append(flag)
        cmd.append("..")
        print("CMD:",cmd)
        
        try:
            jobs = min(os.cpu_count(),16)
            subprocess.run(cmd, check=True,capture_output=True)
            subprocess.run(
                ["wsl", "--cd", self.BUILD_FOLDER, "make", f"-j{jobs}"],
                check=True,
                capture_output=True,
                text=True
            )
        except subprocess.CalledProcessError as e:
            print("compile - ERROR")
            #print("STDOUT:\n", e.stdout)
            #print("STDERR:\n", e.stderr)
            raise
  
        print("Finished Compiling")
    
    def checkCompileFlags(self,gpio,flags):

        allFlags = {
            **flags,
            "KEYGEN_PIN":            gpio.getGPIOPin(operation='gen'),
            "ENCAP_PIN":             gpio.getGPIOPin(operation='enc'),
            "DECAP_PIN":             gpio.getGPIOPin(operation='dec'),
            "BASELINE_PIN":          gpio.getGPIOPin(operation='baseline')
        }

        compileFlags = []

        for flag, val in allFlags.items():
            cached_val = self.get_cmake_var(flag)

            if not cached_val or str(cached_val) != str(val):
                print(f"Set {flag} = {val}")
                compileFlags.append(f"-D{flag}={val}")
        if len(compileFlags):
            self.compile(compileFlags)
            return 1
        return 0
    
    def checkCompileFlagsEntropy(self,flags):
        #print("Flags:",flags)
        
        compileFlags = []
        for flag, val in flags.items():
            #print("FLAG/VAL")
            cached_val = self.get_cmake_var(flag)
            
            if not cached_val or str(cached_val) != str(val):
                compileFlags.append(f"-D{flag}={val}")
                print(f"Set {flag} = {val}")
            
        if len(compileFlags):
            
            self.compile(compileFlags)
            return 1
        return 0