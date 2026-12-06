# Steganography Tool - TAM Project Cycle - Proj 5

A web app for hiding secret text inside images, extracting it again, and checking whether an image is likely to contain hidden data. It has a FastAPI backend, a single-page HTML/JS frontend, a Keras CNN for steganalysis, and MongoDB Atlas for logging activity.

## Features

- **Encode:** hide a text message in an image. The message is XOR-encrypted with a key and then embedded with LSB (least significant bit) steganography. The result downloads as a PNG.
- **Decode:** upload a stego image and the same key to recover the message.
- **Analyse:** a CNN classifies an uploaded image as `STEGANOGRAPHY DETECTED` or `CLEAN IMAGE` and gives a confidence percentage.
- **History:** per-user encode, decode and detect logs with summary counts, stored in MongoDB.
- **Lightweight "login":** the browser generates a random 16-byte hex code and keeps it in `localStorage`. All operations are logged under that code. There are no passwords or server-side accounts.

> The encoding options panel in the UI shows LSB-2, LSB-4, DCT, DWT, "Random Pixel Order" and "Preserve EXIF". These are interface placeholders only. The frontend does not send them to the backend, and the backend implements only the sequential LSB-1 method described below.

## Tech stack

- **Backend:** Python, FastAPI, Uvicorn, python-multipart
- **Image processing:** Pillow, NumPy
- **Detection model:** TensorFlow / Keras (`tensorflow==2.16.1`, `tf-keras`)
- **Database:** MongoDB Atlas via PyMongo, configured with python-dotenv
- **Frontend:** a single `index.html` with plain HTML, CSS and JavaScript, served by FastAPI
- **Deployment config:** `Procfile` and `nixpacks.toml`, for Railway

## Project structure

```
files/
├── main.py                 # FastAPI app: CORS, route registration, serves index.html at / and /ui
├── index.html              # Frontend (Encode / Decode / Analyse / History tabs)
├── requirements.txt
├── Procfile                # web: uvicorn main:app --host 0.0.0.0 --port $PORT
├── nixpacks.toml           # Railway build/start commands
├── db/
│   └── mongo.py            # MongoDB client; collections encode_logs, decode_logs, detect_logs
├── routes/
│   ├── encode.py           # POST /api/encode/
│   ├── decode.py           # POST /api/decode/
│   ├── detect.py           # POST /api/detect/
│   └── logs.py             # GET  /api/logs/{encode,decode,detect,summary}
├── stego/
│   ├── lsb.py              # XOR cipher + LSB encode/decode
│   └── detector.py         # Loads the CNN and runs detection
└── models/
    ├── best_stego_model.keras/   # Keras v3 model (config, metadata, weights)
    ├── best_stego_model.h5       # The same model in H5 format (loaded at runtime)
    └── convert.py                # Rebuilds the architecture, loads the .keras weights, saves the .h5
```

The `stegproj/` folder at the repo root is an older duplicate of `files/`. Use `files/`.

## Setup

Requires Python 3.12 (the committed bytecode was built with CPython 3.12) and a MongoDB connection string, for example from a free MongoDB Atlas cluster.

```bash
git clone https://github.com/TAM-VIT/Stegnograhpy-tool.git
cd Stegnograhpy-tool/files

python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

Create `files/.env`:

```env
MONGO_URI=mongodb+srv://<user>:<password>@<cluster>/?appName=<app>
```

### Required code tweaks for local runs

1. **Model path:** `stego/detector.py` loads the model from a hard-coded Windows path (`C:\stegproj\files\models\best_stego_model.h5`). Change `MODEL_PATH` to the model's location on your machine, for example `models/best_stego_model.h5` when running from `files/`.
2. **API base URL:** `index.html` sends requests to `http://localhost:8000/api`. Change the `API` constant if the backend runs on a different host or port, such as a deployed URL.

## How to run

From inside `files/`:

```bash
uvicorn main:app --reload --port 8000
```

- Open the UI at <http://localhost:8000/> (or `/ui`).
- Interactive API docs are at <http://localhost:8000/docs>.

