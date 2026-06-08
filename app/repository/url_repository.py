import uuid
from datetime import UTC, datetime

from pymongo.collection import ReturnDocument
from pymongo.database import Database


class URLRepository:
    def get_by_short_key(self, db: Database, short_key: str) -> dict | None:

        return db.urls.find_one({"short_key": short_key})

    def get_by_original_url(
        self, db: Database, original_url: str
    ) -> dict | None:

        return db.urls.find_one({"original_url": original_url})

    def create(self, db: Database, original_url: str, short_key: str) -> dict:

        document = {
            "id": str(uuid.uuid4()),
            "original_url": original_url,
            "short_key": short_key,
            "hits": 0,
            "created_at": datetime.now(UTC),
        }
        db.urls.insert_one(document)
        return document

    def increment_hits(self, db: Database, short_key: str) -> dict | None:

        return db.urls.find_one_and_update(
            {"short_key": short_key},
            {"$inc": {"hits": 1}},
            return_document=ReturnDocument.AFTER,
        )

    def delete(self, db: Database, short_key: str) -> None:

        db.urls.delete_one({"short_key": short_key})


url_repository = URLRepository()
