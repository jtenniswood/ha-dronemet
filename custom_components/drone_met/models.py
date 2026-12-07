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
    weight_g: float | None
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


def _dji_profile(
    key: str,
    model: str,
    weight_g: float | None,
    wind_ms: float,
    temperature_min_c: float | None,
    *,
    temperature_max_c: float | None = 40.0,
    wind_limit_ms: float | None = None,
) -> DroneProfile:
    """Use DJI's aircraft ratings with DroneMet's conservative defaults."""
    if wind_limit_ms is None:
        wind_limit_ms = wind_ms
    return DroneProfile(
        key=key,
        name=f"DJI {model}",
        manufacturer="DJI",
        weight_g=weight_g,
        official_max_wind_ms=wind_ms,
        official_temperature_min_c=temperature_min_c,
        official_temperature_max_c=temperature_max_c,
        thresholds=replace(
            MINI_4_PRO_THRESHOLDS,
            wind_good_max=min(MINI_4_PRO_THRESHOLDS.wind_good_max, wind_limit_ms - 2.0),
            wind_hard_max=wind_limit_ms,
            gust_good_max=min(MINI_4_PRO_THRESHOLDS.gust_good_max, wind_limit_ms - 1.0),
            gust_hard_max=wind_limit_ms,
        ),
    )


