"""Regression tests for Home Assistant coordinator behavior."""

import asyncio
from datetime import UTC, datetime, timedelta
from unittest import TestCase, mock, skipUnless

try:
    import homeassistant.helpers.update_coordinator  # noqa: F401
except ModuleNotFoundError:
    HAS_HOME_ASSISTANT = False
else:
    HAS_HOME_ASSISTANT = True


@skipUnless(HAS_HOME_ASSISTANT, "requires a Home Assistant test environment")
class CoordinatorTests(TestCase):
    """Verify local recalculation does not interfere with provider polling."""

    def test_derived_refresh_does_not_reset_provider_interval(self) -> None:
        """Notify entities without calling the timer-resetting coordinator API."""
        from custom_components.drone_met.coordinator import DroneMetCoordinator
        from custom_components.drone_met.models import FlightData

        coordinator = object.__new__(DroneMetCoordinator)
        provider_data = FlightData(temperature=10.0)
        derived_data = FlightData(temperature=11.0)
        coordinator._provider_data = provider_data
        coordinator._build_current_data = mock.Mock(return_value=derived_data)
        coordinator.async_set_updated_data = mock.Mock(
            side_effect=AssertionError("derived refresh reset the provider timer")
        )
        coordinator.async_update_listeners = mock.Mock()

        asyncio.run(coordinator.async_refresh_derived_data())

        self.assertIs(coordinator.data, derived_data)
        coordinator._build_current_data.assert_called_once_with(provider_data)
        coordinator.async_set_updated_data.assert_not_called()
        coordinator.async_update_listeners.assert_called_once_with()

    def test_dmi_cloud_fields_and_units(self) -> None:
        """Parse DMI cloud base in metres and visibility in kilometres."""
        from custom_components.drone_met.coordinator import DroneMetCoordinator

        class Response:
            async def __aenter__(self):
                return self

            async def __aexit__(self, *_args):
                return False

            def raise_for_status(self):
                return None

            async def json(self):
                return {
                    "current": {
                        "time": "2026-08-30T12:00:00Z",
                        "temperature_2m": 17,
                        "precipitation": 0,
                        "wind_speed_10m": 3,
                        "wind_speed_100m": 5,
                        "wind_gusts_10m": 7,
                        "wind_direction_10m": 215,
                        "visibility": 23600,
                        "cloud_cover": 100,
                        "cloud_cover_low": 80,
                        "cloud_cover_2m": 10,
                        "cloud_base": 450,
                        "weather_code": 3,
                    }
                }

        session = mock.Mock()
        session.get.return_value = Response()
        coordinator = object.__new__(DroneMetCoordinator)
        coordinator._lat = 54.5
        coordinator._lon = 9.5
        coordinator._session = session
        coordinator.config = {}

        data = asyncio.run(coordinator._fetch_dmi()).current

        self.assertEqual(data.visibility, 23.6)
        self.assertEqual(data.low_cloud_cover, 80)
        self.assertEqual(data.fog_cover, 10)
        self.assertEqual(data.cloud_base, 450)
        self.assertEqual(data.wind_speed, 5)
        self.assertEqual(data.sources["cloud_base"], "DMI HARMONIE via Open-Meteo")

    def test_wind_above_flight_ceiling_is_context_only(self) -> None:
        from custom_components.drone_met.coordinator import DroneMetCoordinator

        coordinator = object.__new__(DroneMetCoordinator)
        coordinator.config = {"flight_altitude_max": 100}

        result = coordinator._wind_for_flight_ceiling(
            {"10m": 3, "50m": 5, "100m": 7, "150m": 12}
        )

        self.assertEqual(result, ("100m", 7))

    def test_zero_cloud_base_is_a_no_cloud_sentinel(self) -> None:
        from custom_components.drone_met.coordinator import _cloud_base_to_m

        self.assertIsNone(_cloud_base_to_m(0))
        self.assertEqual(_cloud_base_to_m(620), 620)

    def test_openmeteo_uses_end_of_hour_for_precipitation_and_gusts(self) -> None:
        """A dry hour before a wet hour keeps its own gust and rain data."""
        from custom_components.drone_met.coordinator import DroneMetCoordinator

        coordinator = object.__new__(DroneMetCoordinator)
        coordinator._lat = 51.5
        coordinator._lon = 0
        coordinator.config = {"flight_altitude_max": 100}
        coordinator._session = mock.Mock()
        request = mock.MagicMock()
        coordinator._session.get.return_value = request
        request.__aenter__.return_value.raise_for_status = mock.Mock()
        request.__aenter__.return_value.json = mock.AsyncMock(
            return_value={
                "current": {"temperature_2m": 18, "wind_gusts_10m": 4},
                "hourly": {
                    "time": [
                        "2026-08-30T12:00",
                        "2026-08-30T13:00",
                        "2026-08-30T14:00",
                    ],
                    "temperature_2m": [16, 17, 18],
                    "wind_speed_10m": [3, 3, 3],
                    "wind_speed_80m": [6, 6, 6],
                    "wind_speed_120m": [12, 12, 12],
                    "wind_gusts_10m": [15, 9, 12],
                    "precipitation": [1, 0, 2],
                    "precipitation_probability": [100, 10, 95],
                    "weather_code": [61, 0, 63],
                    "visibility": [10000, 10000],
                    "cloud_cover": [2, 2, 2],
                },
            }
        )

        data = asyncio.run(coordinator._fetch_openmeteo())
        noon = datetime(2026, 8, 30, 12, tzinfo=UTC)
        dry = data.hourly[noon]
        wet = data.hourly[noon + timedelta(hours=1)]
        incomplete = data.hourly[noon + timedelta(hours=2)]
        self.assertEqual(data.current.gust_speed, 4)
        self.assertEqual(dry.wind_speed, 6)
        self.assertEqual(dry.gust_speed, 9)
        self.assertEqual(dry.precipitation_probability, 10)
        self.assertFalse(dry.precipitation_active)
        self.assertEqual(dry.weather_condition, "sunny")
        self.assertEqual(wet.gust_speed, 12)
        self.assertEqual(wet.precipitation_amount, 2)
        self.assertTrue(wet.precipitation_active)
        self.assertEqual(wet.weather_condition, "rainy")
        self.assertIsNone(incomplete.visibility)
        self.assertIsNone(incomplete.gust_speed)
        self.assertEqual(
            coordinator._session.get.call_args.kwargs["params"]["forecast_hours"], 74
        )

    def test_metno_weather_symbols_match_forecast_weather_states(self) -> None:
        from custom_components.drone_met.coordinator import DroneMetCoordinator

        coordinator = object.__new__(DroneMetCoordinator)
        for symbol, expected in (
            ("clearsky_night", "clear-night"),
            ("heavyrainshowers_day", "pouring"),
            ("lightsnowshowers_night", "snowy"),
            ("sleetandthunder_day", "lightning-rainy"),
            (None, None),
        ):
            with self.subTest(symbol=symbol):
                row = {
                    "data": {
                        "instant": {"details": {"wind_speed": 4}},
                        "next_1_hours": {"summary": {"symbol_code": symbol}},
                    },
                }
                data = coordinator._metno_data(row, forecast=True)
                self.assertEqual(data.weather_condition, expected)
                self.assertEqual(data.wind_speed, 4)

    def test_forecast_rolls_forward_with_configured_limits_and_hourly_daylight(
        self,
    ) -> None:
        """Only upcoming hours are scored, with no live sensor inputs."""
        from custom_components.drone_met.coordinator import DroneMetCoordinator
        from custom_components.drone_met.models import FlightData

        coordinator = object.__new__(DroneMetCoordinator)
        coordinator._lat = 51.5
        coordinator._lon = 0
        coordinator.config = {
            "wind_good_max": 5,
            "kp_required": True,
            "satellites_required": True,
        }
        now = datetime(2026, 8, 30, 11, 30, tzinfo=UTC)
        hour = timedelta(hours=1)
        noon = now.replace(hour=12, minute=0)
        clear = FlightData(
            weather_condition="sunny",
            wind_speed=5,
            gust_speed=7,
            temperature=16,
            visibility=10,
            precipitation_active=False,
            precipitation_probability=5,
            cloud_cover=0,
        )
        breezy = clear.copy()
        breezy.wind_speed = 6
        limited = clear.copy()
        limited.visibility = None
        forecast = coordinator._build_forecast(
            {
                noon - hour: clear.copy(),
                noon: clear.copy(),
                noon + hour: breezy,
                noon + 2 * hour: limited,
                noon + 12 * hour: clear.copy(),
                noon + 71 * hour: clear.copy(),
                noon + 72 * hour: clear.copy(),
            },
            now,
        )

        self.assertEqual(
            [item.start for item in forecast],
            [noon, noon + hour, noon + 2 * hour, noon + 12 * hour, noon + 71 * hour],
        )
        self.assertEqual(
            [item.condition for item in forecast],
            ["good", "caution", "unknown", "bad", "good"],
        )
        self.assertEqual(forecast[1].weather_condition, "sunny")
        self.assertTrue(forecast[1].is_daytime)
        self.assertEqual(forecast[1].wind_speed, 6)
        self.assertEqual(forecast[1].gust_speed, 7)
        self.assertEqual(forecast[1].precipitation_probability, 5)
        self.assertFalse(forecast[3].is_daytime)
        self.assertEqual(dict(forecast[1].issues), {"wind": "caution"})
        self.assertEqual(dict(forecast[2].issues), {"visibility": "unknown"})
        self.assertEqual(dict(forecast[3].issues), {"daylight": "bad"})

    def test_forecast_sensor_reports_wind_in_home_assistant_units(self) -> None:
        from homeassistant.util.unit_system import METRIC_SYSTEM, US_CUSTOMARY_SYSTEM

        from custom_components.drone_met.models import FlightData, ForecastHour
        from custom_components.drone_met.sensor import FlightForecastSensor

        forecast = FlightForecastSensor(mock.Mock(), mock.Mock(entry_id="launch_site"))
        forecast.coordinator.data = FlightData(
            forecast=(
                ForecastHour(
                    start=datetime(2026, 8, 30, 12, tzinfo=UTC),
                    condition="caution",
                    issues=(("wind", "caution"),),
                    weather_condition="partlycloudy",
                    wind_speed=5,
                    gust_speed=0,
                ),
            )
        )
        forecast.hass = mock.Mock()
        for units, unit, wind_speed in (
            (METRIC_SYSTEM, "km/h", 18),
            (US_CUSTOMARY_SYSTEM, "mph", 11.184681460272),
        ):
            with self.subTest(unit=unit):
                forecast.hass.config.units = units
                attributes = forecast.extra_state_attributes
                (hour,) = attributes["hourly"]
                self.assertEqual(attributes["wind_speed_unit"], unit)
                self.assertAlmostEqual(hour["wind_speed"], wind_speed)
                self.assertEqual(hour["gust_speed"], 0)
                self.assertEqual(hour["weather_condition"], "partlycloudy")
                self.assertEqual(hour["condition"], "caution")
                self.assertIsNone(hour["precipitation_probability"])

    def test_forecast_merges_only_matching_provider_hours(self) -> None:
        """Fallback inputs fill gaps without mixing forecast hours."""
        from custom_components.drone_met.coordinator import (
            DroneMetCoordinator,
            _ProviderWeather,
        )
        from custom_components.drone_met.models import FlightData

        coordinator = object.__new__(DroneMetCoordinator)
        coordinator.config = {}
        noon = datetime(2026, 8, 30, 12, tzinfo=UTC)
        later = noon + timedelta(hours=1)
        primary = _ProviderWeather(
            hourly={noon: FlightData(cloud_base=250, temperature=18)}
        )
        fallback = _ProviderWeather(
            hourly={
                noon: FlightData(precipitation_probability=10, temperature=19),
                later: FlightData(precipitation_probability=20, temperature=20),
            }
        )

        merged = coordinator._merge_provider_weather(primary, fallback).hourly

        self.assertEqual(merged[noon].temperature, 18)
        self.assertEqual(merged[noon].cloud_base, 250)
        self.assertEqual(merged[noon].precipitation_probability, 10)
        self.assertEqual(merged[later].temperature, 20)
        self.assertIsNone(merged[later].cloud_base)

    def test_weather_entity_forecast_uses_home_assistant_display_units(self) -> None:
        """Read hourly data from the selected entity and normalize its units."""
        from homeassistant.components.weather import WeatherEntityFeature
        from homeassistant.core import State

        from custom_components.drone_met.coordinator import DroneMetCoordinator

        coordinator = object.__new__(DroneMetCoordinator)
        coordinator.config = {"weather_entity": "weather.launch_site"}
        coordinator.hass = mock.Mock()
        coordinator.hass.states.get.return_value = State(
            "weather.launch_site",
            "unknown",
            {
                "supported_features": WeatherEntityFeature.FORECAST_HOURLY,
                "wind_speed_unit": "mph",
                "temperature_unit": "°F",
                "visibility_unit": "mi",
                "precipitation_unit": "in",
            },
        )
        call = coordinator.hass.services.async_call = mock.AsyncMock(
            return_value={
                "weather.launch_site": {
                    "forecast": [
                        {
                            "datetime": "2026-08-30T13:00:00+01:00",
                            "condition": "rainy",
                            "wind_speed": 10,
                            "wind_gust_speed": 15,
                            "temperature": 68,
                            "visibility": 5,
                            "precipitation": 0.1,
                            "precipitation_probability": 40,
                            "cloud_coverage": 90,
                        },
                        {"datetime": "malformed", "wind_speed": 1},
                    ],
                }
            }
        )

        forecast = asyncio.run(coordinator._fetch_weather_entity_forecast())

        call.assert_awaited_once_with(
            "weather",
            "get_forecasts",
            {"type": "hourly"},
            target={"entity_id": "weather.launch_site"},
            blocking=True,
            return_response=True,
        )
        self.assertEqual(list(forecast), [datetime(2026, 8, 30, 12, tzinfo=UTC)])
        (hour,) = forecast.values()
        self.assertEqual(hour.weather_condition, "rainy")
        self.assertAlmostEqual(hour.wind_speed, 4.4704)
        self.assertAlmostEqual(hour.gust_speed, 6.7056)
        self.assertAlmostEqual(hour.temperature, 20)
        self.assertAlmostEqual(hour.visibility, 8.04672)
        self.assertAlmostEqual(hour.precipitation_amount, 2.54)
        self.assertTrue(hour.precipitation_active)
        self.assertEqual(hour.precipitation_probability, 40)
        self.assertEqual(hour.cloud_cover, 90)
        self.assertEqual(hour.sources["wind_speed"], "weather.launch_site")

    def test_weather_entity_forecast_skips_unavailable_and_daily_only_sources(
        self,
    ) -> None:
        from homeassistant.components.weather import WeatherEntityFeature
        from homeassistant.core import State

        from custom_components.drone_met.coordinator import DroneMetCoordinator

        coordinator = object.__new__(DroneMetCoordinator)
        coordinator.config = {"weather_entity": "weather.launch_site"}
        coordinator.hass = mock.Mock()
        call = coordinator.hass.services.async_call = mock.AsyncMock()
        for status, features in (
            ("unavailable", WeatherEntityFeature.FORECAST_HOURLY),
            ("sunny", WeatherEntityFeature.FORECAST_DAILY),
        ):
            with self.subTest(status=status, features=features):
                coordinator.hass.states.get.return_value = State(
                    "weather.launch_site", status, {"supported_features": features}
                )
                self.assertEqual(
                    asyncio.run(coordinator._fetch_weather_entity_forecast()), {}
                )
        call.assert_not_awaited()

    def test_weather_entity_hourly_forecast_can_fall_back_on_service_error(
        self,
    ) -> None:
        from homeassistant.components.weather import WeatherEntityFeature
        from homeassistant.core import State
        from homeassistant.exceptions import HomeAssistantError

        from custom_components.drone_met.coordinator import (
            DroneMetCoordinator,
            _ProviderWeather,
        )
        from custom_components.drone_met.models import FlightData

        coordinator = object.__new__(DroneMetCoordinator)
        coordinator.config = {"weather_entity": "weather.launch_site"}
        coordinator._lat = 51.5
        coordinator._lon = 0
        coordinator.hass = mock.Mock()
        coordinator.hass.states.get.return_value = State(
            "weather.launch_site",
            "sunny",
            {"supported_features": WeatherEntityFeature.FORECAST_HOURLY},
        )
        start = datetime.now(UTC) + timedelta(hours=1)
        coordinator._fetch_weather = mock.AsyncMock(
            return_value=_ProviderWeather(hourly={start: FlightData(wind_speed=12)})
        )
        coordinator._fetch_kp = mock.AsyncMock(return_value=(None, None, {}))
        coordinator._build_current_data = mock.Mock(side_effect=lambda data: data)
        coordinator.hass.services.async_call = mock.AsyncMock(
            side_effect=HomeAssistantError("weather service is unavailable")
        )

        data = asyncio.run(coordinator._async_update_data())

        (hour,) = data.forecast
        self.assertEqual(hour.start, start)
        self.assertEqual(hour.condition, "bad")
        self.assertEqual(dict(hour.issues)["wind"], "bad")

    def test_weather_entity_forecast_prefers_matching_values_and_fills_missing_hours(
        self,
    ) -> None:
        from custom_components.drone_met.coordinator import DroneMetCoordinator
        from custom_components.drone_met.models import FlightData

        coordinator = object.__new__(DroneMetCoordinator)
        coordinator.config = {}
        noon = datetime(2026, 8, 30, 12, tzinfo=UTC)
        one = noon + timedelta(hours=1)
        half_past_one = one + timedelta(minutes=30)
        two = noon + timedelta(hours=2)
        forecast = {
            noon: FlightData(temperature=20.0, wind_speed=6),
            half_past_one: FlightData(temperature=21.0),
        }
        fallback = {
            noon: FlightData(
                temperature=18.0, visibility=12, wind_speed_levels={"80m": 8}
            ),
            one: FlightData(temperature=18.5, visibility=11),
            two: FlightData(temperature=19.0),
        }

        result = coordinator._merge_weather_entity_forecast(forecast, fallback)

        self.assertEqual(sorted(result), [noon, half_past_one, two])
        self.assertEqual(result[noon].temperature, 20.0)
        self.assertEqual(result[noon].visibility, 12)
        self.assertEqual(result[noon].wind_speed, 8)
        self.assertIsNone(result[half_past_one].visibility)
        self.assertEqual(result[two].temperature, 19.0)
