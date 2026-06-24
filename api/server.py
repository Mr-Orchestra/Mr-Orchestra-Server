"""
FastAPI application entry point — lifecycle, middleware, routes.
"""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

import api
from agent.graph import create_graph
from config.settings import setup_langsmith_tracing
from store.checkpoint import init_checkpointer
from api.routers.health import router as health_router
from api.routers.workspace import router as workspace_router
from api.routers.node import router as node_router
from api.ws.router import router as ws_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifecycle manager.

    - Initialises persistent storage (Postgres checkpointer + business tables)
    - Compiles the LangGraph agent graph
    - Sets up LangSmith tracing
    """
    setup_langsmith_tracing()
    checkpointer = await init_checkpointer()
    api.graph = create_graph(checkpointer=checkpointer)
    yield


app = FastAPI(
    title="The Orchestra", 
    lifespan=lifespan
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


app.include_router(health_router)
app.include_router(workspace_router)
app.include_router(node_router)
app.include_router(ws_router)
