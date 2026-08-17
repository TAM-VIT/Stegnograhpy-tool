from fastapi import APIRouter, Query
from db.mongo import encode_logs, decode_logs, detect_logs
from bson import ObjectId

router = APIRouter()

def serialize(doc: dict) -> dict:
    doc["_id"] = str(doc["_id"])
    return doc


@router.get("/encode")
def get_encode_logs(user_code: str = Query(default=None), limit: int = 50):
    """Return encode logs, optionally filtered to a specific user's hex code."""
    query = {"user_code": user_code} if user_code else {}
    docs = encode_logs.find(query).sort("timestamp", -1).limit(limit)
    return [serialize(d) for d in docs]


@router.get("/decode")
def get_decode_logs(user_code: str = Query(default=None), limit: int = 50):
    query = {"user_code": user_code} if user_code else {}
    docs = decode_logs.find(query).sort("timestamp", -1).limit(limit)
    return [serialize(d) for d in docs]


@router.get("/detect")
def get_detect_logs(user_code: str = Query(default=None), limit: int = 50):
    query = {"user_code": user_code} if user_code else {}
    docs = detect_logs.find(query).sort("timestamp", -1).limit(limit)
    return [serialize(d) for d in docs]


@router.get("/summary")
def get_summary(user_code: str = Query(default=None)):
    """
    Stats for the History tab summary cards.
    If user_code is provided, counts only that user's operations.
    """
    query = {"user_code": user_code} if user_code else {}

    total_scans   = detect_logs.count_documents(query)
    stego_found   = detect_logs.count_documents({**query, "is_stego": True})
    total_encodes = encode_logs.count_documents(query)
    total_decodes = decode_logs.count_documents(query)

    return {
        "total_scans":   total_scans,
        "stego_found":   stego_found,
        "clean_images":  total_scans - stego_found,
        "total_encodes": total_encodes,
        "total_decodes": total_decodes
    }
