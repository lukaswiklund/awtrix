import unittest
from unittest.mock import patch

from awtrix import cli
from awtrix.config import feature_list


class FeatureTests(unittest.TestCase):
    def test_feature_list_parses_comma_separated_names(self):
        self.assertEqual(feature_list(" Usage, weather ,,"), {"usage", "weather"})
        self.assertEqual(feature_list(None), set())

    def test_enabled_features_drops_disabled(self):
        self.assertEqual(cli.enabled_features({"usage"}), {"glucose", "weather"})
        self.assertEqual(cli.enabled_features(set()), {"glucose", "usage", "weather"})

    def test_unknown_feature_is_rejected(self):
        with self.assertRaises(SystemExit):
            cli.enabled_features({"glucoes"})

    def test_disabled_feature_is_removed_and_not_polled(self):
        pushed = []
        with patch.object(cli, "push_app", lambda name, payload: pushed.append((name, payload))), \
             patch.object(cli, "claude_usage") as claude, \
             patch.object(cli, "codex_usage") as codex, \
             patch.object(cli, "weather", return_value=None), \
             patch.object(cli.Dexcom, "readings") as readings:
            cli.run({"weather"}, once=True)

        readings.assert_not_called()
        claude.assert_not_called()
        codex.assert_not_called()
        for app in cli.FEATURE_APPS["glucose"] + cli.FEATURE_APPS["usage"]:
            self.assertIn((app, None), pushed)
        self.assertIn(("weather", None), pushed)          # rendered, no data


if __name__ == "__main__":
    unittest.main()
