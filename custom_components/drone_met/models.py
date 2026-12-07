"""Data models and drone presets for DroneMet."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field, replace
from datetime import datetime
from typing import Any

from .const import (
    CONF_CLOUD_CLEARANCE_BUFFER,
    CONF_DAYLIGHT_CAUTION_LUX,
    CONF_DAYLIGHT_GOOD_LUX,
    CONF_DRONE_MODEL,
    CONF_FLIGHT_ALTITUDE_MAX,
    CONF_GUST_GOOD_MAX,
    CONF_GUST_HARD_MAX,
    CONF_KP_BAD_MIN,
    CONF_KP_CAUTION_MIN,
    CONF_PRECIPITATION_PROBABILITY_CAUTION_MAX,
    CONF_PRECIPITATION_PROBABILITY_GOOD_MAX,
    CONF_SATELLITES_CAUTION_MIN,
    CONF_SATELLITES_GOOD_MIN,
    CONF_TEMPERATURE_GOOD_MAX,
    CONF_TEMPERATURE_GOOD_MIN,
    CONF_TEMPERATURE_HARD_MAX,
    CONF_TEMPERATURE_HARD_MIN,
    CONF_VISIBILITY_GOOD_MIN,
    CONF_VISIBILITY_HARD_MIN,
    CONF_WIND_GOOD_MAX,
    CONF_WIND_HARD_MAX,
)

DRONE_CUSTOM = "custom"
DEFAULT_DRONE_MODEL = "dji_mini_4_pro"


@dataclass(frozen=True, slots=True)
class FlightThresholds:
    """Recommended and hard operating thresholds."""

    wind_good_max: float
    wind_hard_max: float
    gust_good_max: float
    gust_hard_max: float
    temperature_good_min: float
    temperature_good_max: float
    temperature_hard_min: float
    temperature_hard_max: float
    visibility_good_min: float
    visibility_hard_min: float
    precipitation_probability_good_max: float
    precipitation_probability_caution_max: float
    daylight_good_lux: float
    daylight_caution_lux: float
    kp_caution_min: float
    kp_bad_min: float
    satellites_good_min: float
    satellites_caution_min: float
    flight_altitude_max: float
    cloud_clearance_buffer: float


@dataclass(frozen=True, slots=True)
class DroneProfile:
    """A manufacturer profile plus conservative operating defaults."""

    key: str
    name: str
    manufacturer: str
    weight_g: int | None
    official_max_wind_ms: float | None
    official_temperature_min_c: float | None
    official_temperature_max_c: float | None
    thresholds: FlightThresholds


MINI_4_PRO_THRESHOLDS = FlightThresholds(
    wind_good_max=7.0,
    wind_hard_max=10.7,
    gust_good_max=9.0,
    gust_hard_max=10.7,
    temperature_good_min=5.0,
    temperature_good_max=38.0,
    temperature_hard_min=0.0,
    temperature_hard_max=40.0,
    visibility_good_min=5.0,
    visibility_hard_min=1.5,
    precipitation_probability_good_max=10.0,
    precipitation_probability_caution_max=30.0,
    daylight_good_lux=1000.0,
    daylight_caution_lux=100.0,
    kp_caution_min=5.0,
    kp_bad_min=7.0,
    satellites_good_min=10.0,
    satellites_caution_min=6.0,
    flight_altitude_max=120.0,
    cloud_clearance_buffer=100.0,
)

DRONE_PROFILES: dict[str, DroneProfile] = {
    DEFAULT_DRONE_MODEL: DroneProfile(
        key=DEFAULT_DRONE_MODEL,
        name="DJI Mini 4 Pro",
        manufacturer="DJI",
        weight_g=249,
        official_max_wind_ms=10.7,
        official_temperature_min_c=-10.0,
        official_temperature_max_c=40.0,
        thresholds=MINI_4_PRO_THRESHOLDS,
    ),
    DRONE_CUSTOM: DroneProfile(
        key=DRONE_CUSTOM,
        name="Custom drone",
        manufacturer="Custom",
        weight_g=None,
        official_max_wind_ms=None,
        official_temperature_min_c=None,
        official_temperature_max_c=None,
        thresholds=MINI_4_PRO_THRESHOLDS,
    ),
}


THRESHOLD_OPTION_MAP = {
    CONF_WIND_GOOD_MAX: "wind_good_max",
    CONF_WIND_HARD_MAX: "wind_hard_max",
    CONF_GUST_GOOD_MAX: "gust_good_max",
    CONF_GUST_HARD_MAX: "gust_hard_max",
    CONF_TEMPERATURE_GOOD_MIN: "temperature_good_min",
    CONF_TEMPERATURE_GOOD_MAX: "temperature_good_max",
    CONF_TEMPERATURE_HARD_MIN: "temperature_hard_min",
    CONF_TEMPERATURE_HARD_MAX: "temperature_hard_max",
    CONF_VISIBILITY_GOOD_MIN: "visibility_good_min",
    CONF_VISIBILITY_HARD_MIN: "visibility_hard_min",
    CONF_PRECIPITATION_PROBABILITY_GOOD_MAX: ("precipitation_probability_good_max"),
    CONF_PRECIPITATION_PROBABILITY_CAUTION_MAX: (
        "precipitation_probability_caution_max"
    ),
    CONF_DAYLIGHT_GOOD_LUX: "daylight_good_lux",
    CONF_DAYLIGHT_CAUTION_LUX: "daylight_caution_lux",
    CONF_KP_CAUTION_MIN: "kp_caution_min",
    CONF_KP_BAD_MIN: "kp_bad_min",
    CONF_SATELLITES_GOOD_MIN: "satellites_good_min",
    CONF_SATELLITES_CAUTION_MIN: "satellites_caution_min",
    CONF_FLIGHT_ALTITUDE_MAX: "flight_altitude_max",
    CONF_CLOUD_CLEARANCE_BUFFER: "cloud_clearance_buffer",
}


def get_profile(config: dict[str, Any]) -> DroneProfile:
    """Return the configured drone profile."""
    profile_key = config.get(CONF_DRONE_MODEL, DEFAULT_DRONE_MODEL)
    return DRONE_PROFILES.get(profile_key, DRONE_PROFILES[DEFAULT_DRONE_MODEL])


def get_thresholds(config: dict[str, Any]) -> FlightThresholds:
    """Return profile thresholds with user overrides applied."""
    thresholds = get_profile(config).thresholds
    overrides = {
        field_name: float(config[option_key])
        for option_key, field_name in THRESHOLD_OPTION_MAP.items()
        if config.get(option_key) is not None
    }
    return replace(thresholds, **overrides)


def thresholds_as_options(thresholds: FlightThresholds) -> dict[str, float]:
    """Convert a threshold dataclass into config option keys."""
    values = asdict(thresholds)
    return {
        option_key: values[field_name]
        for option_key, field_name in THRESHOLD_OPTION_MAP.items()
    }


def validate_thresholds(thresholds: FlightThresholds) -> bool:
    """Return whether threshold ordering is internally consistent."""
    return all(
        (
            thresholds.wind_good_max <= thresholds.wind_hard_max,
            thresholds.gust_good_max <= thresholds.gust_hard_max,
            thresholds.temperature_hard_min
            <= thresholds.temperature_good_min
            <= thresholds.temperature_good_max
            <= thresholds.temperature_hard_max,
            thresholds.visibility_hard_min <= thresholds.visibility_good_min,
            thresholds.precipitation_probability_good_max
            <= thresholds.precipitation_probability_caution_max,
            thresholds.daylight_caution_lux <= thresholds.daylight_good_lux,
            thresholds.kp_caution_min <= thresholds.kp_bad_min,
            thresholds.satellites_caution_min <= thresholds.satellites_good_min,
            thresholds.flight_altitude_max > 0,
            thresholds.cloud_clearance_buffer >= 0,
        )
    )


@dataclass(frozen=True, slots=True)
class ForecastHour:
    """Scored model conditions for the hour beginning at start."""

    start: datetime
    condition: str
    issues: tuple[tuple[str, str], ...]
    weather_condition: str | None = None
    is_daytime: bool | None = None
    wind_speed: float | None = None
    gust_speed: float | None = None
    precipitation_probability: float | None = None


@dataclass(slots=True)
class FlightData:
    """Current merged inputs and derived conditions for one location."""

    weather_condition: str | None = None
    wind_speed: float | None = None
    wind_speed_levels: dict[str, float] = field(default_factory=dict)
    gust_speed: float | None = None
    wind_direction: float | None = None
    temperature: float | None = None
    precipitation_active: bool | None = None
    precipitation_amount: float | None = None
    precipitation_probability: float | None = None
    visibility: float | None = None
    cloud_cover: float | None = None
    low_cloud_cover: float | None = None
    fog_cover: float | None = None
    cloud_base: float | None = None
    kp_index: float | None = None
    kp_observed_at: datetime | None = None
    satellite_count: float | None = None
    solar_elevation: float | None = None
    illuminance: float | None = None
    illuminance_estimated: bool = True
    provider_observed_at: datetime | None = None
    retrieved_at: datetime | None = None
    sources: dict[str, str] = field(default_factory=dict)
    source_updated_at: dict[str, datetime] = field(default_factory=dict)
    errors: dict[str, str] = field(default_factory=dict)
    scores: dict[str, str] = field(default_factory=dict)
    overall: str = "unknown"
    forecast: tuple[ForecastHour, ...] = ()

    def copy(self) -> FlightData:
        """Return a copy safe to modify during local-data merging."""
        return replace(
            self,
            wind_speed_levels=dict(self.wind_speed_levels),
            sources=dict(self.sources),
            source_updated_at=dict(self.source_updated_at),
            errors=dict(self.errors),
            scores=dict(self.scores),
        )
