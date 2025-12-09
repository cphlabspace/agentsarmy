"""Tests for OpenWeatherMap client."""
import pytest
from unittest.mock import AsyncMock, MagicMock
import httpx

from app.client import OpenWeatherMapClient
from app.config import Settings
from app.models import ForecastQueryParams
from app.exceptions import APIKeyError, NotFoundError, RateLimitError, WeatherAPIError


@pytest.fixture
def settings():
    """Create test settings."""
    return Settings(
        openweather_api_key="test_key",
        openweather_base_url="https://api.test.com",
        redis_enabled=False,
    )


@pytest.fixture
def client(settings):
    """Create test client."""
    return OpenWeatherMapClient(settings)


@pytest.fixture
def mock_response_data():
    """Mock API response data."""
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
                "wind": {"speed": 1.06, "deg": 66},
                "visibility": 10000,
                "pop": 0.32,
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


@pytest.mark.asyncio
async def test_cache_key_generation(client):
    """Test cache key generation is consistent."""
    params1 = {"lat": 44.34, "lon": 10.99, "units": "metric"}
    params2 = {"lon": 10.99, "lat": 44.34, "units": "metric"}

    key1 = client._generate_cache_key(params1)
    key2 = client._generate_cache_key(params2)

    # Keys should be the same regardless of parameter order
    assert key1 == key2
    assert key1.startswith("weather:hourly:")


@pytest.mark.asyncio
async def test_successful_forecast_request(client, mock_response_data):
    """Test successful forecast request."""
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = mock_response_data

    client.client.get = AsyncMock(return_value=mock_response)

    query = ForecastQueryParams(lat=44.34, lon=10.99, units="metric")
    result = await client.get_hourly_forecast(query)

    assert result.cnt == 1
    assert result.city.name == "Zocca"
    assert len(result.list) == 1


@pytest.mark.asyncio
async def test_api_key_error(client):
    """Test API key error handling."""
    mock_response = MagicMock()
    mock_response.status_code = 401
    mock_response.json.return_value = {"message": "Invalid API key"}

    client.client.get = AsyncMock(return_value=mock_response)

    query = ForecastQueryParams(lat=44.34, lon=10.99, units="metric")

    with pytest.raises(APIKeyError):
        await client.get_hourly_forecast(query)


@pytest.mark.asyncio
async def test_not_found_error(client):
    """Test location not found error handling."""
    mock_response = MagicMock()
    mock_response.status_code = 404
    mock_response.json.return_value = {"message": "City not found"}

    client.client.get = AsyncMock(return_value=mock_response)

    query = ForecastQueryParams(lat=44.34, lon=10.99, units="metric")

    with pytest.raises(NotFoundError):
        await client.get_hourly_forecast(query)


@pytest.mark.asyncio
async def test_rate_limit_error(client):
    """Test rate limit error handling."""
    mock_response = MagicMock()
    mock_response.status_code = 429
    mock_response.json.return_value = {"message": "Rate limit exceeded"}

    client.client.get = AsyncMock(return_value=mock_response)

    query = ForecastQueryParams(lat=44.34, lon=10.99, units="metric")

    with pytest.raises(RateLimitError):
        await client.get_hourly_forecast(query)


@pytest.mark.asyncio
async def test_timeout_error(client):
    """Test timeout error handling."""
    client.client.get = AsyncMock(side_effect=httpx.TimeoutException("Request timeout"))

    query = ForecastQueryParams(lat=44.34, lon=10.99, units="metric")

    with pytest.raises(WeatherAPIError, match="Request timeout"):
        await client.get_hourly_forecast(query)


@pytest.mark.asyncio
async def test_client_close(client):
    """Test client cleanup."""
    client.client.aclose = AsyncMock()
    await client.close()
    client.client.aclose.assert_called_once()
