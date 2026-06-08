import json
import logging
import time
import uuid
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.openapi.utils import get_openapi
from fastapi.responses import JSONResponse
from prometheus_fastapi_instrumentator import Instrumentator
from pymongo.database import Database
from pymongo.errors import PyMongoError
from redis import Redis, RedisError

from app.api.v1.urls import router as api_router
from app.core.database import client, create_indexes, get_db
from app.core.redis import get_redis
from app.core.settings import settings


logging.basicConfig(level=logging.INFO, format="%(message)s")
logger = logging.getLogger("api")


@asynccontextmanager
async def lifespan(app: FastAPI):
    create_indexes()
    yield
    client.close()


app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    debug=settings.DEBUG,
    lifespan=lifespan,
)

Instrumentator().instrument(app).expose(
    app, endpoint="/metrics", include_in_schema=False
)


@app.middleware("http")
async def observability_middleware(request: Request, call_next):
    request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
    start_time = time.time()

    response = await call_next(request)

    if request.url.path not in ["/health", "/metrics"]:
        process_time = time.time() - start_time
        log_data = {
            "request_id": request_id,
            "method": request.method,
            "path": request.url.path,
            "status_code": response.status_code,
            "duration_ms": round(process_time * 1000, 2),
        }
        logger.info(json.dumps(log_data))

    response.headers["X-Request-ID"] = request_id
    return response


@app.get("/health", tags=["health"], include_in_schema=False)
def health_check(
    db: Database = Depends(get_db), redis_client: Redis = Depends(get_redis)
):
    health_status = {
        "api": "healthy",
        "mongodb": "unhealthy",
        "redis": "unhealthy",
    }
    is_healthy = True

    try:
        db.command("ping")
        health_status["mongodb"] = "healthy"
    except PyMongoError:
        is_healthy = False

    try:
        redis_client.ping()
        health_status["redis"] = "healthy"
    except RedisError:
        is_healthy = False

    if is_healthy:
        return health_status

    return JSONResponse(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE, content=health_status
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    request: Request, exc: RequestValidationError
):
    for error in exc.errors():
        # Se o campo obrigatório está totalmente ausente no payload
        if error.get("type") == "missing":
            return JSONResponse(
                status_code=status.HTTP_400_BAD_REQUEST,
                content={"detail": "invalid request"},
            )
        if "original_url" in error.get("loc", []):
            return JSONResponse(
                status_code=status.HTTP_400_BAD_REQUEST,
                content={"detail": "invalid url"},
            )

    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={"detail": "invalid request"},
    )


def custom_openapi():
    if app.openapi_schema:
        return app.openapi_schema

    openapi_schema = get_openapi(
        title=app.title,
        version=app.version,
        routes=app.routes,
    )

    for path in openapi_schema.get("paths", {}).values():
        for method in path.values():
            if "422" in method.get("responses", {}):
                del method["responses"]["422"]
                method["responses"]["400"] = {
                    "description": "Bad Request - Invalid Input Data",
                    "content": {
                        "application/json": {
                            "schema": {
                                "type": "object",
                                "properties": {
                                    "detail": {
                                        "type": "string",
                                        "example": "invalid url",
                                    }
                                },
                            }
                        }
                    },
                }

    app.openapi_schema = openapi_schema
    return app.openapi_schema


app.openapi = custom_openapi

app.include_router(api_router, prefix="/v1")
