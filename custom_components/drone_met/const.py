"""Constants for the DroneMet integration."""

from datetime import timedelta

from homeassistant.const import Platform

DOMAIN = "drone_met"
NAME = "DroneMet"

PLATFORMS = (Platform.SENSOR, Platform.BINARY_SENSOR)
UPDATE_INTERVAL = timedelta(minutes=15)
DERIVED_UPDATE_INTERVAL = timedelta(minutes=1)

# Config entry data
CONF_LOCATION_NAME = "location_name"
CONF_LATITUDE = "latitude"
CONF_LONGITUDE = "longitude"
CONF_DRONE_MODEL = "drone_model"
CONF_CUSTOM_DRONE_NAME = "custom_drone_name"
CONF_WEATHER_PROVIDER = "weather_provider"

# Local Home Assistant inputs. Each input overrides the equivalent cloud value.
CONF_WEATHER_ENTITY = "weather_entity"
CONF_LOCAL_WIND_ENTITY = "local_wind_entity"
CONF_LOCAL_GUST_ENTITY = "local_gust_entity"
CONF_LOCAL_PRECIPITATION_ENTITY = "local_precipitation_entity"
CONF_LOCAL_PRECIPITATION_PROBABILITY_ENTITY = "local_precipitation_probability_entity"
CONF_LOCAL_TEMPERATURE_ENTITY = "local_temperature_entity"
CONF_LOCAL_VISIBILITY_ENTITY = "local_visibility_entity"
CONF_LOCAL_CLOUD_COVER_ENTITY = "local_cloud_cover_entity"
CONF_LOCAL_LOW_CLOUD_COVER_ENTITY = "local_low_cloud_cover_entity"
CONF_LOCAL_CLOUD_BASE_ENTITY = "local_cloud_base_entity"
CONF_LOCAL_ILLUMINANCE_ENTITY = "local_illuminance_entity"
CONF_LOCAL_SATELLITE_ENTITY = "local_satellite_entity"

LOCAL_ENTITY_OPTIONS = (
    CONF_WEATHER_ENTITY,
    CONF_LOCAL_WIND_ENTITY,
    CONF_LOCAL_GUST_ENTITY,
    CONF_LOCAL_PRECIPITATION_ENTITY,
    CONF_LOCAL_PRECIPITATION_PROBABILITY_ENTITY,
    CONF_LOCAL_TEMPERATURE_ENTITY,
    CONF_LOCAL_VISIBILITY_ENTITY,
    CONF_LOCAL_CLOUD_COVER_ENTITY,
    CONF_LOCAL_LOW_CLOUD_COVER_ENTITY,
    CONF_LOCAL_CLOUD_BASE_ENTITY,
    CONF_LOCAL_ILLUMINANCE_ENTITY,
    CONF_LOCAL_SATELLITE_ENTITY,
)

# Policy options
CONF_DAYLIGHT_REQUIRED = "daylight_required"
CONF_KP_REQUIRED = "kp_required"
CONF_SATELLITES_REQUIRED = "satellites_required"
CONF_CLOUD_CLEARANCE_REQUIRED = "cloud_clearance_required"

DEFAULT_DAYLIGHT_REQUIRED = True
DEFAULT_KP_REQUIRED = False
DEFAULT_SATELLITES_REQUIRED = False
DEFAULT_CLOUD_CLEARANCE_REQUIRED = False

# Editable operating limits
CONF_WIND_GOOD_MAX = "wind_good_max"
CONF_WIND_HARD_MAX = "wind_hard_max"
CONF_GUST_GOOD_MAX = "gust_good_max"
CONF_GUST_HARD_MAX = "gust_hard_max"
CONF_TEMPERATURE_GOOD_MIN = "temperature_good_min"
CONF_TEMPERATURE_GOOD_MAX = "temperature_good_max"
CONF_TEMPERATURE_HARD_MIN = "temperature_hard_min"
CONF_TEMPERATURE_HARD_MAX = "temperature_hard_max"
CONF_VISIBILITY_GOOD_MIN = "visibility_good_min"
CONF_VISIBILITY_HARD_MIN = "visibility_hard_min"
CONF_PRECIPITATION_PROBABILITY_GOOD_MAX = "precipitation_probability_good_max"
CONF_PRECIPITATION_PROBABILITY_CAUTION_MAX = "precipitation_probability_caution_max"
CONF_DAYLIGHT_GOOD_LUX = "daylight_good_lux"
CONF_DAYLIGHT_CAUTION_LUX = "daylight_caution_lux"
CONF_KP_CAUTION_MIN = "kp_caution_min"
CONF_KP_BAD_MIN = "kp_bad_min"
CONF_SATELLITES_GOOD_MIN = "satellites_good_min"
CONF_SATELLITES_CAUTION_MIN = "satellites_caution_min"
CONF_FLIGHT_ALTITUDE_MAX = "flight_altitude_max"
CONF_CLOUD_CLEARANCE_BUFFER = "cloud_clearance_buffer"

