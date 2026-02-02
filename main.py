from typing import Any, Dict, List
from mcp.server.fastmcp import FastMCP
import requests
from fastapi import FastAPI
import os
import sys
import logging
from pythonjsonlogger import jsonlogger

"""
- Transports: STDIO (local dev) and Streamable HTTP (production)
- Exposes: get_current_weather, get_forecast, get_weather_alerts

Requirements:
- fastmcp, httpx, fastapi, uvicorn, python-json-logger

Run (stdio):
  MCP_TRANSPORT=stdio python "main.py"
Run (http):
  MCP_TRANSPORT=http python "main.py"
"""

TRANSPORT = os.getenv("MCP_TRANSPORT", "stdio").lower()

def setup_logging():
    logger = logging.getLogger()
    log_level = os.getenv("LOG_LEVEL", "INFO")
    logger.setLevel(log_level)

    if TRANSPORT == "stdio":
        handler = logging.StreamHandler(sys.stderr)
        formatter = logging.Formatter('%(levelname)s: %(message)s')
    else:
        handler = logging.StreamHandler()
        formatter = jsonlogger.JsonFormatter('%(asctime)s %(levelname)s %(name)s %(message)s')

    handler.setFormatter(formatter)
    logger.addHandler(handler)

setup_logging()
logger = logging.getLogger("weather-mcp")

mcp = FastMCP("WeatherMCPServer")
url = "https://api.open-meteo.com/v1/forecast"
app = mcp.get_fastapi_app()

CITY_DATA: Dict[str, Dict[str, float]] = {
    "new york": {"lat": 40.7128, "lon": -74.0060},
    "london": {"lat": 51.5074, "lon": -0.1278},
    "tokyo": {"lat": 35.6895, "lon": 139.6917},
    "sydney": {"lat": -33.8688, "lon": 151.2093},
    "san francisco": {"lat": 37.7749, "lon": -122.4194},
    "paris": {"lat": 48.8566, "lon": 2.3522},
    "berlin": {"lat": 52.52, "lon": 13.4050},
    "mumbai": {"lat": 19.0760, "lon": 72.8777},
    "sao paulo": {"lat": -23.5505, "lon": -46.6333},
    "cape town": {"lat": -33.9249, "lon": 18.4241},
}

def get_coords_for_city(city: str) -> Dict[str, float]:
    key = city.strip().lower()
    if key in CITY_DATA:
        return CITY_DATA[key]
    raise ValueError(f"City '{city}' not supported. Supported: {', '.join(CITY_DATA.keys())}")

def fetch_open_meteo_response(params: Dict[str, Any]) -> Dict[str, Any]:
    response = requests.get(url, params=params)
    response.raise_for_status()
    return response.json()

@mcp.resource("weather://cities/supported")
def get_supported_cities() -> List[str]:
    """Return a list of supported cities for weather data."""
    return list(CITY_DATA.keys())

@mcp.tool()
def get_current_weather(city: str) -> Dict[str, Any]:
    """Returns temperature, conditions, humidity, wind for a given city."""
    coords = get_coords_for_city(city)
    params = {
        "latitude": coords["lat"],
        "longitude": coords["lon"],
        "current_weather": True,
        "timezone": "auto"
    }
    data = fetch_open_meteo_response(params)
    current = data.get("current_weather", {})
    return {
        "city": city.title(),
        "temperature": current.get("temperature"),
        "wind_speed": current.get("windspeed"),
        "condition_code": current.get("weathercode")
    }

@mcp.tool()
def get_forecast(city: str, days: int) -> Dict[str, Any]: 
    """Returns 1-7 day forecast (validate days) for a given city."""
    if not 1 <= days <= 7:
        return f"Error: Invalid number of days. Please specify between 1 and 7."
    
    coords = get_coords_for_city(city)
    params = {
        "latitude": coords["lat"],
        "longitude": coords["lon"],
        "daily": ",".join(["temperature_2m_max", "temperature_2m_min", "weathercode", "precipitation_sum"]),
        "timezone": "auto",
        "forecast_days": days,
    }
    data = fetch_open_meteo_response(params)

    daily = data.get("daily", {})
    forecasts = []
    for i in range(len(daily.get("time", []))):
        forecasts.append({
            "date": daily["time"][i],
            "max_temp": daily["temperature_2m_max"][i],
            "min_temp": daily["temperature_2m_min"][i],
            "code": daily["weathercode"][i]
        })

    return {"city": city.title(), "forecast": forecasts}

@mcp.tool()
def get_weather_alerts(city: str) -> str:
    """Fetch weather alerts for a given city."""
    coords = get_coords_for_city(city)

    params = {
        "latitude": coords["lat"],
        "longitude": coords["lon"],
        "current_weather": "true",
        "timezone": "auto"
    }

    try: 
        data = fetch_open_meteo_response(params)
        current = data.get("current_weather", {})
        temp = current.get("temperature")
        windspeed = current.get("windspeed")
        weather_code = current.get("weathercode")

        alert_status = "STABLE"
        if weather_code in [95, 96, 99]:
            alert_status = "ALERT: Severe Thunderstorms detected in the area!"
        elif windspeed > 40:
            alert_status = "WARNING: High wind speeds detected!"
        elif temp < -10:
            alert_status = "ADVISORY: Extreme cold warning."

        return (f"Current Weather in {city.title()}:\n"
                f"- Temperature: {temp}°C\n"
                f"- Wind Speed: {windspeed} km/h\n"
                f"- Status: {alert_status}")
    
    except Exception as e:
        return f"Failed to fetch data: {str(e)}"

@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "weather-mcp"}
                   
if __name__ == "__main__":
    if TRANSPORT == "http":
        logger.info("Starting Weather MCP in HTTP mode")
        mcp.run(transport="sse")
    else:
        logger.info("Starting Weather MCP in STDIO mode")
        mcp.run(transport="stdio")