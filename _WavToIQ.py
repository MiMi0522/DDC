import numpy as np
import struct
import wave
import h5py

# WAV 파일 열기
with wave.open('D:\\QPSKdev.wav.wav', 'rb') as wav_file:
    # 헤더 정보 추출
    sample_rate = wav_file.getframerate()
    num_channels = wav_file.getnchannels()
    sampwidth = 2 #wav_file.getsampwidth()
    num_frames = wav_file.getnframes()
    
    # 44바이트 이후의 데이터 읽기
    wav_file.setpos(44)  # 44바이트 헤더 건너뛰기
    raw_data = wav_file.readframes(num_frames)
    
    #dataList = struct.unpack('<' + 'I' * (len(num_frames) // 4), raw_data)

    # 데이터 타입 결정
    if sampwidth == 2:  # 16비트 데이터
        data = np.frombuffer(raw_data, dtype=np.int16)
    elif sampwidth == 4:  # 32비트 데이터
        data = np.frombuffer(raw_data, dtype=np.int32)
    else:
        raise ValueError("Unsupported sample width")
    
    # 데이터 정규화
    if sampwidth == 2:  # 16비트 데이터
        data = data / 32768.0  # 정규화
    elif sampwidth == 4:  # 32비트 데이터
        data = data / 2147483648.0  # 정규화
    
    file = "D:\\" + "LAON_" + "FM" + "_1024.hdf5"
    I = data[::2]  # 짝수 인덱스: I 데이터
    Q = data[1::2]  # 홀수 인덱스: Q 데이터

    with h5py.File(file, 'w') as f:
        row = len(I) // 1024
        dset = f.create_dataset('X', (row, 1024, 2), dtype='f4')
        startIndex = 0
        for i in range(row):
            lastIndex = startIndex + 1024  # endIndex 계산
            dset[i, :1024, 0] = I[startIndex:lastIndex]
            dset[i, :1024, 1] = Q[startIndex:lastIndex]
            startIndex = lastIndex

    file = "D:\\" + "LAON_" + "FM" + "_1024.bin"
    with open(file, 'wb') as z:
        dataList = struct.pack('>' + 'f' * (len(data)), *data)
        z.write(dataList)
