from fastapi import FastAPI, WebSocket, APIRouter
import asyncio
import threading
from fastapi.middleware.cors import CORSMiddleware
from enum import Enum
from app.api.routes import auth, home
from app.db.session import Base, async_engine   


app = FastAPI()

# “When the app starts, open an async DB connection, temporarily switch to sync mode, 
# and create all tables defined by my ORM models if they don’t already exist.
@app.on_event("startup")
async def on_startup():
    async with async_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

# This pattern is OK for development.
# In production, you should use migrations (Alembic), not create_all().
# Why?

# create_all() cannot:
# add columns
# rename tables
# handle schema evolution safely

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # React app
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(home.router)# , prefix="/home") Can also add this here but better to add on the home.py file itself
