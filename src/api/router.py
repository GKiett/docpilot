from fastapi import APIRouter

from src.config.settings import settings

api_router = APIRouter(prefix=settings.api_v1_prefix)