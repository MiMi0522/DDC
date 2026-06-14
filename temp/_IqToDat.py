import os
import pickle
from datetime import datetime
import struct
import numpy as np
from _util import Util

'''
from dataclasses import dataclass
@dataclass
class FrameHeader:
    MagicWord:int
    FrameLength: int
    FrameCount: int
    FrameType: int
    DataHeaderLength: int
       
@dataclass
class DataHeader:
    data_block_count        : int
    data_block_length       : int
    time_stamp              : int
    status_word             : int
    signal_source_id        : int
    signal_source_state     : int
    tuner_freq_low          : int
    tuner_freq_high         : int
    band_width              : int
    sample_rate             : int
    interpolation           : int
    decimation              : int
    antenna_voltage_ref     : int

@dataclass
class DataBlockHeader:
    recip_gain : int
    rower_bits : int
'''

# Max Length 132800

class IqToDat():
    def __init__(self, filePath, outPath):
        self.filePath = filePath
        self.output = outPath
        self.firstData = True
        self.utils = Util()
        now = datetime.now()
        self.start = now.timestamp()

    def TDOAHeaderSize(self):
        header1 = 4 # float  
        header2 = 4 # int    
        header3 = 8 # double 
        header4 = 8 # double 
        header5 = 4 # FIFO int
        header6 = 4 # FIFO int

        return header1 + header2 + header3 + header4 + header5 + header6

    def makeFrameHeader(self, FrameLength, FrameCount, DataHeaderLength):
        hex_value = "FB746572"
        binary_data = int(hex_value, 16)
        frame = [binary_data, FrameLength, FrameCount, 5, DataHeaderLength, 0]
        return frame
    
    def makeDataBlockHeader(self):
        Block_upper_16bit = (136 >> 16) & 0xFFFF
        Block_lower_16it = 0 & 0xFFFF
        return Block_upper_16bit + Block_lower_16it

    def makeDataHeader(self, blockCount, blockLength, freqMHz):
        freq = int(freqMHz*1e6)
        freq_upper_32bit = (freq >> 32) & 0xFFFFFFFF
        freq_lower_32bit = freq & 0xFFFFFFFF

        bw = 64000
        fs = 81920

        #self.start = self.start + (1/fs)
        now = datetime.now()
        datetime_uint64 = int(now.timestamp() * 1e6)
        date_upper_32bit = (datetime_uint64 >> 32) & 0xFFFFFFFF
        date_lower_32bit = datetime_uint64 & 0xFFFFFFFF

        #header = [blockCount, blockLength, date_lower_32bit, date_upper_32bit, 0, 0, 0, freq_lower_32bit, freq_upper_32bit, 320000, 409600, 1, 1, 10]
        header = [blockCount, blockLength, date_lower_32bit, date_upper_32bit, 0, 0, 0, freq_lower_32bit, freq_upper_32bit, bw, fs, 1, 1, 57]
        return header

    def fileSave(self, total, subDir, fileName):
        outName = self.output + subDir + "/" + fileName
        
        if not os.path.isdir(self.output + subDir + "/"):
            os.mkdir(self.output + subDir + "/")

        if os.path.isfile(outName):
            os.remove(outName)

        with open(outName, "ab") as f:
            for item in total:
                binary_data = 0
                
                if item == int("FB746572",16): 
                    binary_data = struct.pack('I', item)
                elif item >= 2**31 - 1:
                    binary_data = struct.pack('I', item)
                elif isinstance(item, int):
                    binary_data = struct.pack('i', item)
                elif isinstance(item, float):
                    binary_data = struct.pack('f', item)
                else:
                    raise ValueError("Unsupported data type")
                f.write(binary_data)    

        print(f"Create" + outName + " File Success")

    def iqFileSave(self, total, subDir, fileName):
        outName = self.output + subDir + "/" + fileName
        
        if not os.path.isdir(self.output + subDir + "/"):
            os.mkdir(self.output + subDir + "/")

        if os.path.isfile(outName):
            os.remove(outName)

        with open(outName, "ab") as f:
            for item in total:
                binary_data = 0
                binary_data = struct.pack('f', item)
                f.write(binary_data)    

        print(f"Create" + outName + " File Success")

    def readTDOA(self, fileName):
        I = 0
        Q = 0
        dataList = []

        #Block = 4
        Block = 8
        currPoint = 0
        tdoaHeader = self.TDOAHeaderSize()
        fileSize = os.path.getsize(fileName) - tdoaHeader
        with open(fileName, "rb") as f:
            f.read(tdoaHeader)
            while True:
                data = struct.unpack('ii', f.read(Block))  
                #dataList.append(float(data[0]))
                #dataList.append(float(data[1]))
                dataList.append(float(data[0]))
                dataList.append(float(data[1]))

                currPoint += Block
                if currPoint + Block > fileSize:
                    dataList.append(float(data[0]))
                    dataList.append(float(data[1]))
                    break

        #self.iqFileSave(dataList, "Testing", "Laon_FM_TDOA.bin")        
        return dataList
        

    def getFileNameList(self, dir):
        files = os.listdir(dir)
        files_file = [f for f in files if os.path.isfile(os.path.join(dir, f))]
        return files_file
    
    def getFolderNameList(self, dir):
        files = os.listdir(dir)
        files_dir = [f for f in files if os.path.isdir(os.path.join(dir, f)) and (not "_" in f)]
        return files_dir

    def makeBody(self):
        folderList = self.getFolderNameList(self.filePath)
        for forlderName in folderList:
            dirPath = self.filePath + forlderName + "/"
            nameList = self.getFileNameList(dirPath)            

            for fileName in nameList:
                IQ = self.readTDOA(dirPath + fileName)
                iqLen = len(IQ)
                blockSize = (iqLen // 256) // 16
                total = []
                headerLength = 16 + 15 + 5
                startIndex = 0

                for i in range(0, blockSize):
                    Body = []
                    frameSection = []
                    dataSection = []

                    for j in range(0, 16):
                        lastIndex = startIndex + 256
                        Body.append(self.makeDataBlockHeader())
                        Body.extend(IQ[startIndex:lastIndex])
                        startIndex = lastIndex

                    DataHeader = self.makeDataHeader(16, 256, float(forlderName))
                    dataSection.extend(DataHeader)
                    dataSection.extend(Body)

                    frameHeader = self.makeFrameHeader(256 * 16 + headerLength, i, 14)
                    frameSection.extend(frameHeader) 
                    frameSection.extend(dataSection)
                    total.extend(frameSection)

                outfileName = fileName[:-4] + "dat"
                self.fileSave(total, forlderName, outfileName)

    def DataPumping(self):
        folderList = self.getFolderNameList(self.filePath)
        for forlderName in folderList:
            dirPath = self.filePath + forlderName + "/"
            nameList = self.getFileNameList(dirPath)            

            for fileName in nameList:
                IQ = self.readTDOA(dirPath + fileName)

                blockSize = 16
                total = []
                headerLength = blockSize + 20
                index = 0

                frameSection = []
                dataSection = []

                for _ in range(0, 30):
                    startIndex = 0
                    for i in range(0, blockSize):
                        Body = []
                        frameSection = []
                        dataSection = []

                        for j in range(0, 16):
                            lastIndex = startIndex + 256
                            Body.append(self.makeDataBlockHeader())
                            Body.extend(IQ[startIndex:lastIndex])
                            startIndex = lastIndex

                        DataHeader = self.makeDataHeader(blockSize, 256, float(forlderName))
                        dataSection.extend(DataHeader)
                        dataSection.extend(Body)

                        frameHeader = self.makeFrameHeader(256*16 + headerLength, index, 14)
                        frameSection.extend(frameHeader) 
                        frameSection.extend(dataSection)
                        total.extend(frameSection)
                        index = index + 1


                outfileName = fileName[:-4] + ".dat"
                self.fileSave(total, forlderName, outfileName)



ITD_dirPath = "./Resource/TDOA/AM/Test/"
#ITD_outPath = "./output/dat/"
ITD_outPath = "Z:/Classify/Signal/"

i = IqToDat(ITD_dirPath, ITD_outPath)
i.makeBody()
#i.DataPumping()