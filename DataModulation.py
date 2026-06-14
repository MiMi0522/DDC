import numpy as np

from scipy.signal import spectrogram
from scipy.signal import firwin, lfilter

import dearpygui.dearpygui as dpg
import matplotlib.pyplot as plt
import DatToIQ as DTI

from PIL import Image
import io
import os
import struct

dat_file_path_name = ""
bin_file_path_name = ""


dti = DTI.DatToIQ()

MHz = 1000000
kHz = 1000

# FSK 생성 함수
def generate_fsk():
    try:
        # 사용자 입력값 가져오기
        fc = dpg.get_value("fc") * 1e6  
        fdev = dpg.get_value("fdev") * 1e3  
        bitrate = dpg.get_value("bitrate")
        n_bits = dpg.get_value("n_bits")
        fs = fc * 2.5
        t_start = dpg.get_value("t_start") * 1e-6  # μs → s
        t_end = dpg.get_value("t_end") * 1e-6
        n_fft = dpg.get_value("n_fft")
        bw = dpg.get_value("bw") * 1e6  # MHz → Hz

        # 비트 생성 및 시퀀스 확장
        bits = np.random.randint(0, 2, n_bits)
        samples_per_bit = int(fs / bitrate)
        bitstream = np.repeat(bits, samples_per_bit)
        t = np.arange(len(bitstream)) / fs

        # 주파수 배열 생성
        freqs = np.where(bitstream == 0, fc - fdev, fc + fdev)
        phase = 2 * np.pi * np.cumsum(freqs) / fs
        signal = np.cos(phase)

        # 시간 구간 마스킹
        mask = (t >= t_start) & (t <= t_end)
        t_view = t[mask]
        signal_view = signal[mask]

        if len(t_view) == 0:
            print("⚠️ 표시할 시간 범위에 신호가 없습니다.")
            return

        # Time 그래프 갱신
        dpg.set_axis_limits("x_axis", t_view[0], t_view[-1])
        dpg.set_axis_limits("y_axis", -1.2, 1.2)
        dpg.set_value("time_plot_series", [t_view, signal_view])

        iq = np.exp(1j * phase)
        [freqs, magnitude] = compute_fft(iq, fs, n_fft)

        f_min = fc - bw/2
        f_max = fc + bw/2
        mask = (freqs >= f_min) & (freqs <= f_max)

        freqs_plot = freqs[mask]
        magnitude_plot = magnitude[mask]
        freqs_plot_mhz = freqs_plot / 1e6

        # FFT 그래프 갱신
        dpg.set_value("x_fft_axis", [freqs_plot_mhz.min(), freqs_plot_mhz.max()])
        dpg.set_value("y_fft_axis", [min(magnitude_plot), max(magnitude_plot) + 40])
        dpg.set_value("fft_plot_series", [freqs_plot_mhz, magnitude_plot])
        reset_fft_zoom()
        
        f, t, sxxdB = generate_spectrogram(iq, fs)        
        img = spectrogram_to_image(sxxdB, t, f, fc, bw)
        show_image_in_dpg(img)

    except Exception as e:
        print("오류 발생:", e)

def compute_fft(iq_signal, fs, n_fft):
    spectrum = np.fft.fftshift(np.fft.fft(iq_signal, n=n_fft))
    freqs = np.fft.fftshift(np.fft.fftfreq(n_fft, d=1/fs))
    magnitude = 20 * np.log10(np.abs(spectrum))
    return freqs, magnitude

def generate_spectrogram(signal, fs):
    f, t, Sxx = spectrogram(np.real(signal), fs=fs, nperseg=1024, noverlap=1024/2, nfft=1024)
    Sxx_dB = 10 * np.log10(Sxx + 1e-12)
    return f, t, Sxx_dB

