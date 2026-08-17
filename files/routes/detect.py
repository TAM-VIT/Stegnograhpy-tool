from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from stego.detector import detect_stego
from db.mongo import detect_logs
from datetime import datetime, timezone

router = APIRouter()

@router.post("/")
async def detect(
    image: UploadFile = File(...),
    user_code: str = Form(default="anonymous")
):
    if not image.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="Uploaded file must be an image.")

    image_bytes = await image.read()

    try:
        result = detect_stego(image_bytes)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Model error: {str(e)}")

    detect_logs.insert_one({
        "user_code":  user_code,
        "filename":   image.filename,
        "is_stego":   result["is_stego"],
        "confidence": result["confidence"],
        "label":      result["label"],
        "timestamp":  datetime.now(timezone.utc)
    })

    return result
