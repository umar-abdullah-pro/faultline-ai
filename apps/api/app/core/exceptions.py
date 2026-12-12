from fastapi import HTTPException


class ApiError(HTTPException):
    """HTTPException formatted according to API_SPEC.md error structure."""

    def __init__(self, status_code: int, code: str, message: str) -> None:
        super().__init__(
            status_code=status_code,
            detail={"code": code, "message": message},
        )
