import numpy as np
import websocket
from fastrtc import Stream

WS_URL = "ws://192.168.1.14:81"
SR = 16000
CHUNK_BYTES = 2400
GAIN = 3

def boost_pcm(pcm: np.ndarray, gain: float = GAIN) -> np.ndarray:
    scaled = pcm.astype(np.float32) * gain
    clipped = np.clip(scaled, -32768.0, 32767.0)
    return clipped.astype(np.int16)

def audio_out():
    buf = bytearray()
    while True:
        ws = websocket.WebSocket()
        try:
            ws.connect(WS_URL, timeout=5)
            while True:
                msg = ws.recv()
                if isinstance(msg, (bytes, bytearray)):
                    buf.extend(msg)
                usable = len(buf) - (len(buf) % 2)
                if usable >= CHUNK_BYTES:
                    raw = bytes(buf[:CHUNK_BYTES])
                    del buf[:CHUNK_BYTES]
                    pcm = np.frombuffer(raw, dtype=np.int16)
                    yield (SR, boost_pcm(pcm, GAIN))
        except Exception:
            buf.clear()
        finally:
            try:
                ws.close()
            except Exception:
                pass

stream = Stream(
    handler=audio_out,
    modality="audio",
    mode="receive",
)

stream.ui.launch()
