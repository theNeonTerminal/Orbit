import threading
from queue import Empty, Full, Queue
import numpy as np
from modules_python.wakeword import model
import websocket
from fastrtc import Stream

WS_URL = "ws://192.168.1.18:81"
SAMPLE_RATE = 16000
CHUNK_BYTES = 2400  # 1200 mono int16 samples
GAIN = 2.5

audio_queue: Queue[tuple[int, np.ndarray]] = Queue(maxsize=200)


def boost(pcm: np.ndarray) -> np.ndarray:
    scaled = pcm.astype(np.float32) * GAIN
    return np.clip(scaled, -32768.0, 32767.0).astype(np.int16)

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
                    pcm = boost(np.frombuffer(raw, dtype=np.int16))
                    try:
                        audio_queue.put_nowait((SAMPLE_RATE, pcm.copy()))
                    except Full:
                        pass
                    yield (SAMPLE_RATE, pcm)
        except Exception:
            buf.clear()
        finally:
            try:
                ws.close()
            except Exception:
                pass

# Main point of interest, others are simply for tapping into the esp32 audio stream
# NOTE: most of the other parts are ai generated becuase i couldnt do i simply myself, this part is written by me
def use_audio(sample_rate: int, pcm: np.ndarray) -> None:
    volume = float(np.sqrt(np.mean((pcm.astype(np.float32) / 32768.0) ** 2)))
    prediction = model.predict(pcm)

    for wakeWord, score in prediction.items():
        if score > 0.5: print(f"Wake word detected: {score:.3f}")

def consumer_loop() -> None:
    while True:
        try:
            sr, pcm = audio_queue.get(timeout=0.5)
        except Empty:
            continue
        use_audio(sr, pcm)

threading.Thread(target=consumer_loop, daemon=True).start()

stream = Stream(handler=audio_out, modality="audio", mode="receive")
stream.ui.launch()
