from abc import ABC, abstractmethod

class Processor(ABC):
    def __init__(self):
        self.readDir = ""
        self.outDir = ""
        self.headerSize = ""
        self.samplerate = 0

    @abstractmethod
    def AnalyzeHeader(self):
        pass

    @abstractmethod
    def AnalazeBody(self):
        pass

    @abstractmethod
    def AnalazeFile(self):
        pass

    @abstractmethod
    def FileSave(self):
        pass