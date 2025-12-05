import pyaudio
import sys

class AudioMonitor:
    def __init__(self, rate=16000, channels=1):
        self.p = pyaudio.PyAudio()
        self.stream = None
        self.active = True
        
        try:
            # Open a connection to your speakers
            self.stream = self.p.open(
                format=pyaudio.paInt16, # Our Native Module sends 16-bit PCM
                channels=channels,
                rate=rate,
                output=True,
                frames_per_buffer=480 # Low latency buffer (30ms)
            )
            print("🔊 Audio Monitor Active: Outputting to Speakers")
        except Exception as e:
            print(f"⚠️ Audio Monitor Failed (No speakers?): {e}")
            self.active = False

    def play(self, pcm_bytes):
        if self.active and self.stream:
            try:
                # This writes audio data to the sound card
                self.stream.write(pcm_bytes)
            except Exception:
                pass

    def close(self):
        if self.stream:
            self.stream.stop_stream()
            self.stream.close()
        self.p.terminate()