Run the server from the `files/` directory. `main.py` serves `index.html` by relative path and imports `routes`, `stego` and `db` as top-level packages.

### API

| Method | Endpoint | Form fields / query | Returns |
|---|---|---|---|
| POST | `/api/encode/` | `image` (file), `message`, `key`, `user_code` (optional) | PNG stego image (download) |
| POST | `/api/decode/` | `image` (file), `key`, `user_code` (optional) | `{"message": ...}` |
| POST | `/api/detect/` | `image` (file), `user_code` (optional) | `{"is_stego", "confidence", "label"}` |
| GET | `/api/logs/encode`, `/api/logs/decode`, `/api/logs/detect` | `user_code`, `limit` (default 50) | Log entries, newest first |
| GET | `/api/logs/summary` | `user_code` | Counts: total scans, stego found, clean images, encodes, decodes |

## How it works

### Hiding a message (LSB-1 + XOR), `stego/lsb.py`

1. **Encrypt:** each character of the message is XORed with the repeating key (`chr(ord(c) ^ ord(key[i % len(key)]))`).
2. **Terminate:** the delimiter `<<END>>` is appended to the encrypted text.
3. **Bits:** each character becomes 8 bits (`format(ord(c), "08b")`).
4. **Embed:** the image is converted to RGB. Pixels are read in order, and the R, G and B channels each store one message bit in their least significant bit (`(channel & 0xFE) | bit`). Each pixel holds 3 bits. If the message does not fit, the request fails with "Message is too long to fit inside this image."
5. **Save:** the result is saved as a lossless **PNG**, so the hidden bits survive.

Decoding reads the LSB of every channel in the same order, groups the bits into 8-bit characters, splits at `<<END>>` and XORs the result with the key again. If no delimiter is found, the API returns an error. With a wrong key, the delimiter is still found (it is not encrypted), so the output is garbled text instead of an error.

The XOR step only obscures the message. It is not strong encryption.

### Detecting hidden data (CNN), `stego/detector.py`

- The image is converted to RGB, resized to **512x512**, scaled to `[0, 1]` and passed to the model.
- If the sigmoid output is above 0.5, the result is "STEGANOGRAPHY DETECTED" with confidence = score x 100. Otherwise it is "CLEAN IMAGE" with confidence = (1 - score) x 100.
- **Architecture** (from `models/convert.py` and the saved config):
  - Input 512x512x3, then `RandomFlip`.
  - A non-trainable 3-filter 3x3 `Conv2D` named `SRM_Filter`, a fixed residual filter of the kind used in steganalysis.
  - Three blocks of `Conv2D` (32, 64, 128 filters, ReLU), each followed by `BatchNormalization` and `AveragePooling2D`.
  - `GlobalAveragePooling2D`, then `Dense(128)`, `Dropout(0.2)`, `Dense(64)` and `Dropout(0.2)`.
  - A final `Dense(1, sigmoid)` output.
- The training code and dataset are not included in this repository. Only the trained model files are.

### Logging

Every encode, every decode (successful or failed) and every detect call is written to MongoDB, in database `steganography_db` and collections `encode_logs`, `decode_logs` and `detect_logs`. Each entry has the user code, filename, timestamp and outcome. Message text and keys are not stored, only the message length. The History tab reads these logs through `/api/logs/*`.

## Deployment

`Procfile` and `nixpacks.toml` are set up for Railway. Railway installs from `requirements.txt` and starts the app with `uvicorn main:app --host 0.0.0.0 --port $PORT`. Set the service root to `files/` and provide `MONGO_URI` as an environment variable. The model-path and API-URL tweaks above also apply to a deployment.

## Contributors

- Original project: [Monox4/Stegnograhpy-tool](https://github.com/Monox4/Stegnograhpy-tool)
- [Monox4](https://github.com/Monox4): backend, frontend, detection model and deployment config

Maintained under [TAM-VIT](https://github.com/TAM-VIT) as part of the TAM Project Cycle.
