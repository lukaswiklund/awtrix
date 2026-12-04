"""Argument parsing and the poll loop."""

from __future__ import annotations

import argparse
import logging
import sys
import time

from .claude import claude_usage, render_claude, render_claude_fable, render_claude_week
from .codex import codex_usage, render_codex, render_codex_week
from .config import (
    AWTRIX_IP,
    BG_ICONS,
    BG_INTERVAL,
    CLAUDE_APP,
    CLAUDE_FABLE_APP,
    CLAUDE_INTERVAL,
    CLAUDE_WEEK_APP,
    CODEX_APP,
    CODEX_INTERVAL,
    CODEX_WEEK_APP,
    DISABLED,
    FEATURES,
    WEATHER_APP,
    WEATHER_ICONS,
    WEATHER_INTERVAL,
    feature_list,
    log,
)
from .dexcom import Dexcom, check_alarm, render_bg
from .icons import install_icons
from .transport import push_app
from .weather import render_weather, weather

# The device apps each feature owns, removed when the feature is disabled.
FEATURE_APPS = {
    "glucose": ("bg",),
    "usage": (CLAUDE_APP, CLAUDE_WEEK_APP, CLAUDE_FABLE_APP, CODEX_APP, CODEX_WEEK_APP),
    "weather": (WEATHER_APP,),
}


def enabled_features(disabled: set[str]) -> set[str]:
    unknown = disabled - set(FEATURES)
    if unknown:
        raise SystemExit(
            f"unknown feature(s) to disable: {', '.join(sorted(unknown))} "
            f"(choose from {', '.join(FEATURES)})"
        )
    return set(FEATURES) - disabled


def remove_disabled(enabled: set[str]) -> None:
    """Delete the apps of disabled features so old frames don't linger."""
    for feature, apps in FEATURE_APPS.items():
        if feature not in enabled:
            log.info("%s disabled", feature)
            for app in apps:
                push_app(app, None)


def selftest(enabled: set[str]) -> None:
    """Push dummy values so the layout can be checked without credentials."""
    log.info("pushing dummy apps to %s", AWTRIX_IP)
    remove_disabled(enabled)
    if "glucose" in enabled:
        _selftest_glucose()
    if "usage" in enabled:
        _selftest_usage()
    if "weather" in enabled:
        _selftest_weather()
    log.info("done — check the device")


def _selftest_glucose() -> None:
    push_app("bg", {"text": [{"t": "5.4", "c": "00E000"}, {"t": "/", "c": "00E000"}],
                    "icon": BG_ICONS["in_range"], "textCase": 2, "center": True})


def _selftest_usage() -> None:
    push_app(CLAUDE_APP, {"text": [{"t": "24%", "c": "FFFFFF"},
                                   {"t": " 2h13", "c": "808080"}],
                          "textCase": 2, "progress": 24,
                          "progressC": "#00E000", "progressBC": "#202020"})
    push_app(CLAUDE_WEEK_APP, {"text": [{"t": "67%", "c": "00A0FF"},
                                        {"t": " 3d", "c": "808080"}],
                               "textCase": 2, "progress": 67,
                               "progressC": "#FFD000", "progressBC": "#202020"})
    push_app(CLAUDE_FABLE_APP, {"text": [{"t": "12%", "c": "FF8000"},
                                         {"t": " 3d", "c": "808080"}],
                                "textCase": 2, "progress": 12,
                                "progressC": "#00E000", "progressBC": "#202020"})
    push_app(CODEX_APP, {"text": [{"t": "31%", "c": "10A37F"},
                                  {"t": " 1h42", "c": "808080"}],
                         "textCase": 2, "progress": 31,
                         "progressC": "#00E000", "progressBC": "#202020"})
    push_app(CODEX_WEEK_APP, {"text": [{"t": "58%", "c": "A970FF"},
                                       {"t": " 4d", "c": "808080"}],
                              "textCase": 2, "progress": 58,
                              "progressC": "#00E000", "progressBC": "#202020"})


def _selftest_weather() -> None:
    push_app(WEATHER_APP, {"text": "-3°", "color": "60B0FF",
                           "icon": WEATHER_ICONS["snow"], "textCase": 2, "center": True})


def run(enabled: set[str], once: bool = False) -> None:
    dexcom = Dexcom()
    state: dict = {}
    next_bg = 0.0
    next_claude = 0.0
    next_codex = 0.0
    next_weather = 0.0

    # Older versions pushed a sparkline app; drop it so it doesn't linger.
    push_app("bgtrend", None)
    remove_disabled(enabled)

    while True:
        now = time.monotonic()

        if "glucose" in enabled and now >= next_bg:
            readings = dexcom.readings()
            push_app("bg", render_bg(readings))
            check_alarm(readings, state)
            next_bg = now + BG_INTERVAL

        if "usage" in enabled and now >= next_claude:
            usage = claude_usage()
            push_app(CLAUDE_APP, render_claude(usage))
            push_app(CLAUDE_WEEK_APP, render_claude_week(usage))
            push_app(CLAUDE_FABLE_APP, render_claude_fable(usage))
            next_claude = now + CLAUDE_INTERVAL

        if "usage" in enabled and now >= next_codex:
            usage = codex_usage()
            push_app(CODEX_APP, render_codex(usage))
            push_app(CODEX_WEEK_APP, render_codex_week(usage))
            next_codex = now + CODEX_INTERVAL

        if "weather" in enabled and now >= next_weather:
            push_app(WEATHER_APP, render_weather(weather()))
            next_weather = now + WEATHER_INTERVAL

        if once:
            return

        time.sleep(5)


def main() -> None:
    ap = argparse.ArgumentParser(
        prog="awtrix",
        description="Bridge Dexcom G7 glucose, Claude/Codex plan usage and the weather to an AWTRIX 3.",
    )
    ap.add_argument("--once", action="store_true", help="single pass then exit")
    ap.add_argument("--selftest", action="store_true", help="push dummy values")
    ap.add_argument("--install-icons", action="store_true",
                    help="upload icons/*.jpg to the device, then exit")
    ap.add_argument("--disable", action="append", default=[], metavar="FEATURE",
                    help=f"turn off a feature ({', '.join(FEATURES)}); repeat or "
                         "comma-separate, adds to DISABLE in .env")
    ap.add_argument("-v", "--verbose", action="store_true")
    args = ap.parse_args()
    enabled = enabled_features(DISABLED | feature_list(",".join(args.disable)))

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
    )

    if args.install_icons:
        install_icons()
        return

    if args.selftest:
        selftest(enabled)
        return

    try:
        run(enabled, once=args.once)
    except KeyboardInterrupt:
        sys.exit(0)
