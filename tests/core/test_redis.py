from unittest.mock import MagicMock, patch

import pytest

from app.core.redis import get_redis


@patch("app.core.redis.redis.Redis")
def test_get_redis_yields_and_closes_client(mock_redis_class):
    mock_client = MagicMock()
    mock_redis_class.return_value = mock_client

    gen = get_redis()
    client = next(gen)

    assert client == mock_client
    mock_redis_class.assert_called_once()
    mock_client.close.assert_not_called()

    with pytest.raises(StopIteration):
        next(gen)

    mock_client.close.assert_called_once()
