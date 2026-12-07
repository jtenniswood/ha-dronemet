"""Data coordinator for DroneMet."""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Awaitable, Callable, Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import Any

import aiohttp
from astral import Observer
from astral.sun import elevation as astral_elevation
from homeassistant.components.weather import (
    DOMAIN as WEATHER_DOMAIN,
)
from homeassistant.components.weather import (
    SERVICE_GET_FORECASTS,
    WeatherEntityFeature,
)
from homeassistant.const import (
    ATTR_SUPPORTED_FEATURES,
    STATE_UNAVAILABLE,
    STATE_UNKNOWN,
    UnitOfLength,
    UnitOfSpeed,
    UnitOfTemperature,
)
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator
from homeassistant.util.unit_conversion import (
    DistanceConverter,
    SpeedConverter,
    TemperatureConverter,
)

from .const import (
    CONDITION_CLOUD_CLEARANCE,
    CONDITION_DAYLIGHT,
    CONDITION_KP,
    CONDITION_SATELLITES,
    CONF_CLOUD_CLEARANCE_REQUIRED,
    CONF_DAYLIGHT_REQUIRED,
    CONF_KP_REQUIRED,
    CONF_LATITUDE,
    CONF_LOCAL_CLOUD_BASE_ENTITY,
    CONF_LOCAL_CLOUD_COVER_ENTITY,
    CONF_LOCAL_GUST_ENTITY,
    CONF_LOCAL_ILLUMINANCE_ENTITY,
    CONF_LOCAL_LOW_CLOUD_COVER_ENTITY,
    CONF_LOCAL_PRECIPITATION_ENTITY,
    CONF_LOCAL_PRECIPITATION_PROBABILITY_ENTITY,
    CONF_LOCAL_SATELLITE_ENTITY,
    CONF_LOCAL_TEMPERATURE_ENTITY,
    CONF_LOCAL_VISIBILITY_ENTITY,
    CONF_LOCAL_WIND_ENTITY,
    CONF_LONGITUDE,
    CONF_SATELLITES_REQUIRED,
    CONF_WEATHER_ENTITY,
    CONF_WEATHER_PROVIDER,
    CORE_CONDITIONS,
    DEFAULT_CLOUD_CLEARANCE_REQUIRED,
    DEFAULT_DAYLIGHT_REQUIRED,
    DEFAULT_KP_REQUIRED,
    DEFAULT_PROVIDER,
    DEFAULT_SATELLITES_REQUIRED,
    DOMAIN,
    FORECAST_HOURS,
    KP_NOAA_1M_URL,
    KP_NOAA_3H_URL,
    METNO_API_URL,
    METNO_USER_AGENT,
    OPENMETEO_API_URL,
    PRECIPITATING_WEATHER_STATES,
    PROVIDER_DMI,
    PROVIDER_METNO,
    PROVIDER_NONE,
    PROVIDER_OPENMETEO,
    SCORE_GOOD,
    UPDATE_INTERVAL,
)
from .models import FlightData, ForecastHour, get_thresholds
from .scoring import evaluate_conditions, overall_condition
from .twilight import estimate_outdoor_illuminance

_LOGGER = logging.getLogger(__name__)

_HOUR = timedelta(hours=1)
# WMO weather interpretation codes reported by Open-Meteo.
_WMO_WEATHER_CONDITIONS = {
    code: condition
    for condition, codes in (
        ("sunny", (0, 1)),
        ("partlycloudy", (2,)),
        ("cloudy", (3,)),
        ("fog", (45, 48)),
        ("rainy", (51, 53, 55, 56, 57, 61, 63, 66, 80, 81)),
        ("pouring", (65, 67, 82)),
        ("snowy", (71, 73, 75, 77, 85, 86)),
        ("lightning", (95,)),
        ("hail", (96, 99)),
    )
    for code in codes
}
_METNO_WEATHER_CONDITIONS = {
    "clearsky": "sunny",
    "fair": "partlycloudy",
    "partlycloudy": "partlycloudy",
    "cloudy": "cloudy",
    "fog": "fog",
    "rain": "rainy",
    "snow": "snowy",
    "sleet": "snowy-rainy",
}
_OPENMETEO_COMMON_FIELDS = (
    "temperature_2m",
    "precipitation",
    "wind_gusts_10m",
    "wind_direction_10m",
    "visibility",
    "cloud_cover",
    "cloud_cover_low",
    "weather_code",
)
_OPENMETEO_INTERVAL_FIELDS = (
    "wind_gusts_10m",
    "precipitation",
    "precipitation_probability",
    "weather_code",
)

