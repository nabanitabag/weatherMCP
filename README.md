# Weather MCP Server

Provides weather data to LLM clients using Open-Meteo (free, no API key required).

Features:
- get_current_weather(city): temperature, conditions, humidity, wind
- get_forecast(city, days): 1-7 day forecast
- get_weather_alerts(city): derived alerts from forecast (heavy rain, high wind, severe codes)
- Resource `weather://cities/supported`: list of supported cities

Transports:
- STDIO: MCP_TRANSPORT=stdio (local development)
- HTTP: MCP_TRANSPORT=http (production; exposes FastAPI endpoints and /health)

Docker:
- Multi-stage Dockerfile, non-root user, healthcheck
- docker-compose.yml with resource limits and health check

Logging:
- STDIO transport logs to stderr (human friendly)
- HTTP transport logs in JSON format (stdout)

Setup:
1. Build image: `docker-compose build`
2. Run: `docker-compose up`

Client example config available in `claude_desktop_config.json`.
# weatherMCP
