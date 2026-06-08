from datetime import UTC, datetime
from unittest.mock import MagicMock, patch

import pytest
from fastapi import status
from fastapi.testclient import TestClient

from app.core.database import get_db
from app.core.redis import get_redis
from app.main import app


client = TestClient(app)


class TestUrlsRoutes:
    @pytest.fixture(autouse=True)
    def setup_overrides(self):
        self.mock_db = MagicMock()
        self.mock_redis = MagicMock()
        app.dependency_overrides[get_db] = lambda: self.mock_db
        app.dependency_overrides[get_redis] = lambda: self.mock_redis
        yield
        app.dependency_overrides.clear()

    @patch("app.api.v1.urls.url_service")
    def test_create_url_route(self, mock_service):
        mock_service.create_short_url.return_value = {
            "id": "1",
            "original_url": "https://google.com",
            "short_key": "abc123",
            "hits": 0,
            "created_at": datetime.now(UTC),
        }
        response = client.post(
            "/v1/urls", json={"original_url": "https://google.com"}
        )
        assert response.status_code == status.HTTP_201_CREATED
        assert response.json()["short_key"] == "abc123"

    @patch("app.api.v1.urls.url_service")
    def test_get_url_metadata_route(self, mock_service):
        mock_service.get_url_metadata.return_value = {
            "id": "1",
            "original_url": "https://google.com",
            "short_key": "abc123",
            "hits": 5,
            "created_at": datetime.now(UTC),
        }
        response = client.get("/v1/urls/abc123")
        assert response.status_code == status.HTTP_200_OK
        assert response.json()["hits"] == 5

    @patch("app.api.v1.urls.url_service")
    def test_delete_url_route(self, mock_service):
        mock_service.delete_url.return_value = None
        response = client.delete("/v1/urls/abc123")
        assert response.status_code == status.HTTP_204_NO_CONTENT
        mock_service.delete_url.assert_called_once_with(
            self.mock_db, self.mock_redis, "abc123"
        )

    @patch("app.api.v1.urls.url_service")
    def test_redirect_url_route(self, mock_service):
        mock_service.get_url_for_redirect.return_value = "https://google.com"
        response = client.get("/v1/abc123", follow_redirects=False)
        assert response.status_code == status.HTTP_307_TEMPORARY_REDIRECT
        assert response.headers["location"] == "https://google.com"
