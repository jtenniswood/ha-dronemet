"""Regression tests for Home Assistant config-flow schema compatibility."""

import asyncio
from types import SimpleNamespace
from unittest import TestCase, skipUnless
from unittest.mock import Mock

try:
    import homeassistant.config_entries  # noqa: F401
except ModuleNotFoundError:
    HAS_HOME_ASSISTANT = False
else:
    HAS_HOME_ASSISTANT = True


@skipUnless(HAS_HOME_ASSISTANT, "requires a Home Assistant test environment")
class ConfigFlowTests(TestCase):
    """Render config schemas with Home Assistant's real selector validators."""

    def make_flow(self, source, *, entry=None):
        from custom_components.drone_met.config_flow import DroneMetConfigFlow

        flow = DroneMetConfigFlow()
        flow.hass = SimpleNamespace(
            config=SimpleNamespace(latitude=54.512345, longitude=9.567891),
            config_entries=Mock(),
        )
        flow.flow_id = "test-flow"
        flow.handler = "drone_met"
        flow.context = {"source": source}
        if entry is not None:
            flow.context["entry_id"] = "test-entry"
            flow.hass.config_entries.async_get_known_entry.return_value = entry
        return flow

    def test_all_schemas_render_and_serialize(self) -> None:
        """Ensure every form schema is accepted by Core and its frontend format."""
        from homeassistant.helpers import config_validation as cv
        from voluptuous_serialize import convert

        from custom_components.drone_met.config_flow import (
            _limits_schema,
            _local_inputs_schema,
        )
        from custom_components.drone_met.models import (
            MINI_4_PRO_THRESHOLDS,
            thresholds_as_options,
        )

        flow = self.make_flow("user")
        result = asyncio.run(flow.async_step_user())
        schemas = [
            result["data_schema"],
            _limits_schema(thresholds_as_options(MINI_4_PRO_THRESHOLDS)),
            _local_inputs_schema({}),
        ]

        self.assertEqual(result["step_id"], "user")
        for schema in schemas:
            schema({})
            convert(schema, custom_serializer=cv.custom_serializer)

    def test_current_and_historical_drones_can_be_added_from_setup(self) -> None:
        from homeassistant.helpers import config_validation as cv
        from voluptuous_serialize import convert

        from custom_components.drone_met.const import CONF_DRONE_MODEL
        from custom_components.drone_met.models import get_profile

        for key, label, wind_limit in (
            ("dji_lito_x1", "DJI Lito X1", 10.7),
            ("dji_avata_2", "DJI Avata 2", 10.7),
            ("dji_inspire_1_raw", "DJI Inspire 1 RAW", 10),
            ("dji_mavic_2_zoom", "DJI Mavic 2 Zoom", 8),
            ("dji_phantom_1", "DJI Phantom 1", 7.9),
            ("dji_phantom_4_pro_v2", "DJI Phantom 4 Pro V2.0", 10),
            ("dji_spark", "DJI Spark", 10),
        ):
            with self.subTest(profile=key):
                flow = self.make_flow("user")
                form = asyncio.run(flow.async_step_user())
                schema = form["data_schema"]
                fields = convert(schema, custom_serializer=cv.custom_serializer)
                model_field = next(f for f in fields if f["name"] == CONF_DRONE_MODEL)
                self.assertIn((key, label), model_field["options"])

                result = asyncio.run(
                    flow.async_step_user(schema({CONF_DRONE_MODEL: key}))
                )
                self.assertEqual(result["type"], "create_entry")
                profile = get_profile(result["data"])
                self.assertEqual(profile.name, label)
                self.assertEqual(profile.thresholds.wind_hard_max, wind_limit)

    def test_reconfigure_can_apply_new_preset_or_keep_saved_limits(self) -> None:
        from custom_components.drone_met.config_flow import USE_PRESET_LIMITS
        from custom_components.drone_met.const import (
            CONF_DRONE_MODEL,
            CONF_FLIGHT_ALTITUDE_MAX,
            CONF_GUST_HARD_MAX,
            CONF_LATITUDE,
            CONF_LOCAL_WIND_ENTITY,
            CONF_LONGITUDE,
            CONF_WIND_HARD_MAX,
        )
        from custom_components.drone_met.models import get_thresholds

        entry = SimpleNamespace(
            data={
                CONF_DRONE_MODEL: "dji_mini_4_pro",
                CONF_LATITUDE: 54.51,
                CONF_LONGITUDE: 9.56,
                CONF_WIND_HARD_MAX: 11,
            },
            options={
                CONF_GUST_HARD_MAX: 10,
                CONF_FLIGHT_ALTITUDE_MAX: 85,
                CONF_LOCAL_WIND_ENTITY: "sensor.garden_wind",
            },
        )
        for model, use_preset, expected_limits in (
            ("dji_neo", True, (8, 8)),
            ("dji_phantom_1", True, (7.9, 7.9)),
            ("dji_neo", False, (11, 10)),
            ("dji_mini_4_pro", True, (11, 10)),
        ):
            with self.subTest(model=model, use_preset=use_preset):
                flow = self.make_flow("reconfigure", entry=entry)
                form = asyncio.run(flow.async_step_reconfigure())
                user_input = form["data_schema"](
                    {CONF_DRONE_MODEL: model, USE_PRESET_LIMITS: use_preset}
                )
                self.assertEqual(
                    asyncio.run(flow.async_step_reconfigure(user_input))["reason"],
                    "reconfigure_successful",
                )
                update = flow.hass.config_entries.async_update_entry.call_args.kwargs
                self.assertNotIn(USE_PRESET_LIMITS, update["data"])
                self.assertEqual(
                    update["options"][CONF_LOCAL_WIND_ENTITY], "sensor.garden_wind"
                )
                self.assertEqual(update["data"][CONF_DRONE_MODEL], model)
                thresholds = get_thresholds({**update["data"], **update["options"]})
                self.assertEqual(
                    (thresholds.wind_hard_max, thresholds.gust_hard_max),
                    expected_limits,
                )
                self.assertEqual(thresholds.flight_altitude_max, 85)
