import time
import numpy as np
import websocket

# Importing modules
from modules_python.stt import transcribe_radio
from modules_python.wakeword import model

WS_URL = "ws://192.168.1.18:81"
SAMPLE_RATE = 16000
CHUNK_BYTES = 2400  # 1200 mono int16 samples
GAIN = 1
RECONNECT_DELAY = 2.0

lastTriggerTime = 0.0
cooldown = 2.5

def boost(pcm: np.ndarray) -> np.ndarray:
    if GAIN == 1:
        return pcm
    scaled = pcm.astype(np.float32) * GAIN
    return np.clip(scaled, -32768.0, 32767.0).astype(np.int16)

def use_audio(sample_rate: int, pcm: np.ndarray) -> None:
    global lastTriggerTime
    if time.monotonic() - lastTriggerTime < cooldown: return False

    prediction = model.predict(pcm)
    for wake_word, score in prediction.items():
        if score > 0.5:
            print(f"Wake word '{wake_word}' detected: {score:.3f}")
            # text = transcribe_radio(duration=10)
            lastTriggerTime = time.monotonic()
            model.reset()
            print(text)


def listen_forever() -> None:
    buf = bytearray()

    while True:
        ws = websocket.WebSocket()
        try:
            print(f"Connecting to {WS_URL}...")
            ws.connect(WS_URL, timeout=5)
            ws.settimeout(5.0)  # Prevents ws.recv() from hanging forever
            print("Connected. Listening for wake word...")

            triggered = False
            while not triggered:
                msg = ws.recv()
                if isinstance(msg, (bytes, bytearray)):
                    buf.extend(msg)

                while len(buf) >= CHUNK_BYTES:
                    raw = bytes(buf[:CHUNK_BYTES])
                    del buf[:CHUNK_BYTES]

                    pcm = boost(np.frombuffer(raw, dtype=np.int16))
                    if use_audio(SAMPLE_RATE, pcm):
                        triggered = True
                        break

            # Release the ESP32 socket before transcribe_radio opens its own
            ws.close()
            buf.clear()

            if triggered:
                text = transcribe_radio(duration=10)
                print(text)

        except KeyboardInterrupt:
            print("\nStopping...")
            break
        except Exception as e:
            print(f"Connection lost ({e}). Reconnecting in {RECONNECT_DELAY}s...")
            buf.clear()
            time.sleep(RECONNECT_DELAY)
        finally:
            try:
                ws.close()
            except Exception:
                pass

if __name__ == "__main__":
    listen_forever()
