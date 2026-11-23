from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api import health, janelas, sessions
from app.services.errors import NotFoundError

app = FastAPI()
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])
app.include_router(health.router)
app.include_router(janelas.router)
app.include_router(sessions.router)


@app.exception_handler(NotFoundError)
async def answer_not_found(request: Request, error: NotFoundError) -> JSONResponse:
    """Services raise NotFoundError without knowing about HTTP; this turns it into the 404 the routes used to raise,
    with the same {"detail": ...} body."""
    return JSONResponse(status_code=404, content={"detail": str(error)})
