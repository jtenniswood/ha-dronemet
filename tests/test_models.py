"""Tests for drone profiles and limit validation."""

from dataclasses import replace
from unittest import TestCase

from custom_components.drone_met.const import CONF_DRONE_MODEL
from custom_components.drone_met.models import (
    DEFAULT_DRONE_MODEL,
    DRONE_CUSTOM,
    DRONE_PROFILES,
    MINI_4_PRO_THRESHOLDS,
    get_profile,
    validate_thresholds,
)


class ModelTests(TestCase):
    """Verify documented manufacturer data and configurable limits."""

    def test_mini_4_pro_profile(self) -> None:
        profile = DRONE_PROFILES[DEFAULT_DRONE_MODEL]
        self.assertEqual(profile.name, "DJI Mini 4 Pro")
        self.assertEqual(profile.official_max_wind_ms, 10.7)
        self.assertEqual(profile.official_temperature_min_c, -10)
        self.assertEqual(profile.official_temperature_max_c, 40)

    def test_default_limits_are_consistent(self) -> None:
        for key, profile in DRONE_PROFILES.items():
            with self.subTest(profile=key):
                self.assertIs(get_profile({CONF_DRONE_MODEL: key}), profile)
                self.assertEqual(key, profile.key)
                self.assertTrue(validate_thresholds(profile.thresholds))
                if key == DRONE_CUSTOM:
                    continue
                self.assertIsNotNone(profile.official_max_wind_ms)
                self.assertLessEqual(
                    profile.thresholds.wind_hard_max, profile.official_max_wind_ms
                )
                self.assertLessEqual(
                    profile.thresholds.gust_hard_max, profile.official_max_wind_ms
                )
                if profile.official_temperature_min_c is not None:
                    self.assertGreaterEqual(
                        profile.thresholds.temperature_hard_min,
                        profile.official_temperature_min_c,
                    )
                if profile.official_temperature_max_c is not None:
                    self.assertLessEqual(
                        profile.thresholds.temperature_hard_max,
                        profile.official_temperature_max_c,
                    )

    def test_legacy_limits_use_the_published_range_conservatively(self) -> None:
        profile = get_profile({CONF_DRONE_MODEL: "dji_mini_2"})
        self.assertEqual(profile.official_max_wind_ms, 10.5)
        self.assertEqual(profile.thresholds.wind_hard_max, 8.5)
        self.assertEqual(profile.thresholds.gust_hard_max, 8.5)

    def test_unknown_profile_uses_original_defaults(self) -> None:
        self.assertIs(
            get_profile({CONF_DRONE_MODEL: "unknown"}).thresholds, MINI_4_PRO_THRESHOLDS
        )

    def test_rejects_inverted_limits(self) -> None:
        invalid = replace(
            MINI_4_PRO_THRESHOLDS,
            wind_good_max=12,
            wind_hard_max=10,
        )
        self.assertFalse(validate_thresholds(invalid))

    def test_rejects_invalid_flight_altitude(self) -> None:
        invalid = replace(MINI_4_PRO_THRESHOLDS, flight_altitude_max=0)
        self.assertFalse(validate_thresholds(invalid))
