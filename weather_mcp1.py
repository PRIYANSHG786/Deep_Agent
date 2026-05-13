from fastmcp import FastMCP
import httpx

mcp = FastMCP("weather")

# Simple mapping for weather codes
WEATHER_CODES = {
    0: "clear",
    1: "mainly clear",
    2: "partly cloudy",
    3: "overcast",
    45: "fog",
    48: "depositing rime fog",
    51: "light drizzle",
    61: "rain",
    71: "snow",
    80: "rain showers",
    95: "thunderstorm",
}

async def geocode_city(city: str):
    url = "https://geocoding-api.open-meteo.com/v1/search"
    async with httpx.AsyncClient() as client:
        r = await client.get(url, params={"name": city, "count": 1})
        r.raise_for_status()
        data = r.json()

    if not data.get("results"):
       return {
        "error": "Location not found",
        "message": f"Could not find coordinates for {location}"
    }

    result = data["results"][0]
    return result["latitude"], result["longitude"], result["name"]


@mcp.tool()
async def get_weather(location: str):
    lat, lon, name = await geocode_city(location)

    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": lat,
        "longitude": lon,
        "current_weather": True,
    }

    async with httpx.AsyncClient() as client:
        r = await client.get(url, params=params)
        r.raise_for_status()
        data = r.json()

    current = data["current_weather"]
    condition = WEATHER_CODES.get(
        current["weathercode"], "unknown"
    )

    return {
        "location": name,
        "condition": condition,
        "temperature_c": current["temperature"],
        "wind_kph": current["windspeed"],
        "time": current["time"],
    }


if __name__ == "__main__":
    print("🚀 MCP Weather Server starting (HTTP mode)...")
    mcp.run(transport="http", host="127.0.0.1", port=8001)