def spectrogram_to_image(Sxx_dB, t_spec, f_spec, fc, bw):
    Sxx_dB = Sxx_dB
    fig, ax = plt.subplots(figsize=(10, 2), dpi=1000)
    ax.set_facecolor('#252526')
    
    extent = [t_spec[0], t_spec[-1], f_spec[0], f_spec[-1]]
    im = ax.imshow(Sxx_dB, aspect='auto', extent=extent, origin='lower', cmap='jet')

    bw = 10 * bw
    ax.set_xlabel("Frequency (Hz)", color='black')

    ax.set_ylim(fc - bw, fc + bw)
    ax.set_ylabel("Time (s)", color='black')
    ax.tick_params(axis='both', colors='black')

    # 컬러바 추가
    cbar = plt.colorbar(im, ax=ax)
    cbar.set_label("Magnitude (dB)", color='black')
    cbar.ax.yaxis.set_tick_params(color='black')
    
    plt.tight_layout()
    buf = io.BytesIO()
    plt.savefig(
        buf,
        format='png',
        dpi=1000,
        bbox_inches=None,         # ← tight 설정 끔
        pad_inches=0.5
    )
    buf.seek(0)
    image = Image.open(buf)
    plt.close(fig)  # ← 메모리 누수 방지
    return image

def show_image_in_dpg(pil_image):
    image_data = pil_image.convert("RGBA").tobytes()
    width, height = pil_image.size
    with dpg.texture_registry(show=False):
        if dpg.does_item_exist("spec_texture"):
            dpg.delete_item("spec_texture")
        dpg.add_static_texture(width, height, image_data, tag="spec_texture")

    target_width = 1300
    target_height = 300

    if not dpg.does_item_exist("spec_image"):
        dpg.add_image("spec_texture", width=target_width, height=target_height, tag="spec_image", parent="spec_plot")
    else:
        dpg.configure_item("spec_image", texture_tag="spec_texture", width=target_width, height=target_height)

def reset_fft_zoom():
    dpg.fit_axis_data("x_fft_axis")
    dpg.fit_axis_data("y_fft_axis")

def FreqStepSubject(freq):

    if freq < 999999:
        return freq / 1e3, "kHz"
    elif freq < 999999999:
        return freq / 1e6, "MHz"
    else:
        return freq / 1e9, "GHz"

def loadDatHeaderPrint(datHedaer):
    #print(datHedaer['tuner_freq_low'])
    #print(datHedaer['tuner_freq_high'])
    print(datHedaer['tuner_freq_high'] << 32) | datHedaer['tuner_freq_low']
    print(datHedaer['band_width'])
    print(datHedaer['sample_rate'])
    print(datHedaer['decimation'])
    print(datHedaer['interpolation'])
    print(datHedaer['time_stamp'])
    print(datHedaer['big_time_stamp'])
    print(datHedaer['data_block_count'])
    print(datHedaer['data_block_length'])

def file_selected_callback(sender, app_data):
    global dat_file_path_name
    dat_file_path_name = app_data['file_path_name']
    dpg.set_value("file_path_text", f"select file: {dat_file_path_name}")
    print("선택된 파일 경로:", app_data['file_path_name'])

    datHedaer = dti.readOnlyDatHeader(dat_file_path_name)
    #loadDatHeaderPrint(datHedaer)

    freq = (datHedaer['tuner_freq_high'] << 32) | datHedaer['tuner_freq_low']
    freq, freqStep = FreqStepSubject(freq)
    bwFreq, bwFreqStep = FreqStepSubject(datHedaer['band_width'])
    sampleRate, sampleRateStep = FreqStepSubject(datHedaer['sample_rate'])

    dpg.set_value("dat_frequency_text", f"info frequency: {freq} {freqStep}")
    dpg.set_value("dat_bandwidth_text", f"info Bandwidth: {bwFreq} {bwFreqStep}")
    dpg.set_value("dat_samplerate_text", f"info samplerate: {sampleRate} {sampleRateStep}")
    dpg.set_value("dat_decimation_text", f"info decimation: {datHedaer['decimation']}")
    dpg.show_item("dat_analyze")
    
def bin_file_selected_callback(sender, app_data):
    global bin_file_path_name
    bin_file_path_name = app_data['file_path_name']
    dpg.set_value("file_path_text", f"select file: {bin_file_path_name}")
    print("선택된 파일 경로:", app_data['file_path_name'])
    
    
    

