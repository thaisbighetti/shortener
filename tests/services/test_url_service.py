from unittest.mock import MagicMock, patch

import pytest
from fastapi import BackgroundTasks, HTTPException
from pymongo.errors import DuplicateKeyError

from app.services.url_service import url_service


class TestURLServiceFullCoverage:
    @pytest.fixture
    def mock_db(self):
        return MagicMock()

    @pytest.fixture
    def mock_redis(self):
        return MagicMock()

    @pytest.fixture
    def mock_bg_tasks(self):
        return MagicMock(spec=BackgroundTasks)

    def test_generate_short_key(self):
        key = url_service._generate_short_key()
        assert len(key) == 6

    @patch("app.services.url_service.url_repository")
    def test_create_short_url_success(self, mock_repo, mock_db):
        url_in = MagicMock()
        url_in.original_url = "https://magalu.com"
        mock_repo.get_by_original_url.return_value = None
        mock_repo.create.return_value = {"short_key": "abc123"}

        result = url_service.create_short_url(mock_db, url_in)
        assert result == {"short_key": "abc123"}

    @patch("app.services.url_service.url_repository")
    def test_create_short_url_existing(self, mock_repo, mock_db):
        url_in = MagicMock()
        url_in.original_url = "https://magalu.com"
        mock_repo.get_by_original_url.return_value = {"short_key": "oldKey"}

        result = url_service.create_short_url(mock_db, url_in)
        assert result == {"short_key": "oldKey"}

    @patch("app.services.url_service.url_repository")
    def test_create_short_url_collision_retry_success(
        self, mock_repo, mock_db
    ):

        url_in = MagicMock()
        url_in.original_url = "https://magalu.com"
        mock_repo.get_by_original_url.return_value = None
        mock_repo.create.side_effect = [
            DuplicateKeyError("short_key dup"),
            {"short_key": "fixedKey"},
        ]

        result = url_service.create_short_url(mock_db, url_in)
        assert result["short_key"] == "fixedKey"

    @patch("app.services.url_service.url_repository")
    def test_create_short_url_race_condition_original_url(
        self, mock_repo, mock_db
    ):
        url_in = MagicMock()
        url_in.original_url = "https://magalu.com"
        mock_repo.get_by_original_url.side_effect = [
            None,
            {"short_key": "raceWin"},
        ]
        mock_repo.create.side_effect = DuplicateKeyError("original_url dup")

        result = url_service.create_short_url(mock_db, url_in)
        assert result == {"short_key": "raceWin"}

    @patch("app.services.url_service.url_repository")
    def test_create_short_url_exhausted_retries(self, mock_repo, mock_db):
        url_in = MagicMock()
        url_in.original_url = "https://magalu.com"
        mock_repo.get_by_original_url.return_value = None
        mock_repo.create.side_effect = DuplicateKeyError("short_key dup")

        with pytest.raises(HTTPException) as exc_info:
            url_service.create_short_url(mock_db, url_in)
        assert exc_info.value.status_code == 503

    @patch("app.services.url_service.url_repository")
    def test_get_url_for_redirect_cache_hit(
        self, mock_repo, mock_db, mock_redis, mock_bg_tasks
    ):
        mock_redis.get.return_value = "https://cached.com"

        result = url_service.get_url_for_redirect(
            mock_db, mock_redis, "key123", mock_bg_tasks
        )

        assert result == "https://cached.com"
        mock_bg_tasks.add_task.assert_called_once_with(
            mock_repo.increment_hits, mock_db, "key123"
        )

    @patch("app.services.url_service.url_repository")
    def test_get_url_for_redirect_cache_miss_db_success(
        self, mock_repo, mock_db, mock_redis, mock_bg_tasks
    ):
        mock_redis.get.return_value = None
        mock_repo.increment_hits.return_value = {
            "original_url": "https://db.com"
        }

        result = url_service.get_url_for_redirect(
            mock_db, mock_redis, "key123", mock_bg_tasks
        )

        assert result == "https://db.com"
        mock_redis.setex.assert_called_once_with(
            "key123", 86400, "https://db.com"
        )

    @patch("app.services.url_service.url_repository")
    def test_get_url_for_redirect_not_found(
        self, mock_repo, mock_db, mock_redis, mock_bg_tasks
    ):
        mock_redis.get.return_value = None
        mock_repo.increment_hits.return_value = None

        with pytest.raises(HTTPException) as exc_info:
            url_service.get_url_for_redirect(
                mock_db, mock_redis, "ghost", mock_bg_tasks
            )
        assert exc_info.value.status_code == 404

    @patch("app.services.url_service.url_repository")
    def test_update_url_destination_success(
        self, mock_repo, mock_db, mock_redis
    ):
        mock_repo.get_by_short_key.return_value = {"short_key": "key123"}
        mock_repo.update_destination.return_value = {
            "short_key": "key123",
            "original_url": "https://new.com",
        }

        result = url_service.update_url_destination(
            mock_db, mock_redis, "key123", "https://new.com"
        )
        assert result["original_url"] == "https://new.com"
        mock_redis.setex.assert_called_once_with(
            "key123", 86400, "https://new.com"
        )

    @patch("app.services.url_service.url_repository")
    def test_update_url_destination_not_found(
        self, mock_repo, mock_db, mock_redis
    ):
        mock_repo.get_by_short_key.return_value = None

        with pytest.raises(HTTPException) as exc_info:
            url_service.update_url_destination(
                mock_db, mock_redis, "ghost", "https://new.com"
            )
        assert exc_info.value.status_code == 404

    @patch("app.services.url_service.url_repository")
    def test_get_url_metadata_success(self, mock_repo, mock_db):
        mock_repo.get_by_short_key.return_value = {
            "short_key": "key123",
            "original_url": "https://magalu.com",
        }

        result = url_service.get_url_metadata(mock_db, "key123")
        assert result["short_key"] == "key123"

    @patch("app.services.url_service.url_repository")
    def test_get_url_metadata_not_found(self, mock_repo, mock_db):
        mock_repo.get_by_short_key.return_value = None

        with pytest.raises(HTTPException) as exc_info:
            url_service.get_url_metadata(mock_db, "ghost")
        assert exc_info.value.status_code == 404

    @patch("app.services.url_service.url_repository")
    def test_delete_url_success(self, mock_repo, mock_db, mock_redis):
        mock_repo.get_by_short_key.return_value = {"short_key": "key123"}

        url_service.delete_url(mock_db, mock_redis, "key123")

        mock_repo.delete.assert_called_once_with(mock_db, "key123")
        mock_redis.delete.assert_called_once_with("key123")

    @patch("app.services.url_service.url_repository")
    def test_delete_url_not_found(self, mock_repo, mock_db, mock_redis):
        mock_repo.get_by_short_key.return_value = None

        with pytest.raises(HTTPException) as exc_info:
            url_service.delete_url(mock_db, mock_redis, "ghost")
        assert exc_info.value.status_code == 404
