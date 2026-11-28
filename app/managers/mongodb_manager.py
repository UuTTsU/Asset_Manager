from typing import Any

from bson import ObjectId
from pymongo import MongoClient

from app.core.config import Settings


class MongoManager():
    def __init__(self, settings: Settings):
        self._client = MongoClient(settings.mongo_uri)
        self._db = self._client[settings.mongo_db]
        self._host = settings.mongo_host
        self._port = settings.mongo_port
        self._user = settings.mongo_user
        self._password = settings.mongo_password

    def insert(self, collection: str, document: dict[str, Any])->str:
        result = self._db[collection].insert_one(document)
        return str(result.inserted_id)

    def get(self, collection: str, doc_id: str) -> dict[str, Any] | None:
        if not ObjectId.is_valid(doc_id):
            return None
        result = self._db[collection].find_one({"_id": ObjectId(doc_id)})
        if result:
            result["id"] = str(result.pop("_id"))
        return result

    def delete(self, collection: str, doc_id: str) -> bool:
        if not ObjectId.is_valid(doc_id):
            return False
        result = self._db[collection].delete_one({"_id": ObjectId(doc_id)})
        return result.deleted_count > 0

    def exists(self, collection: str, doc_id: str) -> bool:
        if not ObjectId.is_valid(doc_id):
            return False
        return self._db[collection].count_documents({"_id": ObjectId(doc_id)}, limit=1) > 0

    def find(self, collection: str, query: dict) -> list[dict]:
        """Return every document matching the query, without Mongo's _id."""
        return list(self._db[collection].find(query, {"_id": 0}))



settings = Settings()
_mongo_manager = MongoManager(settings)
def get_mongo_manager() -> MongoManager:
    return _mongo_manager
