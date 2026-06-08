import random
import string

from fastapi import BackgroundTasks, HTTPException, status
from pymongo.database import Database
from pymongo.errors import DuplicateKeyError
from redis import Redis

from app.core.models import URLCreate
from app.repository.url_repository import url_repository


class URLService:
    def _generate_short_key(self, length: int = 6) -> str:
        chars = string.ascii_letters + string.digits
        return "".join(random.choice(chars) for _ in range(length))

    def create_short_url(self, db: Database, url_in: URLCreate) -> dict:
        original_url_str = str(url_in.original_url)

        existing_url = url_repository.get_by_original_url(db, original_url_str)
        if existing_url:
            return existing_url

        max_retries = 3
        for _ in range(max_retries):
            short_key = self._generate_short_key()
            try:
                return url_repository.create(db, original_url_str, short_key)
            except DuplicateKeyError as e:
                if "original_url" in str(e):
                    return url_repository.get_by_original_url(
                        db, original_url_str
                    )
                continue

        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Serviço temporariamente indisponível"
            " para gerar novas chaves. Tente novamente.",
        )

    def get_url_for_redirect(
        self,
        db: Database,
        redis_client: Redis,
        short_key: str,
        background_tasks: BackgroundTasks,
    ) -> str:
        cached_url = redis_client.get(short_key)

        if cached_url:
            background_tasks.add_task(
                url_repository.increment_hits, db, short_key
            )
            return cached_url

        updated_url = url_repository.increment_hits(db, short_key)
        if not updated_url:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="URL não encontrada.",
            )

        original_url = updated_url["original_url"]
        redis_client.setex(short_key, 86400, original_url)

        return original_url

    def update_url_destination(
        self, db: Database, redis_client: Redis, short_key: str, new_url: str
    ) -> dict:
        """Atualiza o destino de uma URL e sincroniza o cache imediatamente."""
        url = url_repository.get_by_short_key(db, short_key)
        if not url:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="URL não encontrada.",
            )

        updated_url = url_repository.update_destination(db, short_key, new_url)

        redis_client.setex(short_key, 86400, new_url)

        return updated_url

    def get_url_metadata(self, db: Database, short_key: str) -> dict:
        url = url_repository.get_by_short_key(db, short_key)
        if not url:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="URL não encontrada.",
            )
        return url

    def delete_url(
        self, db: Database, redis_client: Redis, short_key: str
    ) -> None:
        url = url_repository.get_by_short_key(db, short_key)
        if not url:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="URL não encontrada.",
            )

        url_repository.delete(db, short_key)

        redis_client.delete(short_key)


url_service = URLService()
