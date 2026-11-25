from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.routing import APIRoute

from app.api import health, roads
from app.services.errors import NotFoundError


def name_operation_after_function(route: APIRoute) -> str:
    """The route's operationId in the OpenAPI description is its function's name (list_roads, get_road), so a
    client generated from it gets readable method names instead of FastAPI's default list_roads_roads_get."""
    return route.name


app = FastAPI(
    title="IAMGR API",
    description="Road condition and traffic flow of the roads the vehicles drove, learned without labels by the "
                "unsupervised models of research-lab and decided per road from all the sessions that drove it.",
    generate_unique_id_function=name_operation_after_function,
)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])
app.include_router(health.router)
app.include_router(roads.router)


@app.exception_handler(NotFoundError)
async def answer_not_found(request: Request, error: NotFoundError) -> JSONResponse:
    """Services raise NotFoundError without knowing about HTTP; this turns it into the 404 the routes used to raise,
    with the same {"detail": ...} body."""
    return JSONResponse(status_code=404, content={"detail": str(error)})
