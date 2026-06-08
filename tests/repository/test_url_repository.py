from unittest.mock import MagicMock

import pytest

from app.repository.url_repository import url_repository


class TestURLRepository:
    @pytest.fixture
    def mock_db(self):
        db = MagicMock()
        db.urls = MagicMock()
        return db

    def test_get_by_short_key(self, mock_db):
        mock_db.urls.find_one.return_value = {"short_key": "key123"}
        result = url_repository.get_by_short_key(mock_db, "key123")
        assert result == {"short_key": "key123"}
        mock_db.urls.find_one.assert_called_once_with({"short_key": "key123"})

    def test_get_by_original_url(self, mock_db):
        mock_db.urls.find_one.return_value = {
            "original_url": "https://test.com"
        }
        result = url_repository.get_by_original_url(
            mock_db, "https://test.com"
        )
        assert result == {"original_url": "https://test.com"}

    def test_create(self, mock_db):
        result = url_repository.create(mock_db, "https://test.com", "key123")
        assert result["original_url"] == "https://test.com"
        assert result["short_key"] == "key123"
        assert result["hits"] == 0
        mock_db.urls.insert_one.assert_called_once()

    def test_increment_hits(self, mock_db):
        mock_db.urls.find_one_and_update.return_value = {"hits": 1}
        result = url_repository.increment_hits(mock_db, "key123")
        assert result == {"hits": 1}
        mock_db.urls.find_one_and_update.assert_called_once()

    def test_delete(self, mock_db):
        url_repository.delete(mock_db, "key123")
        mock_db.urls.delete_one.assert_called_once_with(
            {"short_key": "key123"}
        )
