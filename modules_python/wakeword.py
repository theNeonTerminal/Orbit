import openwakeword
# import sounddevice as sd
import numpy as np
import os

detected = False

modelsDir = os.path.join(os.path.dirname(openwakeword.__file__), "resources", "models")
openwakeword.utils.download_models()
model = openwakeword.Model(
    wakeword_models=[os.path.join(modelsDir, "hey_jarvis_v0.1.onnx")],
    inference_framework = "onnx"
)

# sampleRate = 16 * 1000
# chuckSize = 1280
# print("Listening, tell wake word")
#
# def audioCallback(indata, frames, time, status):
#     audioChunk = (indata[:, 0] * 32767.0).astype(np.float32)
#     prediction = model.predict(audioChunk)
#
#     for wakeWord, score in prediction.items():
#         if score > 0.5: print(f"Wake word detected: {score:.3f}"); detected = True
#         else: detected = False
#
# with sd.InputStream(samplerate=sampleRate, channels=1, callback=audioCallback, blocksize=chuckSize, dtype="float32"): input("Enter to stop")
