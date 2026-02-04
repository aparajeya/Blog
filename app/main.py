from fastapi import FastAPI, WebSocket, APIRouter
import asyncio
import threading
from fastapi.middleware.cors import CORSMiddleware
from enum import Enum
from app.api.routes import auth


app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],  # React app
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
