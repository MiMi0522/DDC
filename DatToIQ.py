import os
import struct
import numpy as np

'''
from dataclasses import dataclass
@dataclass
class FrameHeader:
    MagicWord:int
    FrameLength: int
    FrameCount: int
    FrameType: int
    DataHeaderLength: int
    Pandding: int
       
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

# Static Variable
FrameHeaderSize = 6
HeaderSize = 14


class DatToIQ():
    def __init__(self):
        self.filePath = ""
    
    def readOnlyDatHeader(self, fileName):
        staticFirstHeaderSize = FrameHeaderSize + HeaderSize
        with open(fileName, "rb") as f:
            readData = f.read(staticFirstHeaderSize * 4)
            dataList = struct.unpack('<' + 'I' * (len(readData) // 4), readData)

            datHeaderInfo = self.makeDataHeader(HeaderSize, dataList[FrameHeaderSize:staticFirstHeaderSize])
            print(datHeaderInfo)

        return datHeaderInfo


    def readDat(self, fileName):
        dataList = []
        fileSize = os.path.getsize(fileName)
        with open(fileName, "rb") as f:
            readData = f.read(fileSize)
            dataList = struct.unpack('<' + 'I' * (len(readData) // 4), readData)

        return dataList

    def makeFrameHeader(self, Data):
        binary_data = int("FB746572", 16)
        if(Data[0] == binary_data):

            FrameData = {}
            FrameData['FrameLength'] = Data[1]
            FrameData['FrameCount'] = Data[2]
            FrameData['FrameType'] = Data[3]
            FrameData['DataHeaderLength'] = Data[4]
            FrameData['Pandding'] = Data[5]
            return True, FrameData
        else:
            emptyData = {}
            return False, emptyData

    def makeDataHeader(self, headerSize, Data):
        DataHeaderData = {}

        if headerSize == 14:
            DataHeaderData['data_block_count']      = Data[0]
            DataHeaderData['data_block_length']     = Data[1]
            DataHeaderData['time_stamp']            = Data[2]
            DataHeaderData['big_time_stamp']        = Data[3]
            DataHeaderData['status_word']           = Data[4]
            DataHeaderData['signal_source_id']      = Data[5]
            DataHeaderData['signal_source_state']   = Data[6]
            DataHeaderData['tuner_freq_low']        = Data[7]
            DataHeaderData['tuner_freq_high']       = Data[8]
            DataHeaderData['band_width']            = Data[9]
            DataHeaderData['sample_rate']           = Data[10]
            DataHeaderData['interpolation']         = Data[11]
            DataHeaderData['decimation']            = Data[12]
            DataHeaderData['antenna_voltage_ref']   = Data[13]
        else:
            print("failed")

        return DataHeaderData

    def makeIQ(self, filePathName):
        #fileData = self.readDat("G:\\AI\\FSK Dat\\FSK2\\20250703_172038_250703171041001_F134000000.dat")
        fileData = self.readDat(filePathName)
        fileLen = len(fileData)
        print(fileLen)

        I = []
        Q = []     
        readBodySize = 0   
        currLen = 0
        while(fileLen > currLen):
            flag, FrameData = self.makeFrameHeader(fileData[currLen : currLen + 6])
            currLen = currLen + 6
            if flag:
                dataHeaderLen = FrameData['DataHeaderLength']
                DataHeaderData = self.makeDataHeader(dataHeaderLen, fileData[currLen : currLen + dataHeaderLen])
                currLen = currLen + dataHeaderLen

                blockCount = DataHeaderData['data_block_count']
                blockLength = DataHeaderData['data_block_length']

                for _ in range(0, blockCount):
                    currLen = currLen + 1 # not use data jump

                    Data = fileData[currLen : currLen + blockLength]
                    byteData = struct.pack('<' + 'I' * (len(Data)), *Data)
                    unpacked_data = struct.unpack('<' + 'f' * (len(byteData) // 4), byteData)
                    
                    npArray = np.array(unpacked_data)
                    I.extend(npArray[::2])
                    Q.extend(npArray[1::2])
                    currLen = currLen + blockLength
                    readBodySize = readBodySize + blockLength
                    #Util.checkPlot1D(self,y=I)
            
                print(f"FrameCount: " + str(FrameData['FrameCount']) + " || " +"SignalDataLength: " + str(readBodySize))
            else:
                break
        
        return I, Q



dat = DatToIQ()
#dat.makeIQ("G:\\AI\\FSK Dat\\FSK2\\20250703_172038_250703171041001_F134000000.dat")