def analyze_dat():
    global dat_file_path_name
    datHedaer = dti.readOnlyDatHeader(dat_file_path_name)
    fc = (datHedaer['tuner_freq_high'] << 32) | datHedaer['tuner_freq_low']
    dat_data_count = datHedaer['data_block_count'] * datHedaer['data_block_length']

    I, Q = dti.makeIQ(dat_file_path_name)
    complex = np.array(I) + 1j * np.array(Q)
    real = np.real(complex)
    print(real)
    realNomarlized = real / np.max(np.abs(real))

    framecount = complex.size / dat_data_count
    print(framecount)

    totalSample = complex.size
    duration = 30.0
    fs = totalSample / duration
    t = np.arange(totalSample) / fs

    t_start = dpg.get_value("t_start")   # μs → s
    t_end = dpg.get_value("t_end") 

    mask = (t >= t_start) & (t <= t_end)
    t_view = t[mask]
    signal_view = realNomarlized[mask]

    #t = np.linspace(0, duration, totalSample)
    
    dpg.set_axis_limits("x_axis", t_view[0], t_view[-1])
    dpg.set_axis_limits("y_axis", -1, 1)
    dpg.set_value("time_plot_series", [t_view, signal_view])


    n_fft = 4096
    complex /= np.max(np.abs(complex))
    n_fft = min(n_fft, len(complex))
    print(n_fft)
    print("IQ abs range:", np.min(np.abs(complex)), np.max(np.abs(complex)), np.mean(np.abs(complex)))
    bw = datHedaer['band_width']
    [freqs, magnitude] = compute_fft(complex, fs, n_fft)

    freqs = freqs + fc
    f_min = fc - bw
    f_max = fc + bw
    mask = (freqs >= f_min) & (freqs <= f_max)
    
    freqs_plot = freqs[mask]
    magnitude_plot = magnitude[mask] - 107
    freqs_plot_mhz = freqs_plot / 1e6
    
    # FFT 그래프 갱신
    dpg.set_axis_limits("x_fft_axis", freqs_plot_mhz.min(), freqs_plot_mhz.max())
    dpg.set_axis_limits("y_fft_axis", min(magnitude_plot), max(magnitude_plot) + 20)
    dpg.set_value("fft_plot_series", [freqs_plot_mhz, magnitude_plot])
        