_WEATHER_ENTITY_FORECAST_UNITS = (
    (
        "wind_speed",
        "wind_speed",
        "wind_speed_unit",
        SpeedConverter,
        UnitOfSpeed.METERS_PER_SECOND,
    ),
    (
        "gust_speed",
        "wind_gust_speed",
        "wind_speed_unit",
        SpeedConverter,
        UnitOfSpeed.METERS_PER_SECOND,
    ),
    (
        "temperature",
        "temperature",
        "temperature_unit",
        TemperatureConverter,
        UnitOfTemperature.CELSIUS,
    ),
    (
        "visibility",
        "visibility",
        "visibility_unit",
        DistanceConverter,
        UnitOfLength.KILOMETERS,
    ),
    (
        "precipitation_amount",
        "precipitation",
        "precipitation_unit",
        DistanceConverter,
        UnitOfLength.MILLIMETERS,
    ),
)

_WEATHER_FIELDS = (
    "weather_condition",
    "wind_speed",
    "gust_speed",
    "wind_direction",
    "temperature",
    "precipitation_active",
    "precipitation_amount",
    "precipitation_probability",
    "visibility",
    "cloud_cover",
    "low_cloud_cover",
    "fog_cover",
    "cloud_base",
)


def _as_float(value: Any) -> float | None:
    """Return a finite float or None."""
    try:
        result = float(value)
    except (TypeError, ValueError):
        return None
    if result != result or result in (float("inf"), float("-inf")):
        return None
    return result


def _metno_weather_condition(value: Any) -> str | None:
    """Map a MET Norway summary symbol to a Home Assistant weather state."""
    if not isinstance(value, str):
        return None
    symbol, _, daylight = value.partition("_")
    if symbol == "clearsky" and daylight == "night":
        return "clear-night"
    if symbol.endswith("andthunder"):
        return "lightning-rainy"
    if symbol.startswith("heavyrain"):
        return "pouring"
    symbol = symbol.removeprefix("light").removeprefix("heavy").removesuffix("showers")
    return _METNO_WEATHER_CONDITIONS.get(symbol)


def _parse_datetime(value: Any) -> datetime | None:
    """Parse an API timestamp as an aware datetime."""
    if not isinstance(value, str):
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=UTC)
    return parsed.astimezone(UTC)


def _speed_to_ms(value: float, unit: str | None) -> float | None:
    normalized = (unit or "m/s").strip().lower()
    factors = {
        "m/s": 1.0,
        "km/h": 1.0 / 3.6,
        "kmh": 1.0 / 3.6,
        "mph": 0.44704,
        "kn": 0.514444,
        "kt": 0.514444,
        "kts": 0.514444,
    }
    factor = factors.get(normalized)
    return value * factor if factor is not None else None


def _temperature_to_c(value: float, unit: str | None) -> float | None:
    normalized = (unit or "°c").strip().lower()
    if normalized in {"°c", "c", "celsius"}:
        return value
    if normalized in {"°f", "f", "fahrenheit"}:
        return (value - 32.0) * 5.0 / 9.0
    if normalized in {"k", "kelvin"}:
        return value - 273.15
    return None


def _distance_to_km(value: float, unit: str | None) -> float | None:
    normalized = (unit or "km").strip().lower()
    factors = {
        "km": 1.0,
        "m": 0.001,
        "mi": 1.609344,
        "mile": 1.609344,
        "miles": 1.609344,
        "nmi": 1.852,
    }
    factor = factors.get(normalized)
    return value * factor if factor is not None else None


def _distance_to_m(value: float, unit: str | None) -> float | None:
    normalized = (unit or "m").strip().lower()
    factors = {
        "m": 1.0,
        "meter": 1.0,
        "meters": 1.0,
        "km": 1000.0,
        "ft": 0.3048,
        "feet": 0.3048,
    }
    factor = factors.get(normalized)
    return value * factor if factor is not None else None


def _cloud_base_to_m(value: Any) -> float | None:
    """Normalize provider cloud-base values and no-cloud sentinels."""
    result = _as_float(value)
    return result if result is not None and result > 0 else None


@dataclass(slots=True)
class _ProviderWeather:
    """Current model inputs and the provider's hourly forecast by start time."""

    current: FlightData = field(default_factory=FlightData)
    hourly: dict[datetime, FlightData] = field(default_factory=dict)


