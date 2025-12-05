import numpy as np
import ctypes
from scipy import signal

class AudioDSP:
    def __init__(self, target_level=0.3, max_gain=20.0, silence_gate=0.01):
        # AGC Settings
        self.target_level = target_level
        self.max_gain = max_gain
        self.current_gain = 1.0
        self.silence_gate = silence_gate
        
        # RNNoise Setup
        self.lib = None
        self.st = None
        try:
            self.lib = ctypes.cdll.LoadLibrary("/usr/lib/librnnoise.so")
            self.lib.rnnoise_create.restype = ctypes.c_void_p
            self.lib.rnnoise_process_frame.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_float), ctypes.POINTER(ctypes.c_float)]
            self.lib.rnnoise_destroy.argtypes = [ctypes.c_void_p]
            self.st = self.lib.rnnoise_create(None)
            print("✅ RNNoise Library Loaded")
        except:
            print("⚠️ RNNoise not found. Suppression disabled.")

        # Buffering
        self.chunk_buffer = np.array([], dtype=np.float32)
        self.FRAME_SIZE_16K = 160 
        self.FRAME_SIZE_48K = 480

    def process(self, audio_16k_float, enable_rnnoise=True, enable_agc=True):
        """
        Input: 16kHz Float32 Array
        Flags: Toggle features ON/OFF
        """
        # 1. BUFFERING (Keep this running to prevent timing glitches)
        self.chunk_buffer = np.concatenate((self.chunk_buffer, audio_16k_float))
        num_frames = len(self.chunk_buffer) // self.FRAME_SIZE_16K
        
        if num_frames == 0:
            return np.array([], dtype=np.float32)
            
        process_len = num_frames * self.FRAME_SIZE_16K
        to_process = self.chunk_buffer[:process_len]
        self.chunk_buffer = self.chunk_buffer[process_len:]
        
        clean_output = []

        # 2. PROCESSING LOOP
        for i in range(num_frames):
            frame_16k = to_process[i*self.FRAME_SIZE_16K : (i+1)*self.FRAME_SIZE_16K]
            
            # --- FEATURE 1: RNNOISE ---
            if enable_rnnoise and self.lib:
                # Upsample -> Process -> Downsample
                frame_48k = signal.resample(frame_16k, self.FRAME_SIZE_48K).astype(np.float32)
                out_frame_48k = np.zeros(self.FRAME_SIZE_48K, dtype=np.float32)
                
                p_in = frame_48k.ctypes.data_as(ctypes.POINTER(ctypes.c_float))
                p_out = out_frame_48k.ctypes.data_as(ctypes.POINTER(ctypes.c_float))
                
                self.lib.rnnoise_process_frame(self.st, p_out, p_in)
                
                clean_frame_16k = signal.resample(out_frame_48k, self.FRAME_SIZE_16K)
                clean_output.append(clean_frame_16k)
            else:
                # Passthrough if OFF
                clean_output.append(frame_16k)
                
        processed_audio = np.concatenate(clean_output)

        # --- FEATURE 2: AGC (Smart Boost) ---
        if enable_agc:
            chunk_rms = np.sqrt(np.mean(processed_audio**2)) + 1e-6
            
            # Silence Gate logic
            if chunk_rms < self.silence_gate:
                needed_gain = 1.0 # Don't boost silence
            else:
                needed_gain = self.target_level / chunk_rms
            
            if needed_gain > self.max_gain: needed_gain = self.max_gain
            
            # Smooth transition
            self.current_gain = 0.90 * self.current_gain + 0.10 * needed_gain
            
            final_audio = processed_audio * self.current_gain
        else:
            # Passthrough if OFF
            final_audio = processed_audio

        return np.clip(final_audio, -1.0, 1.0)

    def float_to_int16_bytes(self, audio_float32):
        if len(audio_float32) == 0: return b""
        return (audio_float32 * 32767).astype(np.int16).tobytes()

    def close(self):
        if self.lib: self.lib.rnnoise_destroy(self.st)