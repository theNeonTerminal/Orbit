import json
import os
import threading
import time
from urllib.parse import urlencode

import websocket


API_KEY = os.environ["ASSEMBLYAI_API_KEY"]

ESP32_URL = "ws://192.168.1.18:81/"

SAMPLE_RATE = 16000

CONNECTION_PARAMS = {
    "speech_model": "assemblyai-stt-3-7-realtime-agent",
    "encoding": "pcm_s16le",
    "sample_rate": SAMPLE_RATE,
}

API_ENDPOINT = (
    "wss://streaming.assemblyai.com/v3/ws?"
    + urlencode(CONNECTION_PARAMS)
)


def transcribe_radio(duration=25):
    """
    Stream ESP32 audio to AssemblyAI for a specified duration.

    Args:
        duration (float): Recording duration in seconds.

    Returns:
        str: Complete transcribed text.
    """

    transcript_parts = []

    finished = threading.Event()
    errors = []

    esp_ws = None
    esp_thread = None

    ws = None

    def on_open(ws):

        def stream_audio():

            nonlocal esp_ws

            try:
                print("[ESP32] Connecting...")

                esp_ws = websocket.create_connection(
                    ESP32_URL,
                    timeout=10
                )

                print("[ESP32] Connected!")

                deadline = time.monotonic() + duration

                while (
                    not finished.is_set()
                    and time.monotonic() < deadline
                ):

                    chunk = esp_ws.recv()

                    if isinstance(chunk, bytes):
                        ws.send(
                            chunk,
                            opcode=websocket.ABNF.OPCODE_BINARY
                        )

                    elif isinstance(chunk, str):
                        print("[ESP32] Message:", chunk)

                print("[ESP32] Streaming completed.")

            except Exception as e:
                errors.append(f"ESP32: {e}")
                print("[ESP32] ERROR:", e)

            finally:

                if esp_ws:
                    esp_ws.close()

                # Finalize the AssemblyAI transcription.
                if ws.sock and ws.sock.connected:
                    ws.send(json.dumps({
                        "type": "Terminate"
                    }))

        nonlocal esp_thread

        esp_thread = threading.Thread(
            target=stream_audio,
            daemon=True
        )

        esp_thread.start()

    def on_message(ws, message):

        try:
            data = json.loads(message)

            if data.get("type") == "Turn":

                text = data.get("transcript", "")

                if text and data.get("end_of_turn"):
                    transcript_parts.append(text)

        except Exception as e:
            errors.append(f"Message parsing: {e}")

    def on_error(ws, error):

        errors.append(f"AssemblyAI: {error}")
        print("[ASSEMBLYAI] ERROR:", error)

        finished.set()

    def on_close(ws, status, message):

        print("[ASSEMBLYAI] Disconnected.")

        finished.set()

    ws = websocket.WebSocketApp(
        API_ENDPOINT,
        header={
            "Authorization": API_KEY
        },
        on_open=on_open,
        on_message=on_message,
        on_error=on_error,
        on_close=on_close
    )

    try:

        print(f"Starting transcription for {duration} seconds...")

        # Blocking call: returns when WebSocket closes.
        ws.run_forever(
            ping_interval=20,
            ping_timeout=10
        )

    except KeyboardInterrupt:

        print("\nInterrupted.")

    finally:

        finished.set()

        if esp_ws:
            esp_ws.close()

        if esp_thread and esp_thread.is_alive():
            esp_thread.join(timeout=3)

        if ws.sock and ws.sock.connected:
            ws.close()

    if errors:
        print("[WARNING]", errors)

    return " ".join(transcript_parts)


# ================= EXAMPLE USAGE =================

if __name__ == "__main__":

    result = transcribe_radio(duration=25)

    print("\n\n========== COMPLETE TRANSCRIPT ==========\n")
    print(result)
    print("\n==========================================")
