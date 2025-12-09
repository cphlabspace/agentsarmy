# Weather Forecast API

Production-ready **FastAPI** wrapper for the OpenWeatherMap Hourly Forecast API. Built with modern Python async patterns, Pydantic V2 validation, Redis caching, and comprehensive error handling.

## 🚀 Features

- ⚡ **Async-first design** with httpx and FastAPI
- 🔒 **Type-safe** with Pydantic V2 models
- 💾 **Redis caching** for improved performance
- 📊 **OpenAPI documentation** (Swagger/ReDoc)
- 🐳 **Docker & Docker Compose** ready
- 🧪 **Comprehensive testing** with pytest
- 📝 **Structured logging** with Loguru
- 🛡️ **Error handling** with custom exceptions
- 🌍 **CORS support** for web applications
- 🔄 **Health checks** and monitoring

## 📋 Requirements

- Python 3.12+
- OpenWeatherMap Pro API key ([Get one here](https://openweathermap.org/price))
- Redis (optional, for caching)

## 🔧 Installation

### Using Docker (Recommended)

1. Clone the repository:
```bash
git clone <repository-url>
cd weather-api
```

2. Create `.env` file:
```bash
cp .env.example .env
# Edit .env and add your OpenWeatherMap API key
```

3. Run with Docker Compose:
```bash
docker-compose up -d
```

The API will be available at `http://localhost:8000`

### Local Installation

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Create `.env` file with your configuration:
```bash
OPENWEATHER_API_KEY=your_api_key_here
REDIS_ENABLED=false  # Set to true if you have Redis running
```

3. Run the application:
```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

## 📖 API Documentation

### Interactive Documentation

Once the server is running, visit:
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

### Endpoints

#### `GET /forecast/hourly`

Get hourly weather forecast for up to 4 days (96 timestamps).

**Query Parameters:**

| Parameter | Type | Required | Description | Example |
|-----------|------|----------|-------------|---------|
| `lat` | float | Yes | Latitude (-90 to 90) | `44.34` |
| `lon` | float | Yes | Longitude (-180 to 180) | `10.99` |
| `cnt` | int | No | Number of timestamps (1-96) | `24` |
| `units` | string | No | Units: `standard`, `metric`, `imperial` | `metric` |
| `lang` | string | No | Language code (e.g., `en`, `es`) | `en` |

**Example Request:**

```bash
curl "http://localhost:8000/forecast/hourly?lat=44.34&lon=10.99&units=metric&cnt=24"
```

**Example Response:**

```json
{
  "cod": "200",
  "message": 0,
  "cnt": 24,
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
        "grnd_level": 1013
      },
      "weather": [
        {
          "id": 500,
          "main": "Rain",
          "description": "light rain",
          "icon": "10d"
        }
      ],
      "clouds": {
        "all": 97
      },
      "wind": {
        "speed": 1.06,
        "deg": 66,
        "gust": 2.16
      },
      "visibility": 10000,
      "pop": 0.32,
      "rain": {
        "1h": 0.13
      },
      "sys": {
        "pod": "d"
      },
      "dt_txt": "2024-08-30 15:00:00"
    }
  ],
  "city": {
    "id": 3163858,
    "name": "Zocca",
    "coord": {
      "lat": 44.34,
      "lon": 10.99
    },
    "country": "IT",
    "timezone": 7200,
    "sunrise": 1693370187,
    "sunset": 1693417048
  }
}
```

#### `GET /health`

Health check endpoint that verifies OpenWeatherMap API connectivity.

**Example:**

```bash
curl http://localhost:8000/health
```

**Response:**

```json
{
  "status": "healthy",
  "openweathermap_api": "connected"
}
```

## 🔑 Configuration

All configuration is done via environment variables (see `.env.example`):

| Variable | Description | Default |
|----------|-------------|---------|
| `OPENWEATHER_API_KEY` | Your OpenWeatherMap API key | **Required** |
| `OPENWEATHER_BASE_URL` | Base URL for API | `https://pro.openweathermap.org/data/2.5` |
| `REDIS_ENABLED` | Enable Redis caching | `false` |
| `REDIS_HOST` | Redis host | `localhost` |
| `REDIS_PORT` | Redis port | `6379` |
| `CACHE_TTL` | Cache time-to-live (seconds) | `3600` |
| `DEBUG` | Debug mode | `false` |

## 🧪 Testing

Run tests with pytest:

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=app --cov-report=html

# Run specific test file
pytest tests/test_client.py -v
```

## 🏗️ Project Structure

```
weather-api/
├── app/
│   ├── __init__.py
│   ├── main.py              # FastAPI application
│   ├── config.py            # Settings with Pydantic
│   ├── models.py            # Pydantic V2 models
│   ├── client.py            # Async OpenWeatherMap client
│   ├── dependencies.py      # FastAPI dependencies
│   └── exceptions.py        # Custom exceptions
├── tests/
│   ├── __init__.py
│   ├── test_client.py
│   └── test_endpoints.py
├── .env.example
├── .gitignore
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
└── README.md
```

## 🚀 Production Deployment

### Performance Optimization

1. **Use multiple workers** with Gunicorn:
```bash
gunicorn app.main:app \
    --workers 4 \
    --worker-class uvicorn.workers.UvicornWorker \
    --bind 0.0.0.0:8000
```

2. **Enable Redis caching** to reduce API calls and improve response times

3. **Set up rate limiting** to protect your API key quota

### Monitoring

- Health check endpoint: `GET /health`
- Structured JSON logs for aggregation
- OpenAPI metrics at `/docs`

### Kubernetes Deployment

Example deployment configuration:

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: weather-api
spec:
  replicas: 3
  selector:
    matchLabels:
      app: weather-api
  template:
    metadata:
      labels:
        app: weather-api
    spec:
      containers:
      - name: weather-api
        image: weather-api:1.0.0
        ports:
        - containerPort: 8000
        env:
        - name: OPENWEATHER_API_KEY
          valueFrom:
            secretKeyRef:
              name: weather-api-secrets
              key: api-key
        - name: REDIS_ENABLED
          value: "true"
        - name: REDIS_HOST
          value: "redis-service"
        livenessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 10
          periodSeconds: 30
```

## 📊 Architecture Highlights

### Async-First Design
- All I/O operations use `async/await`
- HTTP client connection pooling with httpx
- Efficient concurrent request handling

### Type Safety
- Pydantic V2 models with strict validation
- Full type hints throughout codebase
- Runtime validation of API responses

### Caching Strategy
- Optional Redis caching layer
- Automatic cache key generation
- Configurable TTL per environment

### Error Handling
- Custom exception hierarchy
- Proper HTTP status codes
- Detailed error messages with context

## 🤝 Contributing

Contributions are welcome! Please:
1. Fork the repository
2. Create a feature branch
3. Add tests for new functionality
4. Submit a pull request

## 📝 License

MIT License - see LICENSE file for details

## 🔗 Resources

- [OpenWeatherMap API Documentation](https://openweathermap.org/api/hourly-forecast)
- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [Pydantic V2 Documentation](https://docs.pydantic.dev/)
- [Redis Documentation](https://redis.io/docs/)

## 💡 Example Use Cases

- **Weather dashboards** - Build real-time weather visualizations
- **Mobile apps** - Backend API for weather applications
- **IoT devices** - Forecast data for smart home automation
- **Agricultural systems** - Weather-based decision making
- **Travel planning** - Multi-day forecast integration
- **Event management** - Weather-aware scheduling

---

**Built with** ❤️ **using FastAPI and modern Python async patterns**