def analyze_bin():
    # 간단하게 FFT 부터 해보자
    global bin_file_path_name
    
    # 추후 bin to iq 클래스를 하나 만들 필요가 있어 보인다.
    # 헤더 28byte
    # 1 shot을 저장 한거를 읽으니까 128 * 1024 샘플
    # short * (I, Q) = 2 * 2
    
    HEADER_SIZE = 28
    BODY_SIZE = 512 * 1024

    body_list = []

    with open(bin_file_path_name, "rb") as f:
        while True:
            f.seek(HEADER_SIZE, 1)  # 현재 위치에서 28바이트 건너뜀

            body = f.read(BODY_SIZE)

            if len(body) < BODY_SIZE:
                break

            body_list.append(np.frombuffer(body, dtype=np.int16))

    data = np.concatenate(body_list)
    I = np.array(data[::2])
    Q = np.array(data[1::2])


    complex = I + 1j * Q
    complexNomalize =  complex / np.max(np.abs(complex))
    [freqs, magnitude] = compute_fft(complexNomalize, 32 * 1000000, 1024*1024)
    
    fc = 100000000
    bw = 30000000
    
    freqs = freqs + fc
    f_min = fc - bw
    f_max = fc + bw
    mask = (freqs >= f_min) & (freqs <= f_max)
    
    freqs_plot = freqs[mask]
    magnitude_plot = magnitude[mask] - 107
    freqs_plot_mhz = freqs_plot / 1e6
    
    # FFT 그래프 갱신
    dpg.set_axis_limits("x_fft_axis", freqs_plot_mhz.min(), freqs_plot_mhz.max())
    dpg.set_axis_limits("y_fft_axis", min(magnitude_plot), max(magnitude_plot) + 20)
    dpg.set_value("fft_plot_series", [freqs_plot_mhz, magnitude_plot])
    
    
    targetFreq = 7.7 * MHz
    n = np.arange(len(complex))
    
    NcoPhase = 2 * np.pi * targetFreq * n / (32 * MHz)
    NCO = np.exp(-1j * NcoPhase)
    
    Fs = 32e6
    result = complex
    if True:
        result = complex * NCO;
    else:
        N = 128 * 1024 * 1024
        f_sig = 100e6
        t = np.arange(N) / Fs
        result = np.exp(1j * 2 * np.pi * f_sig * t)
    
    
    
    time_i = []
    decimation = dpg.get_value("decimation")
    for i in range(decimation):
        print("FS: " + str(Fs))

        cutoff = 250e3

        taps = firwin(64, cutoff, fs=Fs)
        
        useSample = result[0::2]
        useTaps = taps[0::2]
        
        #filtered = lfilter(taps, 1.0, result)
        filtered = lfilter(useTaps, 1.0, useSample)
        result = filtered[::2]
        
        [freqs, magnitude] = compute_fft(filtered, Fs, 1024*1024)
        
        
        freqs_plot = freqs
        magnitude_plot = magnitude - 107
        freqs_plot_mhz = freqs_plot
        
        
        dpg.set_axis_limits("bin_x_fft_axis", freqs_plot_mhz.min(), freqs_plot_mhz.max())
        dpg.set_axis_limits("bin_y_fft_axis", min(magnitude_plot), max(magnitude_plot) + 20)
        dpg.set_value("bin_fft_plot_series", [freqs_plot_mhz, magnitude_plot])
        
        # 복소 신호 메모리 재배열 
        time_i = np.ascontiguousarray(filtered.real)
        Fs = Fs / 2
    
    
    if decimation >= 6:
        ran = dpg.get_value("timeIQLen") 
        print("DDC IQ Print: " + str(len(time_i)))
        x = np.arange(ran).tolist()
        y = time_i[:ran].astype(float).tolist()
        dpg.set_value("time_plot_series",[x, y])
        dpg.fit_axis_data("x_axis")
        dpg.fit_axis_data("y_axis")
    

