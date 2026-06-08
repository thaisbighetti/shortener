from fastapi import APIRouter, BackgroundTasks, Depends, status
from fastapi.responses import RedirectResponse
from pymongo.database import Database
from redis import Redis

from app.core.database import get_db
from app.core.models import URLCreate, URLResponse
from app.core.redis import get_redis
from app.services.url_service import url_service


router = APIRouter()


@router.post(
    "/urls", response_model=URLResponse, status_code=status.HTTP_201_CREATED
)
def create_url(url_in: URLCreate, db: Database = Depends(get_db)):
    return url_service.create_short_url(db, url_in)


@router.get("/urls/{shortKey}", response_model=URLResponse)
def get_url_metadata(shortKey: str, db: Database = Depends(get_db)):
    return url_service.get_url_metadata(db, shortKey)


@router.delete("/urls/{shortKey}", status_code=status.HTTP_204_NO_CONTENT)
def delete_url(
    shortKey: str,
    db: Database = Depends(get_db),
    redis_client: Redis = Depends(get_redis),
):
    return url_service.delete_url(db, redis_client, shortKey)


@router.get("/{shortKey}")
def redirect_url(
    shortKey: str,
    background_tasks: BackgroundTasks,
    db: Database = Depends(get_db),
    redis_client: Redis = Depends(get_redis),
):
    return RedirectResponse(
        url=url_service.get_url_for_redirect(
            db=db,
            redis_client=redis_client,
            short_key=shortKey,
            background_tasks=background_tasks,
        )
    )
