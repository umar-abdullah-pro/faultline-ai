from pydantic import BaseModel


class HealthResponse(BaseModel):
    """Health check response matching API_SPEC.md."""

    status: str
    service: str
    database: str
