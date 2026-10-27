from fastapi import FastAPI

from app.api import health, janelas, sessions

app = FastAPI()
app.include_router(health.router)
app.include_router(janelas.router)
app.include_router(sessions.router)
