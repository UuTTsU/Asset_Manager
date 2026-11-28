from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field, model_validator


class AssetType(str, Enum):
    IMAGE = "image"


ALLOWED_CONTENT_TYPES: dict[AssetType, set[str]] = {
    AssetType.IMAGE: {"image/jpeg", "image/png", "image/webp"},
}
class AssetUploadSchema(BaseModel):
    class AssetUploadSchema(BaseModel):
        agency_id: int = Field(gt=0)
        project_id: int = Field(gt=0)
        asset_type: AssetType
        filename: str = Field(min_length=1, max_length=255)
        content_type: str

        @model_validator(mode="after")
        def content_type_matches_asset_type(self):
            allowed = ALLOWED_CONTENT_TYPES[self.asset_type]
            if self.content_type not in allowed:
                raise ValueError(
                    f"content type '{self.content_type}' is not allowed "
                    f"for asset type '{self.asset_type.value}'"
                )
            return self


class AssetUploadResponseSchema(BaseModel):
    asset_id: int
    status: str


class AssetFormat(str, Enum):
    BASE = "base"
    VERTICAL = "vertical"
    LANDSCAPE = "landscape"
    SQUARE = "square"
    PORTRAIT = "portrait"


class AssetResponseSchema(BaseModel):
    asset_id: int
    agency_id: int
    project_id: int
    asset_type: str
    filename: str
    content_type: str
    formats: list[str]
    created_at: datetime


class AssetUrlResponseSchema(BaseModel):
    url: str

