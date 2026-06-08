import inspect
from unittest.mock import MagicMock

from pymongo.database import Database

import app.core.database as db_module


def test_get_db_is_generator():
    assert inspect.isgeneratorfunction(db_module.get_db)


def test_get_db_yields_database_instance():
    gen = db_module.get_db()
    try:
        db_instance = next(gen)
        assert isinstance(db_instance, Database)
    finally:
        try:
            next(gen)
        except StopIteration:
            pass


def test_create_indexes_execution():
    mock_collection = MagicMock()
    mock_db = MagicMock()

    mock_db.__getitem__.return_value = mock_collection
    mock_db.urls = mock_collection

    mock_client = MagicMock()
    mock_client.__getitem__.return_value = mock_db

    orig_client = getattr(db_module, "client", None)
    orig_db = getattr(db_module, "db", None)

    db_module.client = mock_client
    db_module.db = mock_db

    try:
        db_module.create_indexes()
        assert mock_collection.create_index.call_count == 2
    finally:
        if orig_client is not None:
            db_module.client = orig_client
        if orig_db is not None:
            db_module.db = orig_db
