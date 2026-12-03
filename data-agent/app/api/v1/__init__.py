"""v1 路由聚合。"""
from fastapi import APIRouter

from app.api.v1 import admin, auth, conversation, history, permission, query
from app.api.v1 import eval as eval_api

api_router = APIRouter()
for r in (auth.router, conversation.router, query.router, history.router, admin.router, permission.router, eval_api.router):
    api_router.include_router(r)
