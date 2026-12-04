"""Settings, thresholds and palettes.

Everything tunable lives here as a literal -- edit this file to change
behaviour. Only the device address and the Dexcom credentials come from the
environment (a .env in the project root is loaded first; real environment
variables win over it), so they stay out of the source.
"""

from __future__ import annotations

import logging
import os
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
ICONS_DIR = PROJECT_ROOT / "icons"

load_dotenv(PROJECT_ROOT / ".env")

log = logging.getLogger("awtrix")

# ------------------------------------------------------------------ device ----

# The device's address on the LAN. Required: transport.py cannot guess it.
AWTRIX_IP = os.environ.get("AWTRIX_IP")

# ---------------------------------------------------------------- features ----

# Each feature can be switched off with DISABLE in .env, a comma-separated list
# of these names (e.g. DISABLE=usage,weather). A disabled feature is never
# polled and its apps are removed from the device at startup.
FEATURES = ("glucose", "usage", "weather")


def feature_list(value: str | None) -> set[str]:
    return {n.strip().lower() for n in (value or "").split(",") if n.strip()}


DISABLED = feature_list(os.environ.get("DISABLE"))

# ------------------------------------------------------------------ dexcom ----

# Kept optional so --selftest runs without credentials; Dexcom._connect()
# raises a clear error if they are missing when a real fetch is attempted.
DEXCOM_USERNAME = os.environ.get("DEXCOM_USERNAME")
DEXCOM_PASSWORD = os.environ.get("DEXCOM_PASSWORD")
DEXCOM_REGION = "ous"                                      # us | ous | jp

# Thresholds are in UNITS. Set UNITS = "mgdl" to switch, and rescale these.
UNITS = "mmol"
URGENT_LOW = 3.0
LOW = 3.9
HIGH = 10.0
URGENT_HIGH = 13.9

BG_INTERVAL = 60
STALE_AFTER = 900                                          # 15 min

# ------------------------------------------------------------------ claude ----

# Plan usage comes from the account endpoint Claude Code itself calls to fill
# `cachedUsageUtilization` in ~/.claude.json, authenticated with the OAuth
# token Claude Code stores in the login keychain. Undocumented and internal:
# unavailable usage removes the app when there is no cached data.
USAGE_URL = "https://api.anthropic.com/api/oauth/usage"
USAGE_POLL = 300
# The endpoint is rate-limited and shared with Claude Code itself, so a failed
# poll waits longer each time (doubling from USAGE_POLL) instead of retrying at
# the normal cadence -- asking again every five minutes is how a 429 stays a
# 429. A success resets it. Capped so a transient outage still recovers within
# the hour without a restart.
USAGE_BACKOFF_MAX = 3600
CREDS_KEYCHAIN = "Claude Code-credentials"
CREDS_FILE = os.path.expanduser("~/.claude/.credentials.json")
CLAUDE_INTERVAL = 60
# One app per window rather than one combined: "24% 2h13 19%w" runs past 32px
# and scrolls, which leaves the 5h percent off-screen half the time. The device
# cycles frames anyway, so each window gets its own.
CLAUDE_APP = "claude"
CLAUDE_WEEK_APP = "claudew"
CLAUDE_FABLE_APP = "claudef"

# The frames look identical and 32px leaves no room for a label, so the
# percent's colour names the window instead: white = 5h, blue = 7-day (all
# models), orange = 7-day Fable. Severity stays on the progress bar.
CLAUDE_WINDOW_COLORS = {
    "five_hour": "#FFFFFF",
    "seven_day": "#00A0FF",
    "fable": "#FF8000",
}

# ------------------------------------------------------------------- codex ----

# Codex exposes ChatGPT plan usage through its supported local app-server
# protocol. The CLI owns OAuth refresh and reads ~/.codex/auth.json, so the
# bridge never handles the token itself.
CODEX_COMMAND = "codex"
CODEX_USAGE_POLL = 300
CODEX_USAGE_BACKOFF_MAX = 3600
CODEX_RPC_TIMEOUT = 15
CODEX_INTERVAL = 60
CODEX_APP = "codex"
CODEX_WEEK_APP = "codexw"

# Codex windows are green/purple so they remain distinguishable from Claude's
# otherwise identical white/blue frames on a 32px display.
CODEX_WINDOW_COLORS = {
    "short": "#10A37F",
    "week": "#A970FF",
}

# ----------------------------------------------------------------- weather ----

# Current conditions from Open-Meteo (free, no API key). The location comes
# from the environment like the other personal values; leave it unset and the
# weather app is simply removed.
def _coord(name: str) -> float | None:
    try:
        return float(os.environ[name])
    except (KeyError, ValueError):
        return None


WEATHER_LAT = _coord("WEATHER_LAT")
WEATHER_LON = _coord("WEATHER_LON")
WEATHER_URL = "https://api.open-meteo.com/v1/forecast"
# Open-Meteo's "current" values update every 15 minutes; polling faster only
# returns the same numbers.
WEATHER_POLL = 600
WEATHER_BACKOFF_MAX = 3600
# Drop the app rather than show an hours-old temperature as current.
WEATHER_STALE_AFTER = 3 * 3600
WEATHER_INTERVAL = 60
WEATHER_APP = "weather"

# Text colour by temperature (degrees C): the first band whose upper limit the
# temperature is below wins.
WEATHER_TEMP_COLORS = (
    (0, "#60B0FF"),                                        # freezing
    (20, "#FFFFFF"),
    (28, "#FFD000"),
    (float("inf"), "#FF6000"),                             # hot
)

# 8x8 condition icons on the device's /ICONS (uploaded by --install-icons).
WEATHER_ICONS = {
    "clear": "wxclear",
    "night": "wxnight",
    "partly": "wxpartly",
    "cloud": "wxcloud",
    "fog": "wxfog",
    "rain": "wxrain",
    "snow": "wxsnow",
    "thunder": "wxthunder",
}

# ------------------------------------------------------- icons and colours ----

# 8x8 droplets on the device's /ICONS, one per range. Keys match COLORS.
# Set BG_ICON to pin one icon instead (e.g. "32045", the LaMetric blood drop).
BG_ICONS = {
    "urgent_low": "bgvlow",
    "low": "bglow",
    "in_range": "bgok",
    "high": "bghigh",
    "urgent_high": "bgvhigh",
    "stale": "bgstale",
}
BG_ICON = None
CLAUDE_ICON = None
CODEX_ICON = None

COLORS = {
    "urgent_low": "#FF0000",
    "low": "#FF6600",
    "in_range": "#00E000",
    "high": "#FFD000",
    "urgent_high": "#FF3030",
    "stale": "#606060",
    "error": "#FF00FF",
}

# pydexcom trend_direction -> ASCII arrow. The AWTRIX bitmap font has no
# Unicode arrows, so "↗" would render as garbage.
ARROWS = {
    "DoubleUp": "^^",
    "SingleUp": "^",
    "FortyFiveUp": "/",
    "Flat": "-",
    "FortyFiveDown": "\\",
    "SingleDown": "v",
    "DoubleDown": "vv",
    "None": "",
    "NotComputable": "?",
    "RateOutOfRange": "!",
}
