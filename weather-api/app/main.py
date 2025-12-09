"""Main FastAPI application."""
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import FastAPI, Depends, HTTPException, Query, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from loguru import logger
import sys

from app.config import Settings, get_settings
from app.dependencies import get_weather_client
from app.client import OpenWeatherMapClient
from app.models import (
    HourlyForecastResponse,
    ErrorResponse,
    ForecastQueryParams,
)
from app.exceptions import WeatherAPIError, APIKeyError, RateLimitError, NotFoundError


# Configure logging
logger.remove()
logger.add(
    sys.stdout,
    format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan> - <level>{message}</level>",
    level="INFO",
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan context manager for startup and shutdown events."""
    # Startup
    logger.info("Starting Weather Forecast API...")
    settings = get_settings()
    logger.info(f"API Version: {settings.app_version}")
    logger.info(f"Redis Caching: {'Enabled' if settings.redis_enabled else 'Disabled'}")

    yield

    # Shutdown
    logger.info("Shutting down Weather Forecast API...")


# Create FastAPI app
def create_app() -> FastAPI:
    """Create and configure FastAPI application."""
    settings = get_settings()

    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description="Production-ready FastAPI wrapper for OpenWeatherMap Hourly Forecast API",
        lifespan=lifespan,
        docs_url="/docs",
        redoc_url="/redoc",
    )

    # CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=settings.cors_allow_credentials,
        allow_methods=settings.cors_allow_methods,
        allow_headers=settings.cors_allow_headers,
    )

    # Exception handlers
    @app.exception_handler(WeatherAPIError)
    async def weather_api_exception_handler(request, exc: WeatherAPIError):
        """Handle custom weather API exceptions."""
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": exc.__class__.__name__,
                "message": exc.message,
                "details": exc.details,
            },
        )

    @app.exception_handler(APIKeyError)
    async def api_key_exception_handler(request, exc: APIKeyError):
        """Handle API key errors."""
        return JSONResponse(
            status_code=status.HTTP_401_UNAUTHORIZED,
            content={
                "error": "APIKeyError",
                "message": "Invalid or missing OpenWeatherMap API key",
                "details": {},
            },
        )

    @app.exception_handler(RateLimitError)
    async def rate_limit_exception_handler(request, exc: RateLimitError):
        """Handle rate limit errors."""
        return JSONResponse(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            content={
                "error": "RateLimitError",
                "message": "API rate limit exceeded. Please try again later.",
                "details": {},
            },
        )

    @app.exception_handler(NotFoundError)
    async def not_found_exception_handler(request, exc: NotFoundError):
        """Handle not found errors."""
        return JSONResponse(
            status_code=status.HTTP_404_NOT_FOUND,
            content={
                "error": "NotFoundError",
                "message": exc.message,
                "details": {},
            },
        )

    # Routes
    @app.get("/", tags=["Health"])
    async def root():
        """Root endpoint with API information."""
        return {
            "name": settings.app_name,
            "version": settings.app_version,
            "status": "running",
            "docs": "/docs",
        }

    @app.get("/health", tags=["Health"])
    async def health_check(
        client: Annotated[OpenWeatherMapClient, Depends(get_weather_client)],
    ):
        """Health check endpoint that verifies API connectivity."""
        is_healthy = await client.health_check()
        return {
            "status": "healthy" if is_healthy else "unhealthy",
            "openweathermap_api": "connected" if is_healthy else "disconnected",
        }

    @app.get(
        "/forecast/hourly",
        response_model=HourlyForecastResponse,
        responses={
            200: {"description": "Successful response with hourly forecast data"},
            401: {"model": ErrorResponse, "description": "Invalid API key"},
            404: {"model": ErrorResponse, "description": "Location not found"},
            429: {"model": ErrorResponse, "description": "Rate limit exceeded"},
            500: {"model": ErrorResponse, "description": "Internal server error"},
        },
        tags=["Forecast"],
    )
    async def get_hourly_forecast(
        lat: Annotated[
            float,
            Query(
                ge=-90,
                le=90,
                description="Latitude coordinate",
                examples=[44.34],
            ),
        ],
        lon: Annotated[
            float,
            Query(
                ge=-180,
                le=180,
                description="Longitude coordinate",
                examples=[10.99],
            ),
        ],
        cnt: Annotated[
            int | None,
            Query(
                ge=1,
                le=96,
                description="Number of forecast timestamps to return (max 96)",
                examples=[24],
            ),
        ] = None,
        units: Annotated[
            str,
            Query(
                pattern="^(standard|metric|imperial)$",
                description="Units of measurement (standard=Kelvin, metric=Celsius, imperial=Fahrenheit)",
                examples=["metric"],
            ),
        ] = "metric",
        lang: Annotated[
            str | None,
            Query(
                min_length=2,
                max_length=2,
                description="Language code for weather descriptions (e.g., en, es, fr)",
                examples=["en"],
            ),
        ] = None,
        client: Annotated[OpenWeatherMapClient, Depends(get_weather_client)] = ...,
    ) -> HourlyForecastResponse:
        """Get hourly weather forecast for up to 4 days (96 timestamps).

        This endpoint retrieves detailed hourly weather forecasts including:
        - Temperature, feels-like temperature
        - Humidity, pressure, visibility
        - Wind speed and direction
        - Cloudiness and precipitation
        - Weather conditions and icons

        The data is cached for improved performance when using Redis.
        """
        try:
            query = ForecastQueryParams(
                lat=lat,
                lon=lon,
                cnt=cnt,
                units=units,  # type: ignore
                lang=lang,
            )

            forecast = await client.get_hourly_forecast(query)
            return forecast

        except WeatherAPIError:
            raise

        except Exception as e:
            logger.error(f"Unexpected error in get_hourly_forecast: {e}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="An unexpected error occurred",
            )

    return app


# Create app instance
app = create_app()
