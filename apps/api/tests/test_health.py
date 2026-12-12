from unittest.mock import MagicMock

from fastapi.testclient import TestClient
from sqlalchemy.exc import SQLAlchemyError


def test_health_returns_healthy_when_db_succeeds(
    client: TestClient, mock_db: MagicMock
) -> None:
    """GET /api/v1/health returns 200 when database query succeeds."""
    response = client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "healthy",
        "service": "faultline-api",
        "database": "connected",
    }
    mock_db.execute.assert_called_once()


def test_health_returns_503_when_db_fails(
    client: TestClient, mock_db: MagicMock
) -> None:
    """GET /api/v1/health returns 503 structured error when DB query raises."""
    mock_db.execute.side_effect = SQLAlchemyError("connection refused")

    response = client.get("/api/v1/health")

    assert response.status_code == 503
    assert response.json() == {
        "detail": {
            "code": "DATABASE_UNAVAILABLE",
            "message": "Database connection check failed.",
        }
    }