class DroneMetCoordinator(DataUpdateCoordinator[FlightData]):
    """Fetch cloud inputs, merge local entities and evaluate conditions."""

    def __init__(self, hass: HomeAssistant, config: dict[str, Any]) -> None:
        super().__init__(
            hass,
            logger=_LOGGER,
            name=DOMAIN,
            update_interval=UPDATE_INTERVAL,
        )
        self.config = config
        self._lat = float(config.get(CONF_LATITUDE, hass.config.latitude))
        self._lon = float(config.get(CONF_LONGITUDE, hass.config.longitude))
        self._provider = config.get(CONF_WEATHER_PROVIDER, DEFAULT_PROVIDER)
        self._session = async_get_clientsession(hass)
        self._provider_data: FlightData | None = None

    async def _async_update_data(self) -> FlightData:
        weather_result, entity_forecast, kp_result = await asyncio.gather(
            self._fetch_weather(),
            self._fetch_weather_entity_forecast(),
            self._fetch_kp(),
        )

        provider_data = weather_result.current.copy()
        provider_data.kp_index = kp_result[0]
        provider_data.kp_observed_at = kp_result[1]
        provider_data.errors.update(kp_result[2])
        if kp_result[0] is not None:
            provider_data.sources["kp_index"] = "NOAA SWPC"
            if kp_result[1] is not None:
                provider_data.source_updated_at["kp_index"] = kp_result[1]
        provider_data.retrieved_at = datetime.now(UTC)
        provider_data.forecast = self._build_forecast(
            self._merge_weather_entity_forecast(entity_forecast, weather_result.hourly),
            provider_data.retrieved_at,
        )
        self._provider_data = provider_data.copy()
        return self._build_current_data(provider_data)

    async def async_refresh_derived_data(self) -> None:
        """Re-read local entities and twilight without delaying cloud polling."""
        if self._provider_data is None:
            return
        # async_set_updated_data() resets DataUpdateCoordinator's refresh interval.
        # This method runs every minute, so using it here would perpetually postpone
        # the 15-minute provider poll. Replace the derived snapshot and notify
        # entities directly, leaving the provider refresh timer untouched.
        self.data = self._build_current_data(self._provider_data)
        self.async_update_listeners()

    def _build_current_data(self, provider_data: FlightData) -> FlightData:
        data = provider_data.copy()
        self._apply_weather_entity(data)
        self._apply_direct_local_entities(data)
        now = datetime.now(UTC)
        self._apply_twilight(data, now)
        data.forecast = tuple(hour for hour in data.forecast if hour.start >= now)

        thresholds = get_thresholds(self.config)
        data.scores = evaluate_conditions(data, thresholds)
        cloud_clearance_required = self.config.get(
            CONF_CLOUD_CLEARANCE_REQUIRED, DEFAULT_CLOUD_CLEARANCE_REQUIRED
        )
        cloud_clearance_enabled = bool(
            self.config.get(CONF_LOCAL_CLOUD_BASE_ENTITY)
            or cloud_clearance_required
            or self._provider == PROVIDER_DMI
        )
        if not cloud_clearance_enabled:
            data.scores.pop(CONDITION_CLOUD_CLEARANCE, None)
        required = self._required_weather_conditions()
        if self.config.get(CONF_KP_REQUIRED, DEFAULT_KP_REQUIRED):
            required.append(CONDITION_KP)
        if self.config.get(CONF_SATELLITES_REQUIRED, DEFAULT_SATELLITES_REQUIRED):
            required.append(CONDITION_SATELLITES)
        data.overall = overall_condition(data.scores, required)
        return data

    def _required_weather_conditions(self) -> list[str]:
        required = list(CORE_CONDITIONS)
        if not self.config.get(CONF_DAYLIGHT_REQUIRED, DEFAULT_DAYLIGHT_REQUIRED):
            required.remove(CONDITION_DAYLIGHT)
        if self.config.get(
            CONF_CLOUD_CLEARANCE_REQUIRED, DEFAULT_CLOUD_CLEARANCE_REQUIRED
        ):
            required.append(CONDITION_CLOUD_CLEARANCE)
        return required

    def _build_forecast(
        self, hourly: dict[datetime, FlightData], now: datetime
    ) -> tuple[ForecastHour, ...]:
        thresholds = get_thresholds(self.config)
        required = self._required_weather_conditions()
        end = now + FORECAST_HOURS * _HOUR
        forecast = []
        for start, data in sorted(hourly.items()):
            if not now <= start < end:
                continue
            self._apply_twilight(data, start)
            scores = evaluate_conditions(data, thresholds)
            forecast.append(
                ForecastHour(
                    start=start,
                    condition=overall_condition(scores, required),
                    weather_condition=data.weather_condition,
                    is_daytime=(
                        data.solar_elevation >= 0
                        if data.solar_elevation is not None
                        else None
                    ),
                    wind_speed=data.wind_speed,
                    gust_speed=data.gust_speed,
                    precipitation_probability=data.precipitation_probability,
                    issues=tuple(
                        (key, scores[key])
                        for key in required
                        if scores[key] != SCORE_GOOD
                    ),
                )
            )
        return tuple(forecast[:FORECAST_HOURS])

    async def _fetch_weather(self) -> _ProviderWeather:
        if self._provider == PROVIDER_NONE:
            return _ProviderWeather()

        if self._provider == PROVIDER_OPENMETEO:
            return await self._safe_weather_fetch(
                PROVIDER_OPENMETEO, self._fetch_openmeteo
            )

        if self._provider == PROVIDER_METNO:
            # Open-Meteo fills fields MET compact does not reliably provide,
            # especially visibility and precipitation probability in some regions.
            metno, openmeteo = await asyncio.gather(
                self._safe_weather_fetch(PROVIDER_METNO, self._fetch_metno),
                self._safe_weather_fetch(PROVIDER_OPENMETEO, self._fetch_openmeteo),
            )
            return self._merge_provider_weather(metno, openmeteo)

        if self._provider == PROVIDER_DMI:
            # DMI HARMONIE supplies low-level cloud, fog and cloud-base fields;
            # the general Open-Meteo model fills any field unavailable at the
            # configured point or beyond DMI's regional/time coverage.
            dmi, openmeteo = await asyncio.gather(
                self._safe_weather_fetch(PROVIDER_DMI, self._fetch_dmi),
                self._safe_weather_fetch(PROVIDER_OPENMETEO, self._fetch_openmeteo),
            )
            return self._merge_provider_weather(dmi, openmeteo)

        return _ProviderWeather(
            current=FlightData(
                errors={"weather": f"Unknown provider: {self._provider}"}
            )
        )

    async def _safe_weather_fetch(
        self,
        provider: str,
        fetcher: Callable[[], Awaitable[_ProviderWeather]],
    ) -> _ProviderWeather:
        try:
            return await fetcher()
        except TimeoutError:
            return _ProviderWeather(
                current=FlightData(errors={provider: "Request timed out"})
            )
        except (aiohttp.ClientError, KeyError, TypeError, ValueError) as err:
            _LOGGER.debug("%s weather fetch failed: %s", provider, err)
            return _ProviderWeather(
                current=FlightData(errors={provider: type(err).__name__})
            )

    def _merge_provider_weather(
        self, primary: _ProviderWeather, fallback: _ProviderWeather
    ) -> _ProviderWeather:
        hourly = {**fallback.hourly, **primary.hourly}
        for start in primary.hourly.keys() & fallback.hourly.keys():
            hourly[start] = self._merge_weather(
                primary.hourly[start], fallback.hourly[start]
            )
        return _ProviderWeather(
            self._merge_weather(primary.current, fallback.current), hourly
        )

    def _merge_weather(self, primary: FlightData, fallback: FlightData) -> FlightData:
        merged = primary.copy()
        for field_name in _WEATHER_FIELDS:
            if getattr(merged, field_name) is None:
                value = getattr(fallback, field_name)
                if value is not None:
                    setattr(merged, field_name, value)
                    if field_name in fallback.sources:
                        merged.sources[field_name] = fallback.sources[field_name]
                    if field_name in fallback.source_updated_at:
                        merged.source_updated_at[field_name] = (
                            fallback.source_updated_at[field_name]
                        )
        levels = {**fallback.wind_speed_levels, **primary.wind_speed_levels}
        merged.wind_speed_levels = levels
        if (scored_wind := self._wind_for_flight_ceiling(levels)) is not None:
            max_height, max_wind = scored_wind
            if merged.wind_speed is None or max_wind > merged.wind_speed:
                merged.wind_speed = max_wind
                if max_height in fallback.wind_speed_levels:
                    merged.sources["wind_speed"] = fallback.sources.get(
                        "wind_speed", "Open-Meteo"
                    )
                    if "wind_speed" in fallback.source_updated_at:
                        merged.source_updated_at["wind_speed"] = (
                            fallback.source_updated_at["wind_speed"]
                        )
        if merged.provider_observed_at is None:
            merged.provider_observed_at = fallback.provider_observed_at
        merged.errors.update(fallback.errors)
        return merged

    def _wind_for_flight_ceiling(
        self, levels: dict[str, float]
    ) -> tuple[str, float] | None:
        """Return the strongest model wind at or below the planned ceiling."""
        ceiling = get_thresholds(self.config).flight_altitude_max
        eligible = {
            height: speed
            for height, speed in levels.items()
            if (height_m := _as_float(height.removesuffix("m"))) is not None
            and height_m <= ceiling
        }
        if not eligible:
            return None
        return max(eligible.items(), key=lambda item: item[1])

    async def _fetch_openmeteo(self) -> _ProviderWeather:
        return await self._fetch_openmeteo_model(
            "Open-Meteo", (10, 80, 120), ("precipitation_probability",)
        )

    async def _fetch_dmi(self) -> _ProviderWeather:
        return await self._fetch_openmeteo_model(
            "DMI HARMONIE via Open-Meteo",
            (10, 50, 100, 150),
            ("cloud_cover_2m", "cloud_base"),
            model="dmi_seamless",
        )

    async def _fetch_openmeteo_model(
        self,
        source: str,
        wind_heights: tuple[int, ...],
        extra_fields: tuple[str, ...],
        *,
        model: str | None = None,
    ) -> _ProviderWeather:
        fields = (
            *_OPENMETEO_COMMON_FIELDS,
            *extra_fields,
            *(f"wind_speed_{height}m" for height in wind_heights),
        )
        params = {
            "latitude": round(self._lat, 3),
            "longitude": round(self._lon, 3),
            "current": ",".join(fields),
            "hourly": ",".join(fields),
            "wind_speed_unit": "ms",
            "timezone": "UTC",
            # Include the current hour and the last forecast hour's endpoint.
            "forecast_hours": FORECAST_HOURS + 2,
        }
        if model is not None:
            params["models"] = model
        async with self._session.get(
            OPENMETEO_API_URL,
            params=params,
            timeout=aiohttp.ClientTimeout(total=15),
        ) as response:
            response.raise_for_status()
            payload = await response.json()

        current = self._openmeteo_data(payload["current"], source, wind_heights)
        hourly = {}
        series = payload.get("hourly")
        if isinstance(series, dict) and isinstance(series.get("time"), list):
            rows = {
                start: {
                    key: values[index]
                    for key in fields
                    if isinstance((values := series.get(key)), list)
                    and index < len(values)
                }
                for index, timestamp in enumerate(series["time"])
                if (start := _parse_datetime(timestamp)) is not None
            }
            for start, values in rows.items():
                end_values = rows.get(start + _HOUR, {})
                # Open-Meteo reports gust maxima and precipitation for the
                # preceding hour. Use the row at the end of the forecast hour.
                period = {
                    key: end_values.get(key) for key in _OPENMETEO_INTERVAL_FIELDS
                }
                data = self._openmeteo_data(
                    {**values, **period, "time": start.isoformat()},
                    source,
                    wind_heights,
                )
                if data.sources:
                    hourly[start] = data
        return _ProviderWeather(current, hourly)

    def _openmeteo_data(
        self, values: dict[str, Any], source: str, wind_heights: tuple[int, ...]
    ) -> FlightData:
        levels = {
            f"{height}m": value
            for height in wind_heights
            if (value := _as_float(values.get(f"wind_speed_{height}m"))) is not None
        }
        scored_wind = self._wind_for_flight_ceiling(levels)
        precipitation = _as_float(values.get("precipitation"))
        weather_code = _as_float(values.get("weather_code"))
        precipitation_active = None
        if precipitation is not None or weather_code is not None:
            precipitation_active = bool(
                (precipitation is not None and precipitation > 0)
                or (weather_code is not None and weather_code >= 51)
            )

        data = FlightData(
            weather_condition=(
                _WMO_WEATHER_CONDITIONS.get(int(weather_code))
                if weather_code is not None and weather_code.is_integer()
                else None
            ),
            wind_speed=scored_wind[1] if scored_wind else None,
            wind_speed_levels=levels,
            gust_speed=_as_float(values.get("wind_gusts_10m")),
            wind_direction=_as_float(values.get("wind_direction_10m")),
            temperature=_as_float(values.get("temperature_2m")),
            precipitation_active=precipitation_active,
            precipitation_amount=precipitation,
            precipitation_probability=_as_float(
                values.get("precipitation_probability")
            ),
            visibility=(
                visibility_m / 1000.0
                if (visibility_m := _as_float(values.get("visibility"))) is not None
                else None
            ),
            cloud_cover=_as_float(values.get("cloud_cover")),
            low_cloud_cover=_as_float(values.get("cloud_cover_low")),
            fog_cover=_as_float(values.get("cloud_cover_2m")),
            cloud_base=_cloud_base_to_m(values.get("cloud_base")),
            provider_observed_at=_parse_datetime(values.get("time")),
        )
        self._attribute_weather(data, source)
        return data

    async def _fetch_metno(self) -> _ProviderWeather:
        params = {"lat": round(self._lat, 3), "lon": round(self._lon, 3)}
        headers = {"User-Agent": METNO_USER_AGENT}
        async with self._session.get(
            METNO_API_URL,
            params=params,
            headers=headers,
            timeout=aiohttp.ClientTimeout(total=15),
        ) as response:
            response.raise_for_status()
            payload = await response.json()

        timeseries = payload["properties"]["timeseries"]
        current = self._metno_data(timeseries[0]) if timeseries else FlightData()
        hourly = {}
        for row in timeseries:
            try:
                data = self._metno_data(row, forecast=True)
            except (AttributeError, KeyError, TypeError):
                continue
            if data.provider_observed_at is not None and data.sources:
                hourly[data.provider_observed_at] = data
        return _ProviderWeather(current, hourly)

    def _metno_data(self, row: dict[str, Any], *, forecast: bool = False) -> FlightData:
        values = row["data"]
        instant = values["instant"]["details"]
        wind_speed = _as_float(instant.get("wind_speed"))
        next_hour = values.get("next_1_hours", {})
        symbol = next_hour.get("summary", {}).get("symbol_code")
        data = FlightData(
            weather_condition=_metno_weather_condition(symbol),
            wind_speed=wind_speed,
            wind_speed_levels={"10m": wind_speed} if wind_speed is not None else {},
            gust_speed=_as_float(instant.get("wind_speed_of_gust")),
            wind_direction=_as_float(instant.get("wind_from_direction")),
            temperature=_as_float(instant.get("air_temperature")),
            cloud_cover=_as_float(instant.get("cloud_area_fraction")),
            low_cloud_cover=_as_float(instant.get("cloud_area_fraction_low")),
            fog_cover=_as_float(instant.get("fog_area_fraction")),
            provider_observed_at=_parse_datetime(row.get("time")),
        )
        if forecast:
            details = next_hour.get("details", {})
            data.precipitation_amount = _as_float(details.get("precipitation_amount"))
            data.precipitation_probability = _as_float(
                details.get("probability_of_precipitation")
            )
        self._attribute_weather(data, "MET Norway")
        return data

    @staticmethod
    def _attribute_weather(data: FlightData, source: str) -> None:
        for field_name in _WEATHER_FIELDS:
            if getattr(data, field_name) is not None:
                data.sources[field_name] = source
                if data.provider_observed_at is not None:
                    data.source_updated_at[field_name] = data.provider_observed_at

    async def _fetch_kp(
        self,
    ) -> tuple[float | None, datetime | None, dict[str, str]]:
        errors: dict[str, str] = {}
        try:
            value, observed_at = await self._fetch_kp_endpoint(
                KP_NOAA_1M_URL,
                "estimated_kp",
                max_age=timedelta(minutes=30),
            )
            if value is not None:
                return value, observed_at, errors
        except (TimeoutError, aiohttp.ClientError, KeyError, TypeError, ValueError):
            pass

        try:
            value, observed_at = await self._fetch_kp_endpoint(
                KP_NOAA_3H_URL,
                "Kp",
                max_age=timedelta(hours=6),
            )
            if value is not None:
                return value, observed_at, errors
        except (TimeoutError, aiohttp.ClientError, KeyError, TypeError, ValueError):
            pass

        errors["kp"] = "NOAA Kp data unavailable or stale"
        return None, None, errors

    async def _fetch_kp_endpoint(
        self, url: str, field_name: str, max_age: timedelta
    ) -> tuple[float | None, datetime | None]:
        async with self._session.get(
            url, timeout=aiohttp.ClientTimeout(total=10)
        ) as response:
            response.raise_for_status()
            payload = await response.json(content_type=None)

        if not isinstance(payload, list):
            return None, None
        now = datetime.now(UTC)
        for row in reversed(payload):
            if not isinstance(row, dict):
                continue
            value = _as_float(row.get(field_name))
            observed_at = _parse_datetime(row.get("time_tag"))
            if value is None or observed_at is None:
                continue
            if now - observed_at <= max_age:
                return value, observed_at
        return None, None

    async def _fetch_weather_entity_forecast(self) -> dict[datetime, FlightData]:
        """Read the selected Home Assistant entity's hourly forecast."""
        if not (entity_id := self.config.get(CONF_WEATHER_ENTITY)):
            return {}
        state = self.hass.states.get(entity_id)
        if state is None or state.state == STATE_UNAVAILABLE:
            return {}
        features = state.attributes.get(ATTR_SUPPORTED_FEATURES, 0)
        if not isinstance(features, int) or not (
            features & WeatherEntityFeature.FORECAST_HOURLY
        ):
            return {}

        try:
            async with asyncio.timeout(15):
                response = await self.hass.services.async_call(
                    WEATHER_DOMAIN,
                    SERVICE_GET_FORECASTS,
                    {"type": "hourly"},
                    target={"entity_id": entity_id},
                    blocking=True,
                    return_response=True,
                )
        except (HomeAssistantError, TimeoutError, aiohttp.ClientError) as err:
            _LOGGER.debug("Home Assistant weather forecast unavailable: %s", err)
            return {}

        rows = (response or {}).get(entity_id, {}).get("forecast")
        if not isinstance(rows, list):
            return {}

        forecast = {}
        for row in rows:
            if (
                not isinstance(row, dict)
                or (start := _parse_datetime(row.get("datetime"))) is None
            ):
                continue
            data = self._weather_entity_forecast_data(row, state.attributes)
            self._attribute_weather(data, entity_id)
            if data.sources:
                forecast[start] = data
        return forecast

    @staticmethod
    def _weather_entity_forecast_data(
        row: Mapping[str, Any], units: Mapping[str, Any]
    ) -> FlightData:
        converted = {}
        for (
            field_name,
            key,
            unit_key,
            converter,
            target_unit,
        ) in _WEATHER_ENTITY_FORECAST_UNITS:
            value = _as_float(row.get(key))
            unit = units.get(unit_key)
            if (
                value is not None
                and isinstance(unit, str)
                and unit in converter.VALID_UNITS
            ):
                converted[field_name] = converter.convert(value, unit, target_unit)

        condition = row.get("condition")
        wet = isinstance(condition, str) and condition in PRECIPITATING_WEATHER_STATES
        return FlightData(
            **converted,
            weather_condition=(
                condition
                if isinstance(condition, str)
                and condition not in {"", STATE_UNKNOWN, STATE_UNAVAILABLE}
                else None
            ),
            wind_direction=_as_float(row.get("wind_bearing")),
            cloud_cover=_as_float(row.get("cloud_coverage")),
            precipitation_active=True if wet else None,
            precipitation_probability=_as_float(row.get("precipitation_probability")),
        )

    def _merge_weather_entity_forecast(
        self,
        forecast: dict[datetime, FlightData],
        fallback: dict[datetime, FlightData],
    ) -> dict[datetime, FlightData]:
        # Some time zones use a fractional hour. Keep the entity's actual start
        # time and avoid counting the cloud model's overlapping hourly slot twice.
        entity_hours = {
            start.replace(minute=0, second=0, microsecond=0) for start in forecast
        }
        merged = {
            start: data
            for start, data in fallback.items()
            if start.replace(minute=0, second=0, microsecond=0) not in entity_hours
        }
        for start, data in forecast.items():
            merged[start] = (
                self._merge_weather(data, fallback[start])
                if start in fallback
                else data
            )
        return merged

    def _apply_weather_entity(self, data: FlightData) -> None:
        entity_id = self.config.get(CONF_WEATHER_ENTITY)
        state = self.hass.states.get(entity_id) if entity_id else None
        if state is None or state.state in {STATE_UNKNOWN, STATE_UNAVAILABLE}:
            return

        data.weather_condition = state.state
        data.sources["weather_condition"] = entity_id
        data.source_updated_at["weather_condition"] = state.last_updated
        attrs = state.attributes
        source = entity_id
        candidates: tuple[
            tuple[str, str, Callable[[float, str | None], float | None]], ...
        ] = (
            ("wind_speed", "wind_speed", _speed_to_ms),
            ("gust_speed", "wind_gust_speed", _speed_to_ms),
            ("temperature", "temperature", _temperature_to_c),
            ("visibility", "visibility", _distance_to_km),
        )
        units = {
            "wind_speed": attrs.get("wind_speed_unit"),
            "gust_speed": attrs.get("wind_speed_unit"),
            "temperature": attrs.get("temperature_unit"),
            "visibility": attrs.get("visibility_unit"),
        }
        for field_name, attr_name, converter in candidates:
            raw_value = _as_float(attrs.get(attr_name))
            if raw_value is not None:
                converted = converter(raw_value, units[field_name])
                if converted is not None:
                    setattr(data, field_name, converted)
                    data.sources[field_name] = source
                    data.source_updated_at[field_name] = state.last_updated

        for field_name, attr_name in (
            ("wind_direction", "wind_bearing"),
            ("cloud_cover", "cloud_coverage"),
            ("precipitation_probability", "precipitation_probability"),
        ):
            value = _as_float(attrs.get(attr_name))
            if value is not None:
                setattr(data, field_name, value)
                data.sources[field_name] = source
                data.source_updated_at[field_name] = state.last_updated

        data.precipitation_active = state.state in PRECIPITATING_WEATHER_STATES
        data.precipitation_amount = None
        data.sources["precipitation_active"] = source
        data.source_updated_at["precipitation_active"] = state.last_updated
        data.sources.pop("precipitation_amount", None)
        data.source_updated_at.pop("precipitation_amount", None)

    def _apply_direct_local_entities(self, data: FlightData) -> None:
        self._apply_numeric_entity(
            data, "wind_speed", CONF_LOCAL_WIND_ENTITY, _speed_to_ms
        )
        self._apply_numeric_entity(
            data, "gust_speed", CONF_LOCAL_GUST_ENTITY, _speed_to_ms
        )
        self._apply_numeric_entity(
            data,
            "temperature",
            CONF_LOCAL_TEMPERATURE_ENTITY,
            _temperature_to_c,
        )
        self._apply_numeric_entity(
            data,
            "visibility",
            CONF_LOCAL_VISIBILITY_ENTITY,
            _distance_to_km,
        )
        self._apply_numeric_entity(data, "cloud_cover", CONF_LOCAL_CLOUD_COVER_ENTITY)
        self._apply_numeric_entity(
            data, "low_cloud_cover", CONF_LOCAL_LOW_CLOUD_COVER_ENTITY
        )
        self._apply_numeric_entity(
            data,
            "cloud_base",
            CONF_LOCAL_CLOUD_BASE_ENTITY,
            _distance_to_m,
        )
        self._apply_numeric_entity(
            data,
            "precipitation_probability",
            CONF_LOCAL_PRECIPITATION_PROBABILITY_ENTITY,
        )
        self._apply_numeric_entity(data, "illuminance", CONF_LOCAL_ILLUMINANCE_ENTITY)
        self._apply_numeric_entity(data, "satellite_count", CONF_LOCAL_SATELLITE_ENTITY)

        precip_entity_id = self.config.get(CONF_LOCAL_PRECIPITATION_ENTITY)
        precip_state = (
            self.hass.states.get(precip_entity_id) if precip_entity_id else None
        )
        if precip_state is not None and precip_state.state not in {
            STATE_UNKNOWN,
            STATE_UNAVAILABLE,
        }:
            if precip_state.entity_id.startswith("binary_sensor."):
                data.precipitation_active = precip_state.state == "on"
                data.precipitation_amount = None
                data.sources["precipitation_active"] = precip_entity_id
                data.source_updated_at["precipitation_active"] = (
                    precip_state.last_updated
                )
                data.sources.pop("precipitation_amount", None)
                data.source_updated_at.pop("precipitation_amount", None)
            elif (value := _as_float(precip_state.state)) is not None:
                data.precipitation_amount = value
                data.precipitation_active = value > 0
                data.sources["precipitation_active"] = precip_entity_id
                data.sources["precipitation_amount"] = precip_entity_id
                data.source_updated_at["precipitation_active"] = (
                    precip_state.last_updated
                )
                data.source_updated_at["precipitation_amount"] = (
                    precip_state.last_updated
                )

        if (
            self.config.get(CONF_LOCAL_ILLUMINANCE_ENTITY)
            and data.illuminance is not None
        ):
            data.illuminance_estimated = False

    def _apply_numeric_entity(
        self,
        data: FlightData,
        field_name: str,
        option_key: str,
        converter: Callable[[float, str | None], float | None] | None = None,
    ) -> None:
        entity_id = self.config.get(option_key)
        state = self.hass.states.get(entity_id) if entity_id else None
        if state is None or state.state in {STATE_UNKNOWN, STATE_UNAVAILABLE}:
            return
        value = _as_float(state.state)
        if value is None:
            return
        if converter is not None:
            value = converter(value, state.attributes.get("unit_of_measurement"))
        if value is None:
            return
        setattr(data, field_name, value)
        data.sources[field_name] = entity_id
        data.source_updated_at[field_name] = state.last_updated

    def _apply_twilight(self, data: FlightData, at: datetime) -> None:
        observer = Observer(latitude=self._lat, longitude=self._lon)
        data.solar_elevation = round(float(astral_elevation(observer, at)), 2)
        data.sources["solar_elevation"] = "Astral"
        data.source_updated_at["solar_elevation"] = at

        if not data.illuminance_estimated and data.illuminance is not None:
            return
        if data.cloud_cover is None:
            data.illuminance = None
            data.sources.pop("illuminance", None)
            data.source_updated_at.pop("illuminance", None)
            return
        data.illuminance = estimate_outdoor_illuminance(
            data.solar_elevation, data.cloud_cover
        )
        data.illuminance_estimated = True
        data.sources["illuminance"] = "Estimated from solar elevation and cloud cover"
        data.source_updated_at["illuminance"] = at
