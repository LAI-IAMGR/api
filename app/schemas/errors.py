from pydantic import BaseModel


class ErrorMessage(BaseModel):
    """The body of an error answer, e.g. 404 {"detail": "Road not found"}."""

    detail: str
