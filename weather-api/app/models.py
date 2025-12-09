"""Pydantic V2 models for OpenWeatherMap API responses."""
from datetime import datetime
from typing import Literal
from pydantic import BaseModel, Field, ConfigDict


class Coordinates(BaseModel):
    """Geographic coordinates."""

    model_config = ConfigDict(frozen=True)

    lat: float = Field(..., description="Latitude")
    lon: float = Field(..., description="Longitude")


class WeatherCondition(BaseModel):
    """Weather condition details."""

    model_config = ConfigDict(frozen=True)

    id: int = Field(..., description="Weather condition ID")
    main: str = Field(..., description="Group of weather parameters (Rain, Snow, Clouds)")
    description: str = Field(..., description="Weather condition description")
    icon: str = Field(..., description="Weather icon ID")


class MainWeatherData(BaseModel):
    """Main weather measurements."""

    model_config = ConfigDict(frozen=True)

    temp: float = Field(..., description="Temperature")
    feels_like: float = Field(..., description="Human perception temperature")
    temp_min: float = Field(..., description="Minimum temperature")
    temp_max: float = Field(..., description="Maximum temperature")
    pressure: int = Field(..., description="Atmospheric pressure (hPa)")
    humidity: int = Field(..., ge=0, le=100, description="Humidity percentage")
    sea_level: int | None = Field(None, description="Sea level pressure (hPa)")
    grnd_level: int | None = Field(None, description="Ground level pressure (hPa)")
    temp_kf: float | None = Field(None, description="Internal temperature parameter")


class Clouds(BaseModel):
    """Cloud coverage data."""

    model_config = ConfigDict(frozen=True)

    all: int = Field(..., ge=0, le=100, description="Cloudiness percentage")


class Wind(BaseModel):
    """Wind data."""

    model_config = ConfigDict(frozen=True)

    speed: float = Field(..., description="Wind speed (meter/sec)")
    deg: int = Field(..., ge=0, le=360, description="Wind direction (degrees)")
    gust: float | None = Field(None, description="Wind gust (meter/sec)")


class Rain(BaseModel):
    """Rain volume data."""

    model_config = ConfigDict(frozen=True)

    one_h: float | None = Field(None, alias="1h", description="Rain volume for last hour (mm)")


class Snow(BaseModel):
    """Snow volume data."""

    model_config = ConfigDict(frozen=True)

    one_h: float | None = Field(None, alias="1h", description="Snow volume for last hour (mm)")


class SystemData(BaseModel):
    """System data."""

    model_config = ConfigDict(frozen=True)

    pod: Literal["d", "n"] = Field(..., description="Part of day (d=day, n=night)")


class ForecastItem(BaseModel):
    """Individual forecast timestamp data."""

    model_config = ConfigDict(frozen=True)

    dt: int = Field(..., description="Unix timestamp (UTC)")
    main: MainWeatherData = Field(..., description="Main weather data")
    weather: list[WeatherCondition] = Field(..., min_length=1, description="Weather conditions")
    clouds: Clouds = Field(..., description="Cloud data")
    wind: Wind = Field(..., description="Wind data")
    visibility: int = Field(..., description="Visibility in meters (max 10km)")
    pop: float = Field(..., ge=0, le=1, description="Probability of precipitation (0-1)")
    rain: Rain | None = Field(None, description="Rain data")
    snow: Snow | None = Field(None, description="Snow data")
    sys: SystemData = Field(..., description="System data")
    dt_txt: str = Field(..., description="Forecast time (ISO format, UTC)")

    @property
    def datetime(self) -> datetime:
        """Convert Unix timestamp to datetime."""
        return datetime.fromtimestamp(self.dt)

    @property
    def pop_percentage(self) -> int:
        """Get precipitation probability as percentage."""
        return int(self.pop * 100)


class City(BaseModel):
    """City information."""

    model_config = ConfigDict(frozen=True)

    id: int = Field(..., description="City ID")
    name: str = Field(..., description="City name")
    coord: Coordinates = Field(..., description="City coordinates")
    country: str = Field(..., description="Country code (e.g., GB, JP)")
    population: int | None = Field(None, description="City population")
    timezone: int = Field(..., description="Shift in seconds from UTC")
    sunrise: int = Field(..., description="Sunrise Unix timestamp (UTC)")
    sunset: int = Field(..., description="Sunset Unix timestamp (UTC)")

    @property
    def sunrise_datetime(self) -> datetime:
        """Convert sunrise timestamp to datetime."""
        return datetime.fromtimestamp(self.sunrise)

    @property
    def sunset_datetime(self) -> datetime:
        """Convert sunset timestamp to datetime."""
        return datetime.fromtimestamp(self.sunset)


class HourlyForecastResponse(BaseModel):
    """Complete hourly forecast API response."""

    model_config = ConfigDict(frozen=True)

    cod: str = Field(..., description="Internal parameter")
    message: int | str = Field(..., description="Internal parameter")
    cnt: int = Field(..., description="Number of timestamps returned")
    list: list[ForecastItem] = Field(..., alias="list", description="Forecast data list")
    city: City = Field(..., description="City information")


class ErrorResponse(BaseModel):
    """Error response model."""

    model_config = ConfigDict(frozen=True)

    error: str = Field(..., description="Error type")
    message: str = Field(..., description="Error message")
    details: dict | None = Field(None, description="Additional error details")


class ForecastQueryParams(BaseModel):
    """Query parameters for forecast requests."""

    model_config = ConfigDict(frozen=True)

    lat: float = Field(..., ge=-90, le=90, description="Latitude (-90 to 90)")
    lon: float = Field(..., ge=-180, le=180, description="Longitude (-180 to 180)")
    cnt: int | None = Field(None, ge=1, le=96, description="Number of timestamps (max 96)")
    units: Literal["standard", "metric", "imperial"] = Field(
        "metric", description="Units of measurement"
    )
    lang: str | None = Field(None, description="Language code (e.g., en, es, fr)")
