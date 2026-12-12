from fastapi import APIRouter

from app.api.v1.routes.analyses import router as analyses_router
from app.api.v1.routes.health import router as health_router
from app.api.v1.routes.incidents import router as incidents_router
from app.api.v1.routes.projects import router as projects_router

api_router = APIRouter()
api_router.include_router(health_router)
api_router.include_router(projects_router)
api_router.include_router(analyses_router)
api_router.include_router(incidents_router)
