"""Custom exceptions for the weather API."""


class WeatherAPIError(Exception):
    """Base exception for weather API errors."""

    def __init__(self, message: str, status_code: int = 500, details: dict | None = None):
        self.message = message
        self.status_code = status_code
        self.details = details or {}
        super().__init__(self.message)


class APIKeyError(WeatherAPIError):
    """Exception for API key authentication errors."""

    def __init__(self, message: str = "Invalid API key"):
        super().__init__(message, status_code=401)


class RateLimitError(WeatherAPIError):
    """Exception for rate limit errors."""

    def __init__(self, message: str = "Rate limit exceeded"):
        super().__init__(message, status_code=429)


class NotFoundError(WeatherAPIError):
    """Exception for not found errors."""

    def __init__(self, message: str = "Resource not found"):
        super().__init__(message, status_code=404)


class ValidationError(WeatherAPIError):
    """Exception for validation errors."""

    def __init__(self, message: str, details: dict | None = None):
        super().__init__(message, status_code=422, details=details)
