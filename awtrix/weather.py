"""Current weather from Open-Meteo, and the weather app payload.

Open-Meteo is free and keyless, so the only configuration is the location
(WEATHER_LAT / WEATHER_LON in .env). Without it the app is removed.
"""

from __future__ import annotations

import time

import requests

from .config import (
    WEATHER_BACKOFF_MAX,
    WEATHER_ICONS,
    WEATHER_INTERVAL,
    WEATHER_LAT,
    WEATHER_LON,
    WEATHER_POLL,
    WEATHER_STALE_AFTER,
    WEATHER_TEMP_COLORS,
    WEATHER_URL,
    log,
)


def condition(code: int, is_day: bool) -> str:
    """Collapse a WMO weather code into one of the WEATHER_ICONS keys."""
    if code in (0, 1):
        return "clear" if is_day else "night"
    if code == 2:
        return "partly" if is_day else "cloud"
    if code == 3:
        return "cloud"
    if code in (45, 48):
        return "fog"
    if code in (71, 73, 75, 77, 85, 86):
        return "snow"
    if code >= 95:
        return "thunder"
    if 51 <= code <= 82:  # drizzle, rain, freezing rain, showers
        return "rain"
    return "cloud"


def fetch_weather() -> dict | None:
    """Current temperature and condition, or None on any failure."""
    if WEATHER_LAT is None or WEATHER_LON is None:
        return None
    try:
        r = requests.get(
            WEATHER_URL,
            params={
                "latitude": WEATHER_LAT,
                "longitude": WEATHER_LON,
                "current": "temperature_2m,weather_code,is_day",
            },
            timeout=10,
        )
        r.raise_for_status()
        current = r.json()["current"]
        return {
            "temp": float(current["temperature_2m"]),
            "condition": condition(int(current["weather_code"]), bool(current["is_day"])),
        }
    except (requests.RequestException, ValueError, KeyError, TypeError) as e:
        log.warning("weather fetch failed: %s", e)
        return None


_poll: dict = {"at": 0.0, "wait": 0.0, "data": None, "fetched": 0.0}


def weather() -> dict | None:
    """The last good reading, polled sparsely; None once it goes stale."""
    if WEATHER_LAT is None or WEATHER_LON is None:
        return None

    now = time.time()
    if now - _poll["at"] >= _poll["wait"]:
        fresh = fetch_weather()
        _poll["at"] = now
        if fresh:
            _poll.update(wait=WEATHER_POLL, data=fresh, fetched=now)
        else:
            backoff = _poll["wait"] * 2 if _poll["wait"] else WEATHER_POLL
            _poll["wait"] = min(backoff, WEATHER_BACKOFF_MAX)
            log.info("retrying weather in %ds", _poll["wait"])

    if not _poll["data"] or now - _poll["fetched"] > WEATHER_STALE_AFTER:
        return None
    return _poll["data"]


def temp_colour(temp: float) -> str:
    for limit, colour in WEATHER_TEMP_COLORS:
        if temp < limit:
            return colour
    return WEATHER_TEMP_COLORS[-1][1]


def render_weather(wx) -> dict | None:
    """Temperature beside a condition icon; None removes the app."""
    if not wx:
        return None
    return {
        "text": f"{round(wx['temp'])}°",
        "color": temp_colour(wx["temp"]),
        "icon": WEATHER_ICONS[wx["condition"]],
        "textCase": 2,
        "center": True,
        "lifetime": WEATHER_INTERVAL * 3,
        "lifetimeMode": 0,
    }
