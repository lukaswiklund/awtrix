import unittest
from unittest.mock import patch

from awtrix import weather
from awtrix.weather import condition, render_weather


class ConditionTests(unittest.TestCase):
    def test_clear_sky_is_sun_by_day_and_moon_by_night(self):
        self.assertEqual(condition(0, True), "clear")
        self.assertEqual(condition(1, False), "night")

    def test_partly_cloudy_at_night_is_plain_cloud(self):
        self.assertEqual(condition(2, True), "partly")
        self.assertEqual(condition(2, False), "cloud")

    def test_precipitation_codes(self):
        self.assertEqual(condition(53, True), "rain")      # drizzle
        self.assertEqual(condition(66, True), "rain")      # freezing rain
        self.assertEqual(condition(81, True), "rain")      # showers
        self.assertEqual(condition(73, True), "snow")
        self.assertEqual(condition(86, True), "snow")      # snow showers
        self.assertEqual(condition(95, True), "thunder")
        self.assertEqual(condition(48, True), "fog")


class RenderTests(unittest.TestCase):
    def test_no_data_removes_app(self):
        self.assertIsNone(render_weather(None))

    def test_payload(self):
        payload = render_weather({"temp": -2.6, "condition": "snow"})
        self.assertEqual(payload["text"], "-3°")
        self.assertEqual(payload["icon"], "wxsnow")
        self.assertEqual(payload["color"], "#60B0FF")

    def test_small_negative_rounds_to_plain_zero(self):
        self.assertEqual(render_weather({"temp": -0.4, "condition": "cloud"})["text"], "0°")

    def test_colour_bands(self):
        self.assertEqual(weather.temp_colour(0), "#FFFFFF")
        self.assertEqual(weather.temp_colour(25), "#FFD000")
        self.assertEqual(weather.temp_colour(31), "#FF6000")


class PollTests(unittest.TestCase):
    def setUp(self):
        weather._poll.update(at=0.0, wait=0.0, data=None, fetched=0.0)
        patcher = patch.multiple(weather, WEATHER_LAT=59.3, WEATHER_LON=18.1)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_unset_location_returns_none_without_fetching(self):
        with patch.multiple(weather, WEATHER_LAT=None), \
             patch.object(weather, "fetch_weather") as fetch:
            self.assertIsNone(weather.weather())
        fetch.assert_not_called()

    def test_failure_keeps_last_reading_and_backs_off(self):
        reading = {"temp": 4.0, "condition": "rain"}
        with patch.object(weather, "fetch_weather", return_value=reading), \
             patch.object(weather.time, "time", return_value=1000.0):
            self.assertEqual(weather.weather(), reading)

        with patch.object(weather, "fetch_weather", return_value=None), \
             patch.object(weather.time, "time", return_value=1000.0 + weather.WEATHER_POLL):
            self.assertEqual(weather.weather(), reading)
        self.assertEqual(weather._poll["wait"], weather.WEATHER_POLL * 2)

    def test_stale_reading_is_dropped(self):
        reading = {"temp": 4.0, "condition": "rain"}
        with patch.object(weather, "fetch_weather", return_value=reading), \
             patch.object(weather.time, "time", return_value=1000.0):
            weather.weather()

        later = 1000.0 + weather.WEATHER_STALE_AFTER + 1
        with patch.object(weather, "fetch_weather", return_value=None), \
             patch.object(weather.time, "time", return_value=later):
            self.assertIsNone(weather.weather())


if __name__ == "__main__":
    unittest.main()
