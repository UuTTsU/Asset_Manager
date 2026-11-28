from datetime import timedelta
from typing import BinaryIO
from app.core.config import Settings
from minio import Minio, S3Error
from app.managers.image_transformation import ImageTransformations



class MinioManager:
    def __init__(self, settings: Settings):
        endpoint = f"{settings.minio_host}:{settings.minio_port}"
        self._client = Minio(
            endpoint=endpoint,
            access_key=settings.minio_root_user,
            secret_key=settings.minio_root_password,
            secure=False,
        )
        self._public_client = Minio(
            endpoint=settings.minio_public_endpoint,
            access_key=settings.minio_root_user,
            secret_key=settings.minio_root_password,
            secure=False,
            region="us-east-1",
        )
        self._operations = {
            "base": ImageTransformations.base,
            "landscape": ImageTransformations.landscape,
            "square": ImageTransformations.square,
            "vertical": ImageTransformations.vertical,
            "portrait": ImageTransformations.portrait,
        }

    def _ensure_bucket(self, bucket_name: str) -> None:
        if self._client.bucket_exists(bucket_name):
            return
        try:
            self._client.make_bucket(bucket_name)
        except S3Error as err:
            if err.code not in {"BucketAlreadyOwnedByYou", "BucketAlreadyExists"}:
                raise

    def upload(
            self,
            bucket_name: str,
            object_name: str,
            data: BinaryIO,
            length: int,
            content_type: str = "application/octet-stream",
    ) -> str:
        self._ensure_bucket(bucket_name)
        self._client.put_object(
            bucket_name=bucket_name,
            object_name=object_name,
            data=data,
            length=length,
            content_type=content_type,
        )
        return object_name

    def upload_image_formats(
                     self,
                     bucket_name: str,
                     asset_id: int|str,
                     data: BinaryIO,
                     content_type: str

                     ) -> list[str]:
        stored_names = []
        for format_name, transform in self._operations.items():
            result = transform(data)
            object_name = f"{asset_id}/{format_name}"
            self.upload(
                bucket_name=bucket_name,
                object_name=object_name,
                data=result,
                length=result.getbuffer().nbytes,
                content_type=content_type,
            )
            stored_names.append(object_name)
        return stored_names



    def delete(self, bucket_name: str, object_name: str) -> bool:
        if not self.exists(bucket_name, object_name):
            return False
        try:
            self._client.remove_object(bucket_name=bucket_name, object_name=object_name)
            return True
        except S3Error as err:
            if err.code in {"NoSuchKey", "NoSuchObject", "NoSuchBucket"}:
                return False
            raise

    def exists(self, bucket_name: str, object_name: str) -> bool:
        try:
            self._client.stat_object(bucket_name=bucket_name, object_name=object_name)
            return True
        except S3Error as err:
            if err.code in {"NoSuchKey", "NoSuchObject", "NoSuchBucket"}:
                return False
            raise

    def get_url(self, bucket_name: str, object_name: str, expires_seconds: int = 3600) -> str:
        return self._public_client.presigned_get_object(
            bucket_name=bucket_name,
            object_name=object_name,
            expires=timedelta(seconds=expires_seconds),
        )


settings = Settings()
_minio_manager = MinioManager(settings)
def get_minio_client() -> MinioManager:
    return _minio_manager





