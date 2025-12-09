"""Tests for FastAPI endpoints."""
import pytest
from fastapi.testclient import TestClient
from unittest.mock import AsyncMock, patch

from app.main import create_app
from app.models import HourlyForecastResponse


@pytest.fixture
def client():
    """Create test client."""
    app = create_app()
    return TestClient(app)


@pytest.fixture
def mock_forecast_response():
    """Mock forecast response data."""
    return {
        "cod": "200",
        "message": 0,
        "cnt": 1,
        "list": [
            {
                "dt": 1693407600,
                "main": {
                    "temp": 23.45,
                    "feels_like": 23.12,
                    "temp_min": 23.45,
                    "temp_max": 25.67,
                    "pressure": 1015,
                    "humidity": 50,
                    "sea_level": 1015,
                    "grnd_level": 1013,
                },
                "weather": [
                    {
                        "id": 500,
                        "main": "Rain",
                        "description": "light rain",
                        "icon": "10d",
                    }
                ],
                "clouds": {"all": 97},
                "wind": {"speed": 1.06, "deg": 66, "gust": 2.16},
                "visibility": 10000,
                "pop": 0.32,
                "rain": {"1h": 0.13},
                "sys": {"pod": "d"},
                "dt_txt": "2024-08-30 15:00:00",
            }
        ],
        "city": {
            "id": 3163858,
            "name": "Zocca",
            "coord": {"lat": 44.34, "lon": 10.99},
            "country": "IT",
            "timezone": 7200,
            "sunrise": 1693370187,
            "sunset": 1693417048,
        },
    }


def test_root_endpoint(client):
    """Test root endpoint returns API information."""
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert "name" in data
    assert "version" in data
    assert data["status"] == "running"


def test_hourly_forecast_validation(client):
    """Test parameter validation for hourly forecast endpoint."""
    # Missing required parameters
    response = client.get("/forecast/hourly")
    assert response.status_code == 422

    # Invalid latitude
    response = client.get("/forecast/hourly?lat=100&lon=0")
    assert response.status_code == 422

    # Invalid longitude
    response = client.get("/forecast/hourly?lat=0&lon=200")
    assert response.status_code == 422

    # Invalid units
    response = client.get("/forecast/hourly?lat=0&lon=0&units=invalid")
    assert response.status_code == 422

    # Invalid cnt (too high)
    response = client.get("/forecast/hourly?lat=0&lon=0&cnt=100")
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_hourly_forecast_success(client, mock_forecast_response):
    """Test successful hourly forecast retrieval."""
    with patch("app.client.OpenWeatherMapClient.get_hourly_forecast") as mock_get:
        mock_get.return_value = HourlyForecastResponse.model_validate(
            mock_forecast_response
        )

        response = client.get("/forecast/hourly?lat=44.34&lon=10.99&units=metric")
        assert response.status_code == 200

        data = response.json()
        assert data["cod"] == "200"
        assert data["cnt"] == 1
        assert len(data["list"]) == 1
        assert data["city"]["name"] == "Zocca"


def test_health_endpoint(client):
    """Test health check endpoint."""
    with patch("app.client.OpenWeatherMapClient.health_check") as mock_health:
        mock_health.return_value = True

        response = client.get("/health")
        assert response.status_code == 200

        data = response.json()
        assert data["status"] == "healthy"
        assert data["openweathermap_api"] == "connected"
