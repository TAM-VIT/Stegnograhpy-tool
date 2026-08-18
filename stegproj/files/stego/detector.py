import os
os.environ["TF_CPP_MIN_LOG_LEVEL"] = "3"

import numpy as np
import keras
import io
from PIL import Image

MODEL_PATH = r"C:\stegproj\files\models\best_stego_model.h5"

print("Loading detection model...")
model = keras.saving.load_model(MODEL_PATH)
print("Detection model ready.")


def detect_stego(image_bytes: bytes) -> dict:
    img = Image.open(io.BytesIO(image_bytes)).convert("RGB").resize((512, 512))
    arr = np.array(img) / 255.0
    arr = np.expand_dims(arr, axis=0)

    score = float(model.predict(arr, verbose=0)[0][0])

    if score > 0.5:
        return {
            "is_stego":   True,
            "confidence": round(score * 100, 2),
            "label":      "STEGANOGRAPHY DETECTED"
        }
    else:
        return {
            "is_stego":   False,
            "confidence": round((1 - score) * 100, 2),
            "label":      "CLEAN IMAGE"
        }