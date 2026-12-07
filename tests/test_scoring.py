"""Boundary tests for flight-condition scoring."""

from unittest import TestCase

from custom_components.drone_met.const import (
    CONDITION_CLOUD_CLEARANCE,
    CONDITION_GUSTS,
    CONDITION_KP,
    CONDITION_PRECIPITATION,
    CONDITION_SATELLITES,
    CONDITION_WIND,
    CONF_DRONE_MODEL,
    SCORE_BAD,
    SCORE_CAUTION,
    SCORE_GOOD,
    SCORE_UNKNOWN,
)
from custom_components.drone_met.models import (
    MINI_4_PRO_THRESHOLDS,
    FlightData,
    get_thresholds,
)
from custom_components.drone_met.scoring import (
    evaluate_conditions,
    overall_condition,
)


class ScoringTests(TestCase):
    """Exercise safety-sensitive boundaries and unknown handling."""

    def test_wind_boundaries(self) -> None:
        thresholds = MINI_4_PRO_THRESHOLDS
        good = evaluate_conditions(
            FlightData(wind_speed=thresholds.wind_good_max), thresholds
        )
        caution = evaluate_conditions(
            FlightData(wind_speed=thresholds.wind_good_max + 0.1), thresholds
        )
        bad = evaluate_conditions(
            FlightData(wind_speed=thresholds.wind_hard_max + 0.1), thresholds
        )
        self.assertEqual(good[CONDITION_WIND], SCORE_GOOD)
        self.assertEqual(caution[CONDITION_WIND], SCORE_CAUTION)
        self.assertEqual(bad[CONDITION_WIND], SCORE_BAD)

    def test_aircraft_specific_wind_and_gust_boundaries(self) -> None:
        for model, limit in (("dji_neo", 8.0), ("dji_phantom_1", 7.9)):
            thresholds = get_thresholds({CONF_DRONE_MODEL: model})
            at_limit = evaluate_conditions(
                FlightData(wind_speed=limit, gust_speed=limit), thresholds
            )
            above_limit = evaluate_conditions(
                FlightData(wind_speed=limit + 0.1, gust_speed=limit + 0.1), thresholds
            )
            for key in (CONDITION_WIND, CONDITION_GUSTS):
                with self.subTest(model=model, condition=key):
                    self.assertEqual(at_limit[key], SCORE_CAUTION)
                    self.assertEqual(above_limit[key], SCORE_BAD)

    def test_actual_precipitation_is_always_bad(self) -> None:
        scores = evaluate_conditions(
            FlightData(
                precipitation_active=True,
                precipitation_probability=0,
            ),
            MINI_4_PRO_THRESHOLDS,
        )
        self.assertEqual(scores[CONDITION_PRECIPITATION], SCORE_BAD)

    def test_precipitation_probability_boundaries(self) -> None:
        thresholds = MINI_4_PRO_THRESHOLDS
        good = evaluate_conditions(
            FlightData(
                precipitation_active=False,
                precipitation_probability=thresholds.precipitation_probability_good_max,
            ),
            thresholds,
        )
        caution = evaluate_conditions(
            FlightData(
                precipitation_active=False,
                precipitation_probability=(
                    thresholds.precipitation_probability_good_max + 1
                ),
            ),
            thresholds,
        )
        bad = evaluate_conditions(
            FlightData(
                precipitation_active=False,
                precipitation_probability=(
                    thresholds.precipitation_probability_caution_max + 1
                ),
            ),
            thresholds,
        )
        self.assertEqual(good[CONDITION_PRECIPITATION], SCORE_GOOD)
        self.assertEqual(caution[CONDITION_PRECIPITATION], SCORE_CAUTION)
        self.assertEqual(bad[CONDITION_PRECIPITATION], SCORE_BAD)

    def test_kp_storm_levels(self) -> None:
        thresholds = MINI_4_PRO_THRESHOLDS
        self.assertEqual(
            evaluate_conditions(FlightData(kp_index=4.9), thresholds)[CONDITION_KP],
            SCORE_GOOD,
        )
        self.assertEqual(
            evaluate_conditions(FlightData(kp_index=5), thresholds)[CONDITION_KP],
            SCORE_CAUTION,
        )
        self.assertEqual(
            evaluate_conditions(FlightData(kp_index=7), thresholds)[CONDITION_KP],
            SCORE_BAD,
        )

    def test_satellites_are_not_synthesized(self) -> None:
        without_sensor = evaluate_conditions(FlightData(), MINI_4_PRO_THRESHOLDS)
        with_sensor = evaluate_conditions(
            FlightData(satellite_count=9), MINI_4_PRO_THRESHOLDS
        )
        self.assertNotIn(CONDITION_SATELLITES, without_sensor)
        self.assertEqual(with_sensor[CONDITION_SATELLITES], SCORE_CAUTION)

    def test_unknown_required_input_fails_closed(self) -> None:
        self.assertEqual(
            overall_condition({CONDITION_WIND: SCORE_UNKNOWN}, [CONDITION_WIND]),
            SCORE_UNKNOWN,
        )

    def test_advisory_kp_does_not_change_overall(self) -> None:
        scores = {CONDITION_WIND: SCORE_GOOD, CONDITION_KP: SCORE_BAD}
        self.assertEqual(overall_condition(scores, [CONDITION_WIND]), SCORE_GOOD)
        self.assertEqual(
            overall_condition(scores, [CONDITION_WIND, CONDITION_KP]), SCORE_BAD
        )

    def test_cloud_clearance_boundaries(self) -> None:
        thresholds = MINI_4_PRO_THRESHOLDS
        bad = evaluate_conditions(
            FlightData(cloud_base=thresholds.flight_altitude_max), thresholds
        )
        caution = evaluate_conditions(
            FlightData(cloud_base=thresholds.flight_altitude_max + 1), thresholds
        )
        good = evaluate_conditions(
            FlightData(
                cloud_base=(
                    thresholds.flight_altitude_max
                    + thresholds.cloud_clearance_buffer
                    + 1
                )
            ),
            thresholds,
        )
        unknown = evaluate_conditions(FlightData(), thresholds)

        self.assertEqual(bad[CONDITION_CLOUD_CLEARANCE], SCORE_BAD)
        self.assertEqual(caution[CONDITION_CLOUD_CLEARANCE], SCORE_CAUTION)
        self.assertEqual(good[CONDITION_CLOUD_CLEARANCE], SCORE_GOOD)
        self.assertEqual(unknown[CONDITION_CLOUD_CLEARANCE], SCORE_UNKNOWN)

    def test_low_cloud_percentage_is_context_only(self) -> None:
        scores = evaluate_conditions(
            FlightData(low_cloud_cover=100), MINI_4_PRO_THRESHOLDS
        )
        self.assertEqual(scores[CONDITION_CLOUD_CLEARANCE], SCORE_UNKNOWN)

    def test_zero_low_cloud_without_base_is_clear(self) -> None:
        scores = evaluate_conditions(
            FlightData(low_cloud_cover=0, cloud_base=None), MINI_4_PRO_THRESHOLDS
        )
        self.assertEqual(scores[CONDITION_CLOUD_CLEARANCE], SCORE_GOOD)
