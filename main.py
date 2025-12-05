import base64
import json
import numpy as np
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from audio_monitor import AudioMonitor
from audio_dsp import AudioDSP

app = FastAPI()
monitor = AudioMonitor()
dsp = AudioDSP(target_level=0.25, max_gain=20.0)

@app.websocket("/ws/transcribe")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    print("✅ Client Connected")
    
    # DEFAULT STATE
    state = {
        "agc_enabled": True,
        "rnnoise_enabled": True
    }
    
    try:
        while True:
            message = await websocket.receive_text()
            
            # --- 1. CONFIG HANDLING ---
            if message.startswith('{'):
                try:
                    config = json.loads(message)
                    # Update state with whatever keys were sent
                    state.update(config)
                    print(f"🎛️ DSP UPDATE: AGC={state['agc_enabled']}, RNN={state['rnnoise_enabled']}")
                except:
                    pass
                continue 

            # --- 2. AUDIO HANDLING ---
            try:
                # Decode
                b64_str = message.strip()
                missing_padding = len(b64_str) % 4
                if missing_padding: b64_str += '=' * (4 - missing_padding)
                
                raw_bytes = base64.b64decode(b64_str)
                audio_int16 = np.frombuffer(raw_bytes, dtype=np.int16)
                audio_float32 = audio_int16.astype(np.float32) / 32768.0
                
                # PROCESS WITH FLAGS
                clean_float32 = dsp.process(
                    audio_float32, 
                    enable_rnnoise=state['rnnoise_enabled'],
                    enable_agc=state['agc_enabled']
                )
                
                final_bytes = dsp.float_to_int16_bytes(clean_float32)
                monitor.play(final_bytes)
                
            except Exception as e:
                print(f"⚠️ Error: {e}")
                continue

    except WebSocketDisconnect:
        print("🔴 Client Disconnected")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)