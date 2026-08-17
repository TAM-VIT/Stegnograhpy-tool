from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from routes import encode, decode, detect, logs
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse



app = FastAPI(title="Steganography Tool API", version="1.0.0")

# This allows your React frontend (running on a different port) to talk to this backend.
# Without CORS, the browser would block all requests from the frontend.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # React dev server ports
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register all the route groups
app.include_router(encode.router, prefix="/api/encode", tags=["Encode"])
app.include_router(decode.router, prefix="/api/decode", tags=["Decode"])
app.include_router(detect.router, prefix="/api/detect", tags=["Detect"])
app.include_router(logs.router,   prefix="/api/logs",   tags=["Logs"])


@app.get("/")
def serve_frontend():
    return FileResponse("index.html")
@app.get("/ui")
def serve_frontend():
    return FileResponse("index.html")