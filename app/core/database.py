from pymongo import MongoClient

from app.core.settings import settings


client = MongoClient(
    settings.MONGO_URL,
    maxPoolSize=10,
    minPoolSize=1,
    serverSelectionTimeoutMS=5000,
)

db = client[settings.MONGO_DB_NAME]


def get_db():
    yield db


def create_indexes():
    db.urls.create_index("short_key", unique=True)
    db.urls.create_index("original_url", unique=True)
