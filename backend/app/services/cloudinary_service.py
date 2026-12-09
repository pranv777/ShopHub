import hashlib
import time

from fastapi import HTTPException, status

from app.config import get_settings
from app.schemas import UploadSignatureOut


def build_upload_signature() -> UploadSignatureOut:
    """Sign upload params so the browser can upload straight to Cloudinary.

    The image never touches this server; only the returned URL is stored in the database.
    """
    s = get_settings()
    if not (s.cloudinary_cloud_name and s.cloudinary_api_key and s.cloudinary_api_secret):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Cloudinary is not configured on the server",
        )
    timestamp = int(time.time())
    params = {"folder": s.cloudinary_folder, "timestamp": timestamp}
    to_sign = "&".join(f"{k}={v}" for k, v in sorted(params.items()))
    signature = hashlib.sha1((to_sign + s.cloudinary_api_secret).encode("utf-8")).hexdigest()
    return UploadSignatureOut(
        cloud_name=s.cloudinary_cloud_name,
        api_key=s.cloudinary_api_key,
        timestamp=timestamp,
        folder=s.cloudinary_folder,
        signature=signature,
        upload_url=f"https://api.cloudinary.com/v1_1/{s.cloudinary_cloud_name}/image/upload",
    )
