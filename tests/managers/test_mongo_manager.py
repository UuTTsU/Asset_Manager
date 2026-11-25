from unittest.mock import MagicMock, patch
from bson import ObjectId
import pytest

from app.core.config import Settings
from app.managers.mongodb_manager import MongoManager


@pytest.fixture
def test_settings() -> Settings:
    return Settings(
        mongo_user="test_user",
        mongo_password="test_password",
        mongo_host="localhost",
        mongo_port=27017,
        mongo_db="test_asset_manager_db",
    )


@pytest.fixture
def mock_collection():
    return MagicMock()


@pytest.fixture
def manager(test_settings: Settings, mock_collection: MagicMock) -> MongoManager:
    with patch("app.managers.mongodb_manager.py.MongoClient") as mock_client_cls:
        mock_client = MagicMock()
        mock_db = MagicMock()
        mock_db.__getitem__.return_value = mock_collection
        mock_client.__getitem__.return_value = mock_db
        mock_client_cls.return_value = mock_client

        return MongoManager(test_settings)


def test_insert_returns_string_id(manager: MongoManager, mock_collection: MagicMock):
    inserted_oid = ObjectId()
    mock_collection.insert_one.return_value = MagicMock(inserted_id=inserted_oid)

    doc_id = manager.insert("assets", {"name": "Laptop"})

    assert doc_id == str(inserted_oid)
    mock_collection.insert_one.assert_called_once_with({"name": "Laptop"})


def test_get_returns_formatted_doc(manager: MongoManager, mock_collection: MagicMock):
    oid = ObjectId()
    mock_collection.find_one.return_value = {"_id": oid, "name": "Laptop"}

    result = manager.get("assets", str(oid))

    assert result == {"id": str(oid), "name": "Laptop"}


def test_get_invalid_id_returns_none(manager: MongoManager, mock_collection: MagicMock):
    result = manager.get("assets", "not-a-valid-id")

    assert result is None
    mock_collection.find_one.assert_not_called()


def test_exists_true_and_false(manager: MongoManager, mock_collection: MagicMock):
    oid = ObjectId()
    mock_collection.count_documents.return_value = 1
    assert manager.exists("assets", str(oid)) is True

    mock_collection.count_documents.return_value = 0
    assert manager.exists("assets", str(oid)) is False


def test_delete_returns_bool(manager: MongoManager, mock_collection: MagicMock):
    oid = ObjectId()
    mock_collection.delete_one.return_value = MagicMock(deleted_count=1)
    assert manager.delete("assets", str(oid)) is True

    mock_collection.delete_one.return_value = MagicMock(deleted_count=0)
    assert manager.delete("assets", str(oid)) is False