DRONE_PROFILES: dict[str, DroneProfile] = {
    profile.key: profile
    for profile in (
        _dji_profile("dji_air_2s", "Air 2S", 595, 10.7, 0),
        _dji_profile("dji_air_3", "Air 3", 720, 12.0, -10.0),
        _dji_profile("dji_air_3s", "Air 3S", 724, 12.0, -10.0),
        _dji_profile("dji_avata", "Avata", 410, 10.7, -10),
        _dji_profile("dji_avata_2", "Avata 2", 377, 10.7, -10.0),
        _dji_profile("dji_avata_360", "Avata 360", 455, 10.7, -10.0),
        _dji_profile("dji_flip", "Flip", 249, 10.7, -10.0),
        _dji_profile("dji_fpv", "FPV", 795, 13.8, -10),
        _dji_profile("dji_inspire_1", "Inspire 1", 3060, 10, -10),
        _dji_profile("dji_inspire_1_pro", "Inspire 1 Pro", 3400, 10, -10),
        _dji_profile("dji_inspire_1_raw", "Inspire 1 RAW", None, 10, -10),
        _dji_profile("dji_inspire_1_v2", "Inspire 1 V2.0", None, 10, -10),
        _dji_profile("dji_inspire_2", "Inspire 2", 3440, 10, -20),
        # Takeoff/landing is rated at 12 m/s and in-flight at 14 m/s.
        _dji_profile("dji_inspire_3", "Inspire 3", 3995, 12.0, -20.0),
        _dji_profile("dji_lito_1", "Lito 1", 249, 10.7, 0.0),
        _dji_profile("dji_lito_x1", "Lito X1", 249, 10.7, -10.0),
        _dji_profile("dji_mavic_2_pro", "Mavic 2 Pro", 907, 10.5, -10, wind_limit_ms=8),
        _dji_profile(
            "dji_mavic_2_zoom", "Mavic 2 Zoom", 905, 10.5, -10, wind_limit_ms=8
        ),
        _dji_profile("dji_mavic_3", "Mavic 3", 895, 12, -10),
        _dji_profile("dji_mavic_3_cine", "Mavic 3 Cine", 899, 12, -10),
        _dji_profile("dji_mavic_3_classic", "Mavic 3 Classic", 895, 12, -10),
        _dji_profile("dji_mavic_3_pro", "Mavic 3 Pro", 958, 12.0, -10.0),
        _dji_profile("dji_mavic_3_pro_cine", "Mavic 3 Pro Cine", 963, 12, -10),
        _dji_profile("dji_mavic_4_pro", "Mavic 4 Pro", 1063, 12.0, -10.0),
        _dji_profile("dji_mavic_air", "Mavic Air", 430, 10.5, 0, wind_limit_ms=8),
        _dji_profile(
            "dji_mavic_air_2", "Mavic Air 2", 570, 10.5, -10, wind_limit_ms=8.5
        ),
        _dji_profile("dji_mavic_mini", "Mavic Mini", 249, 8, 0),
        _dji_profile("dji_mavic_pro", "Mavic Pro", 734, 10.5, 0, wind_limit_ms=8),
        _dji_profile(
            "dji_mavic_pro_platinum",
            "Mavic Pro Platinum",
            734,
            10.5,
            0,
            wind_limit_ms=8,
        ),
        _dji_profile("dji_mini_2", "Mini 2", 242, 10.5, 0, wind_limit_ms=8.5),
        _dji_profile("dji_mini_2_se", "Mini 2 SE", 246, 10.7, 0.0),
        _dji_profile("dji_mini_3", "Mini 3", 248, 10.7, -10.0),
        _dji_profile("dji_mini_3_pro", "Mini 3 Pro", 249, 10.7, -10.0),
        DroneProfile(
            key=DEFAULT_DRONE_MODEL,
            name="DJI Mini 4 Pro",
            manufacturer="DJI",
            weight_g=249,
            official_max_wind_ms=10.7,
            official_temperature_min_c=-10.0,
            official_temperature_max_c=40.0,
            thresholds=MINI_4_PRO_THRESHOLDS,
        ),
        _dji_profile("dji_mini_4k", "Mini 4K", 246, 10.7, 0.0),
        _dji_profile("dji_mini_5_pro", "Mini 5 Pro", 249.9, 12.0, -10.0),
        _dji_profile("dji_mini_se", "Mini SE", 242, 10.5, 0, wind_limit_ms=8.5),
        _dji_profile("dji_neo", "Neo", 135, 8.0, -10.0),
        _dji_profile("dji_neo_2", "Neo 2", 151, 10.7, -10.0),
        _dji_profile(
            "dji_phantom_1", "Phantom 1", None, 7.9, -10, temperature_max_c=50
        ),
        _dji_profile(
            "dji_phantom_2", "Phantom 2", 1000, 7.9, None, temperature_max_c=None
        ),
        _dji_profile(
            "dji_phantom_2_vision",
            "Phantom 2 Vision",
            1160,
            7.9,
            None,
            temperature_max_c=None,
        ),
        _dji_profile(
            "dji_phantom_2_vision_plus",
            "Phantom 2 Vision+",
            1242,
            7.9,
            None,
            temperature_max_c=None,
        ),
        _dji_profile("dji_phantom_3_4k", "Phantom 3 4K", 1280, 10, 0),
        _dji_profile("dji_phantom_3_advanced", "Phantom 3 Advanced", 1280, 10, 0),
        _dji_profile(
            "dji_phantom_3_professional", "Phantom 3 Professional", 1280, 10, 0
        ),
        _dji_profile("dji_phantom_3_se", "Phantom 3 SE", None, 10, 0),
        _dji_profile("dji_phantom_3_standard", "Phantom 3 Standard", 1216, 10, 0),
        _dji_profile("dji_phantom_4", "Phantom 4", 1380, 10, 0),
        _dji_profile("dji_phantom_4_advanced", "Phantom 4 Advanced", 1368, 10, 0),
        _dji_profile("dji_phantom_4_pro", "Phantom 4 Pro", 1388, 10, 0),
        _dji_profile("dji_phantom_4_pro_v2", "Phantom 4 Pro V2.0", 1375, 10, 0),
        _dji_profile(
            "dji_phantom_fc40", "Phantom FC40", None, 7.9, -10, temperature_max_c=50
        ),
        _dji_profile("dji_spark", "Spark", 300, 10, 0),
        DroneProfile(
            key=DRONE_CUSTOM,
            name="Custom drone",
            manufacturer="Custom",
            weight_g=None,
            official_max_wind_ms=None,
            official_temperature_min_c=None,
            official_temperature_max_c=None,
            thresholds=MINI_4_PRO_THRESHOLDS,
        ),
    )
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


@dataclass(slots=True)
class FlightData:
    """Current merged inputs and derived conditions for one location."""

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