AIRCRAFT_LIMIT_OPTIONS = (
    CONF_WIND_GOOD_MAX,
    CONF_WIND_HARD_MAX,
    CONF_GUST_GOOD_MAX,
    CONF_GUST_HARD_MAX,
    CONF_TEMPERATURE_GOOD_MIN,
    CONF_TEMPERATURE_GOOD_MAX,
    CONF_TEMPERATURE_HARD_MIN,
    CONF_TEMPERATURE_HARD_MAX,
)

LIMIT_OPTIONS = (
    *AIRCRAFT_LIMIT_OPTIONS,
    CONF_VISIBILITY_GOOD_MIN,
    CONF_VISIBILITY_HARD_MIN,
    CONF_PRECIPITATION_PROBABILITY_GOOD_MAX,
    CONF_PRECIPITATION_PROBABILITY_CAUTION_MAX,
    CONF_DAYLIGHT_GOOD_LUX,
    CONF_DAYLIGHT_CAUTION_LUX,
    CONF_KP_CAUTION_MIN,
    CONF_KP_BAD_MIN,
    CONF_SATELLITES_GOOD_MIN,
    CONF_SATELLITES_CAUTION_MIN,
    CONF_FLIGHT_ALTITUDE_MAX,
    CONF_CLOUD_CLEARANCE_BUFFER,
)

# Weather providers
PROVIDER_NONE = "none"
PROVIDER_OPENMETEO = "open-meteo"
PROVIDER_METNO = "met.no"
PROVIDER_DMI = "dmi"
DEFAULT_PROVIDER = PROVIDER_OPENMETEO

WEATHER_PROVIDERS = {
    PROVIDER_OPENMETEO: "Open-Meteo",
    PROVIDER_METNO: "MET Norway with Open-Meteo fallback",
    PROVIDER_DMI: "DMI HARMONIE with Open-Meteo fallback",
    PROVIDER_NONE: "Local Home Assistant inputs only",
}

OPENMETEO_API_URL = "https://api.open-meteo.com/v1/forecast"
METNO_API_URL = "https://api.met.no/weatherapi/locationforecast/2.0/compact"
METNO_USER_AGENT = "ha-dronemet/0.2.0 https://github.com/PolarRaccoon/ha-dronemet"
KP_NOAA_1M_URL = "https://services.swpc.noaa.gov/json/planetary_k_index_1m.json"
KP_NOAA_3H_URL = "https://services.swpc.noaa.gov/products/noaa-planetary-k-index.json"

# Condition keys and states
CONDITION_WIND = "wind"
CONDITION_GUSTS = "gusts"
CONDITION_PRECIPITATION = "precipitation"
CONDITION_TEMPERATURE = "temperature"
CONDITION_VISIBILITY = "visibility"
CONDITION_DAYLIGHT = "daylight"
CONDITION_KP = "kp_index"
CONDITION_SATELLITES = "satellites"
CONDITION_CLOUD_CLEARANCE = "cloud_clearance"

CORE_CONDITIONS = (
    CONDITION_WIND,
    CONDITION_GUSTS,
    CONDITION_PRECIPITATION,
    CONDITION_TEMPERATURE,
    CONDITION_VISIBILITY,
    CONDITION_DAYLIGHT,
)

SCORE_GOOD = "good"
SCORE_CAUTION = "caution"
SCORE_BAD = "bad"
SCORE_UNKNOWN = "unknown"
SCORE_OPTIONS = (SCORE_GOOD, SCORE_CAUTION, SCORE_BAD)

PRECIPITATING_WEATHER_STATES = {
    "hail",
    "lightning",
    "lightning-rainy",
    "pouring",
    "rainy",
    "snowy",
    "snowy-rainy",
}

REDACT_CONFIG_KEYS = {
    CONF_LOCATION_NAME,
    CONF_LATITUDE,
    CONF_LONGITUDE,
    *LOCAL_ENTITY_OPTIONS,
}
