import base64

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.client import get_next_asset_id
from app.dependencies.auth import get_current_user
from app.dependencies.session import get_db
from app.models.agency import Agency
from app.models.project import Project
from app.models.user import User
from app.schemas.assets import AssetType, AssetUploadResponseSchema, AssetUploadSchema
from app.tasks.assemble import upload_asset
from app.managers.minio_manager import get_minio_client
from app.managers.mongodb_manager import get_mongo_manager   # adjust to your real name
from app.schemas.assets import AssetFormat, AssetResponseSchema, AssetUrlResponseSchema
from app.tasks.assemble import ASSETS_COLLECTION, BUCKET_NAME, upload_asset

# Largest file we accept, in bytes (10 MB)
MAX_FILE_SIZE = 10 * 1024 * 1024

router = APIRouter(prefix="/assets", tags=["assets"])


@router.post(
    "/upload",
    response_model=AssetUploadResponseSchema,
    status_code=status.HTTP_202_ACCEPTED,  # "accepted": work continues in the background
)
def upload_asset_endpoint(
        file: UploadFile = File(...),                # the uploaded image (multipart part)
        agency_id: int = Form(...),                  # plain text form fields
        project_id: int = Form(...),
        asset_type: AssetType = Form(...),
        db: Session = Depends(get_db),               # database session
        current_user: User = Depends(get_current_user),  # authenticated user from the JWT
):
    """Validate an upload and queue it for background processing.

    The endpoint only checks and packages the request. The heavy work
    (Pillow formats, MinIO upload, Mongo metadata) runs in the Celery
    worker, so the client gets an answer immediately.

    Returns 202 with the new asset id. Errors:
      422 - invalid input (e.g. content type does not match the asset type)
      404 - agency or project not found, or not owned by the current user
      413 - file larger than MAX_FILE_SIZE
    """
    # 1. Validate the input. The schema checks the content type against the asset type.
    try:
        payload = AssetUploadSchema(
            agency_id=agency_id,
            project_id=project_id,
            asset_type=asset_type,
            filename=file.filename or "",            # "or" guards against None
            content_type=file.content_type or "",
        )
    except ValidationError as err:
        # Send only the readable messages, the raw error objects are not JSON-friendly
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=[e["msg"] for e in err.errors()],
        )

    # 2. Ownership check: the agency must belong to the logged-in user.
    #    404 for both "missing" and "not yours", so we don't leak which ids exist.
    agency = db.scalars(
        select(Agency).where(
            Agency.id == payload.agency_id,
            Agency.user_id == current_user.id,
        )
    ).first()
    if agency is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Agency not found")

    # 3. The project must belong to that agency.
    project = db.scalars(
        select(Project).where(
            Project.id == payload.project_id,
            Project.agency_id == agency.id,
        )
    ).first()
    if project is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Project not found")

    # 4. Read the file, but never more than the limit + 1 byte.
    #    If we get that extra byte, the file is too big and we stop here.
    data = file.file.read(MAX_FILE_SIZE + 1)
    if len(data) > MAX_FILE_SIZE:
        raise HTTPException(
            status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="File is too large",
        )

    # 5. Get a unique asset id from the Redis counter, so we can return it now
    asset_id = get_next_asset_id()

    # 6. Queue the background task. Every argument must be JSON-serialisable,
    #    so the enum becomes its string value and the bytes become a base64 string.
    upload_asset.delay(
        asset_id,
        payload.agency_id,
        payload.project_id,
        payload.asset_type.value,
        payload.filename,
        payload.content_type,
        base64.b64encode(data).decode(),
    )

    # 7. Answer immediately. The files appear in MinIO/Mongo a moment later.
    return AssetUploadResponseSchema(asset_id=asset_id, status="processing")



@router.get("/list", response_model=list[AssetResponseSchema])
def list_assets(
        agency_id: int | None = None,
        project_id: int | None = None,
        db: Session = Depends(get_db),
        current_user: User = Depends(get_current_user),
):
    """List the assets of one agency or one project owned by the current user."""
    # Exactly one filter must be given
    if (agency_id is None) == (project_id is None):
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Provide either agency_id or project_id",
        )

    if agency_id is not None:
        owned = db.scalars(
            select(Agency).where(
                Agency.id == agency_id,
                Agency.user_id == current_user.id,
            )
        ).first()
        query = {"agency_id": agency_id}
        not_found = "Agency not found"
    else:
        # Project -> Agency -> User: the project counts only if its agency is the user's
        owned = db.scalars(
            select(Project)
            .join(Agency)
            .where(
                Project.id == project_id,
                Agency.user_id == current_user.id,
            )
        ).first()
        query = {"project_id": project_id}
        not_found = "Project not found"

    if owned is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=not_found)

    return get_mongo_manager().find(ASSETS_COLLECTION, query)


@router.get("/{asset_id}/url", response_model=AssetUrlResponseSchema)
def get_asset_url(
        asset_id: int,
        format: AssetFormat,
        db: Session = Depends(get_db),
        current_user: User = Depends(get_current_user),
):
    """Return a temporary download URL for one format of an asset."""
    # 1. Find the asset's metadata document
    documents = get_mongo_manager().find(ASSETS_COLLECTION, {"asset_id": asset_id})
    if not documents:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Asset not found")
    document = documents[0]

    # 2. Ownership: the asset's agency must belong to the current user
    agency = db.scalars(
        select(Agency).where(
            Agency.id == document["agency_id"],
            Agency.user_id == current_user.id,
        )
    ).first()
    if agency is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Asset not found")

    # 3. The requested format must actually have been stored
    object_name = f"{asset_id}/{format.value}"
    if object_name not in document["formats"]:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Format not found")

    # 4. Sign the URL for the browser-reachable address
    url = get_minio_client().get_url(BUCKET_NAME, object_name)
    return AssetUrlResponseSchema(url=url)