# GUI 구성
dpg.create_context()
with dpg.window(tag="Primary Window", label="FSK Modulation Generator", width=1880, height=1050):
    with dpg.group(horizontal=True):  # ← 수평 분할 시작
        with dpg.child_window(width=600, height=1000, border=True):
            dpg.add_text("Load dat File")
            dpg.add_button(label="File Load", callback=lambda: dpg.show_item("file_dialog_id"))
            dpg.add_spacer(height=10)
            dpg.add_text("not selected file", tag="file_path_text")
            dpg.add_text("not info frequency", tag="dat_frequency_text")
            dpg.add_text("not info Bandwidth", tag="dat_bandwidth_text")
            dpg.add_text("not info samplerate", tag="dat_samplerate_text")
            dpg.add_text("not info decimation", tag="dat_decimation_text")
            dpg.add_button(label="dat file analyze", tag="dat_analyze", show=False, callback=analyze_dat)
            
            with dpg.file_dialog(directory_selector=False, show=False, callback=file_selected_callback, tag="file_dialog_id", 
                                 default_path="./Data", width=700, height=600):
                
                dpg.add_file_extension(".dat", color=(150, 255, 150, 255))
                dpg.add_file_extension(".wav", color=(255, 255, 0, 255))
                dpg.add_file_extension(".bin", color=(255, 0, 0, 255))
                dpg.add_file_extension(".*")


            dpg.add_separator()
            dpg.add_text("Enter FSK Parameters:")
            dpg.add_input_float(label="Carrier Frequency (MHz)", default_value=150.0, tag="fc")
            dpg.add_input_float(label="Frequency Deviation (kHz)", default_value=3.0, tag="fdev")
            dpg.add_input_int(label="Bitrate (bps)", default_value=4800, tag="bitrate")
            dpg.add_input_int(label="Number of Bits", default_value=2, tag="n_bits")
            dpg.add_separator()

            dpg.add_text("Time Range for Display (μs):")
            dpg.add_input_float(label="Start Time (μs)", default_value=0.0, min_value=0.0, tag="t_start")
            dpg.add_input_float(label="End Time (μs)", default_value=3.0, min_value=0.1, tag="t_end")
            dpg.add_separator()

            dpg.add_text("FFT Size: ")
            dpg.add_input_int(label="FFT Size (N)", default_value=1048576, tag="n_fft")
            dpg.add_input_float(label="Analysis Bandwidth (MHz)", default_value=1.0, tag="bw")
            dpg.add_separator()

            dpg.add_button(label="Generate FSK Signal", callback=generate_fsk)
            dpg.add_button(label="Reset Zoom", callback=reset_fft_zoom)

                        

            dpg.add_button(label="Bin File Load", callback=lambda: dpg.show_item("bin_file_dialog_id"))
            with dpg.file_dialog(directory_selector=False, show=False, callback=bin_file_selected_callback, tag="bin_file_dialog_id", 
                                 default_path="./Data", width=700, height=600):
                dpg.add_file_extension(".dat", color=(150, 255, 150, 255))
                dpg.add_file_extension(".wav", color=(255, 255, 0, 255))
                dpg.add_file_extension(".bin", color=(255, 0, 0, 255))
                dpg.add_file_extension(".*")
            dpg.add_input_int(label="decimation number", default_value=3, tag="decimation")
            dpg.add_input_int(label="time IQ Length", default_value=1024, tag="timeIQLen")
            dpg.add_button(label="bin file analyze", tag="bin_analyze", show=True, callback=analyze_bin)

        with dpg.child_window(width=1250, height=1000, border=True):
            with dpg.plot(label="Signal Plot", height=300, width=1250):
                dpg.add_plot_axis(dpg.mvXAxis, label="Time (s)", tag="x_axis")
                with dpg.plot_axis(dpg.mvYAxis, label="Amplitude", tag="y_axis"):
                    dpg.add_line_series([], [], label="", tag="time_plot_series")

            # FFT 스펙트럼 플롯
            with dpg.plot(label="FFT Spectrum", height=300, width=1250):
                dpg.add_plot_axis(dpg.mvXAxis, label="Frequency (MHz)", tag="x_fft_axis")
                with dpg.plot_axis(dpg.mvYAxis, label="Magnitude (dB)", tag="y_fft_axis"):
                    dpg.add_line_series([], [], tag="fft_plot_series")

            with dpg.plot(label="Bin FFT Spectrum", height=300, width=1250):
                dpg.add_plot_axis(dpg.mvXAxis, label="Frequency (MHz)", tag="bin_x_fft_axis")
                with dpg.plot_axis(dpg.mvYAxis, label="Magnitude (dB)", tag="bin_y_fft_axis"):
                    dpg.add_line_series([], [], tag="bin_fft_plot_series")

            #dpg.add_text("Spectrogram")
            #with dpg.child_window(width=1250, height=320, tag="spec_plot"):
                #pass  # 이미지가 여기에 추가됨




'''
import numpy as np
import matplotlib.pyplot as plt

# 시간 축 (0 ~ 2π)
t = np.linspace(0, 2 * np.pi, 500)

# I: In-phase = sin(t)
# Q: Quadrature = cos(t) = sin(t + π/2)
I = np.sin(t)
Q = np.cos(t)

# 그래프 그리기
plt.figure(figsize=(10, 4))
plt.plot(t, I, label='I (In-phase)', color='blue', linewidth=2)
plt.plot(t, Q, label='Q (Quadrature)', color='orange', linewidth=2)

# 그래프 설정
plt.title('I/Q Signals with 90° Phase Difference')
plt.xlabel('Time')
plt.ylabel('Amplitude')
plt.legend()
plt.grid(True)
plt.tight_layout()
plt.show()
'''








# 실행 루프 설정
dpg.create_viewport(title="Signal Analayzer", width=1880, height=1050)
dpg.setup_dearpygui()
dpg.show_viewport()
dpg.set_primary_window("Primary Window", True)
dpg.start_dearpygui()
dpg.destroy_context()
