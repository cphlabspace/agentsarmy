"""Async HTTP client for OpenWeatherMap API."""
import httpx
import hashlib
import json
from typing import Any
from loguru import logger

from app.config import Settings
from app.models import HourlyForecastResponse, ForecastQueryParams
from app.exceptions import (
    WeatherAPIError,
    APIKeyError,
    RateLimitError,
    NotFoundError,
)


class OpenWeatherMapClient:
    """Async client for OpenWeatherMap API with caching support."""

    def __init__(self, settings: Settings, cache_backend: Any | None = None):
        """Initialize the client.

        Args:
            settings: Application settings
            cache_backend: Optional Redis cache backend
        """
        self.settings = settings
        self.cache = cache_backend
        self.client = httpx.AsyncClient(
            base_url=settings.openweather_base_url,
            timeout=settings.openweather_timeout,
            headers={"User-Agent": f"{settings.app_name}/{settings.app_version}"},
        )

    async def close(self):
        """Close the HTTP client."""
        await self.client.aclose()

    def _generate_cache_key(self, params: dict[str, Any]) -> str:
        """Generate cache key from parameters.

        Args:
            params: Request parameters

        Returns:
            Cache key string
        """
        # Sort params for consistent cache keys
        sorted_params = sorted(params.items())
        params_str = json.dumps(sorted_params)
        return f"weather:hourly:{hashlib.md5(params_str.encode()).hexdigest()}"

    async def _get_from_cache(self, cache_key: str) -> dict | None:
        """Get data from cache if available.

        Args:
            cache_key: Cache key

        Returns:
            Cached data or None
        """
        if not self.cache or not self.settings.redis_enabled:
            return None

        try:
            cached = await self.cache.get(cache_key)
            if cached:
                logger.debug(f"Cache hit for key: {cache_key}")
                return json.loads(cached)
        except Exception as e:
            logger.warning(f"Cache read error: {e}")
        return None

    async def _set_cache(self, cache_key: str, data: dict) -> None:
        """Store data in cache.

        Args:
            cache_key: Cache key
            data: Data to cache
        """
        if not self.cache or not self.settings.redis_enabled:
            return

        try:
            await self.cache.setex(
                cache_key,
                self.settings.cache_ttl,
                json.dumps(data),
            )
            logger.debug(f"Cached data for key: {cache_key}")
        except Exception as e:
            logger.warning(f"Cache write error: {e}")

    async def get_hourly_forecast(
        self, query: ForecastQueryParams
    ) -> HourlyForecastResponse:
        """Get hourly forecast data.

        Args:
            query: Query parameters

        Returns:
            Hourly forecast response

        Raises:
            WeatherAPIError: On API errors
            APIKeyError: On authentication errors
            RateLimitError: On rate limit exceeded
            NotFoundError: On location not found
        """
        # Build request parameters
        params = {
            "lat": query.lat,
            "lon": query.lon,
            "appid": self.settings.openweather_api_key,
            "units": query.units,
        }

        if query.cnt:
            params["cnt"] = query.cnt
        if query.lang:
            params["lang"] = query.lang

        # Check cache
        cache_key = self._generate_cache_key(params)
        cached_data = await self._get_from_cache(cache_key)
        if cached_data:
            return HourlyForecastResponse.model_validate(cached_data)

        # Make API request
        try:
            logger.info(
                f"Fetching hourly forecast for lat={query.lat}, lon={query.lon}"
            )
            response = await self.client.get(
                "/forecast/hourly",
                params=params,
            )

            # Handle different status codes
            if response.status_code == 200:
                data = response.json()
                # Cache successful response
                await self._set_cache(cache_key, data)
                return HourlyForecastResponse.model_validate(data)

            elif response.status_code == 401:
                raise APIKeyError("Invalid API key")

            elif response.status_code == 404:
                raise NotFoundError("Location not found")

            elif response.status_code == 429:
                raise RateLimitError("API rate limit exceeded")

            else:
                error_data = response.json() if response.text else {}
                raise WeatherAPIError(
                    f"API request failed: {response.status_code}",
                    status_code=response.status_code,
                    details=error_data,
                )

        except httpx.TimeoutException as e:
            logger.error(f"Request timeout: {e}")
            raise WeatherAPIError("Request timeout") from e

        except httpx.RequestError as e:
            logger.error(f"Request error: {e}")
            raise WeatherAPIError(f"Request failed: {str(e)}") from e

        except WeatherAPIError:
            raise

        except Exception as e:
            logger.error(f"Unexpected error: {e}")
            raise WeatherAPIError(f"Unexpected error: {str(e)}") from e

    async def health_check(self) -> bool:
        """Check if the API is accessible.

        Returns:
            True if API is accessible, False otherwise
        """
        try:
            # Make a simple request to check connectivity
            response = await self.client.get(
                "/forecast/hourly",
                params={
                    "lat": 0,
                    "lon": 0,
                    "appid": self.settings.openweather_api_key,
                },
            )
            return response.status_code in (200, 401, 404)  # API is reachable
        except Exception as e:
            logger.error(f"Health check failed: {e}")
            return False
