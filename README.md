# acadz-audio-server

Small FastAPI WebSocket server that accepts base64-encoded raw audio frames, runs optional RNNoise denoising and AGC DSP, and plays audio back locally. The WebSocket endpoint is `/ws/transcribe`.

Files of interest
- `main.py` — WebSocket server and audio processing loop
- `audio_dsp.py` — DSP wrapper (RNNoise / AGC integration)
- `audio_monitor.py` — local playback helper
- `requirements.txt` — Python runtime dependencies

Quick start (Windows)

1. Install Python
- Install Python 3.8+ from https://www.python.org/ and make sure `python` and `pip` are on PATH.

2. Create and activate a virtual environment (PowerShell)
- python -m venv .venv
- .\.venv\Scripts\Activate.ps1

Or (cmd.exe)
- python -m venv .venv
- .\.venv\Scripts\activate.bat

3. Install Python dependencies
- pip install -r requirements.txt

Notes about PyAudio on Windows

PyAudio depends on PortAudio. On Windows it's easiest to either install a prebuilt wheel or use `pipwin`:

Option A — pipwin (recommended when using pip on Windows)
1. pip install pipwin
2. pipwin install pyaudio

Option B — Wheel from Christoph Gohlke
1. Visit https://www.lfd.uci.edu/~gohlke/pythonlibs/ and download the matching `PyAudio‑*.whl` for your Python version/architecture.
2. pip install path\to\PyAudio‑...whl

If you try `pip install pyaudio` and it fails, use one of the two options above or install the Visual C++ Build Tools and PortAudio development headers first.

Notes about RNNoise on Windows

There are two practical approaches:

A — Try the PyPI wrapper (fastest)
- pip install rnnoise
- If this exposes a Python binding for RNNoise it should be usable directly from your DSP wrapper. If your `audio_dsp.py` already expects a specific binding, prefer the binding that file uses.

B — Use WSL2 or build RNNoise and use a Python binding (recommended if you need the native library)
1. Install WSL2 (Ubuntu) from Microsoft Store and open a WSL shell.
2. In WSL install prerequisites: `sudo apt update && sudo apt install -y build-essential git autoconf automake libtool python3-venv python3-pip`.
3. Clone and build RNNoise:
   - git clone https://gitlab.xiph.org/xiph/rnnoise.git
   - cd rnnoise
   - ./autogen.sh && ./configure && make
   - This will produce `librnnoise.a` and `librnnoise.so` (on Linux).
4. From WSL you can run your server (recommended) and point your Python wrapper at the built library. Alternatively, build RNNoise on native Windows using MSYS2/MinGW or Visual Studio toolchain — that process is more involved.

Tips
- Running the Python server inside WSL2 is usually the simplest route to get RNNoise working on Windows without wrestling with MSVC build toolchains.
- If your `audio_dsp.py` expects a particular library or symbol name, inspect that file and adapt the binding/build accordingly.

Running the server

From your project root (zsh / Linux / WSL):
- python -m venv .venv
- source .venv/bin/activate
- pip install -r requirements.txt
- uvicorn main:app --reload --host 0.0.0.0 --port 8000

WebSocket usage
- Connect to `ws://<host>:8000/ws/transcribe`.
- The server expects base64-encoded raw audio bytes representing little-endian 16-bit signed PCM samples (mono). The server converts to float32 internally.
- You may optionally send a small JSON message to toggle DSP flags before sending audio frames, e.g.:
  {"agc_enabled": false}
  {"rnnoise_enabled": true}

Requirements
- See `requirements.txt` for the Python packages used by this project.

Troubleshooting
- If audio playback fails on Windows, ensure that `PyAudio` is installed correctly and that your default audio device is available.
- If RNNoise import fails, prefer running the server inside WSL2 or install a prebuilt binding if available.
