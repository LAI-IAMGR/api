from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import health, janelas, sessions

app = FastAPI()
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])
app.include_router(health.router)
app.include_router(janelas.router)
app.include_router(sessions.router)
