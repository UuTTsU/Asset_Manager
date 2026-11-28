import base64
from datetime import datetime, timezone
from io import BytesIO

from app.core.celery_app import celery_app
from app.managers.minio_manager import get_minio_client
from app.managers.mongodb_manager import get_mongo_manager

BUCKET_NAME = "assets"
ASSETS_COLLECTION = "assets"


@celery_app.task
def ping() -> str:
    print("pong from worker")
    return "pong"


@celery_app.task
def upload_asset(
        asset_id: int,
        agency_id: int,
        project_id: int,
        asset_type: str,
        filename: str,
        content_type: str,
        file_b64: str,
) -> int:
    minio = get_minio_client()
    mongo = get_mongo_manager()

    stream = BytesIO(base64.b64decode(file_b64))

    object_names = minio.upload_image_formats(
        bucket_name=BUCKET_NAME,
        asset_id=asset_id,
        data=stream,
        content_type=content_type,
    )

    mongo.insert(
        ASSETS_COLLECTION,
        {
            "asset_id": asset_id,
            "agency_id": agency_id,
            "project_id": project_id,
            "asset_type": asset_type,
            "filename": filename,
            "content_type": content_type,
            "formats": object_names,
            "created_at": datetime.now(timezone.utc),
        },
    )
    return asset_id