from urllib.parse import quote_plus

from pydantic import computed_field
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    app_name: str = 'App Name'
    debug: bool = True

    #db validation
    postgres_db: str
    postgres_user: str
    postgres_password: str
    postgres_url: str
    postgres_port: int
    postgres_host: str

    #mongodb validation
    mongo_db: str
    mongo_user: str
    mongo_password: str
    mongo_host: str
    mongo_port: int

    @computed_field
    @property
    def mongo_uri(self) -> str:
        user = quote_plus(self.mongo_user)
        password = quote_plus(self.mongo_password)
        return (
            f"mongodb://{user}:{password}@{self.mongo_host}:{self.mongo_port}/"
            f"{self.mongo_db}?authSource=admin"
        )


    #minIO validation
    minio_root_user: str
    minio_root_password: str
    minio_port: int
    minio_host: str
    minio_public_endpoint: str
    minio_secret_key: str
    minio_access_token_expire_days: int




    #Redis
    redis_password: str
    redis_host: str
    redis_port: int

    #JWT
    secret_key: str
    algorithm: str
    access_token_expire_minutes: int
    refresh_token_expire_days: int

    model_config= SettingsConfigDict(env_file='.env')

