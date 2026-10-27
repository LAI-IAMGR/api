from fastapi import FastAPI

from app.api import health, janelas

app = FastAPI()
app.include_router(health.router)
app.include_router(janelas.router)
