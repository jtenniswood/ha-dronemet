# DroneMet

**Drone Flight Conditions for Home Assistant**

DroneMet provides a quick, local-first view of environmental conditions before
you pack or launch a drone. It combines Home Assistant sensors, optional
weather-provider fallback, weather-aware daylight, and the NOAA planetary Kp
index into a conservative pre-flight summary.

It is decision support, not flight authorization. A `good` result only means
that the configured environmental inputs are available and inside your chosen
limits. It does **not** check airspace, NOTAMs, temporary restrictions, local
law, aircraft status, batteries, obstacles, people, or the conditions along the
whole flight path. The pilot remains responsible for the flight.

This repository currently contains a **beta** intended for local testing before
a public release.

The current test build is `0.2.0-beta.7`. It uses Home Assistant's bundled
Astral library rather than trying to install a conflicting package version.

> **Renamed integration:** beta 6 changes the integration domain from
> `drone_pilot` to `drone_met`. Existing beta testers must remove Drone Pilot
> and add DroneMet as a new integration once. See [`TESTING.md`](TESTING.md).

## What changed from the personal prototype

- Renamed the overall result from “safe to fly” to **Flight conditions**.
- Replaced the ambiguous safety binary sensor with **Flight conditions
  problem**. It is `on` for caution/bad, `off` only for good, and unavailable
  when a required input is unknown.
- Added a DJI Mini 4 Pro preset plus fully editable limits and a custom profile.
- Made local Home Assistant entities authoritative, with per-field cloud
  fallback.
- Added current precipitation detection; reported current rain always scores bad.
- Calculates solar elevation for the configured flight coordinates every
  minute, then estimates outdoor lux using cloud cover. A real lux sensor wins.
- Changed Kp to a storm advisory by default: good below 5, caution from 5, bad
  from 7. It can optionally affect the overall result.
- Removed synthetic satellite estimates. Satellite entities appear only when a
  real Home Assistant sensor is configured (for example, a Meshtastic-derived
  count).
- Uses Home Assistant's shared HTTP session and fetches independent sources
  concurrently.
- Adds source attribution, timestamps, diagnostics, translations, tests, and
  HACS repository metadata.
- Separates total cloud cover, low cloud cover, fog, and estimated cloud base.
  Low-cloud percentage is context only; cloud-base clearance can optionally
  affect the overall result.

## Conditions and defaults

The DJI Mini 4 Pro profile distinguishes conservative recommended limits from
hard limits. Crossing a recommended limit yields `caution`; crossing a hard
limit yields `bad`.

| Condition | Good | Caution | Bad | Overall by default |
|---|---:|---:|---:|:---:|
| Wind | ≤ 7.0 m/s | > 7.0 to 10.7 m/s | > 10.7 m/s | Yes |
| Gust | ≤ 9.0 m/s | > 9.0 to 10.7 m/s | > 10.7 m/s | Yes |
| Temperature | 5 to 38 °C | 0–5 or 38–40 °C | outside 0 to 40 °C | Yes |
| Visibility | ≥ 5 km | 1.5 to 5 km | < 1.5 km | Yes |
| Precipitation | none and ≤ 10% | none and 10–30% | active or > 30% | Yes |
| Daylight | ≥ 1000 lx | 100–1000 lx | < 100 lx | Yes |
| Planetary Kp | < 5 | 5 to < 7 | ≥ 7 | No |
| Real satellite count | ≥ 10 | 6–9 | < 6 | No |
| Cloud-base clearance | > ceiling + 100 m | > ceiling to ceiling + 100 m | ≤ configured ceiling | No |

DJI documents a 10.7 m/s wind-speed resistance and an operating temperature of
-10 to 40 °C in the [official Mini 4 Pro specifications](https://www.dji.com/mini-4-pro/specs).
The preset deliberately uses a more
conservative 0 °C hard minimum and 5 °C recommended minimum. Every threshold
is editable in **Settings → Devices & services → DroneMet → Configure**.

### DJI drone profiles

The presets cover DJI's current and discontinued consumer and cinematography
aircraft, including the original Phantom models. Controller and accessory
bundles use the preset for their aircraft. See the [DJI Store lineup](https://store.dji.com/uk?set_country=gb),
[aircraft specifications index](https://support.dji.com/help/content?customId=en-us03400006554&lang=en&re=US&spaceId=34),
and [download archive](https://www.dji.com/downloads). Use **Custom drone**
for specialist and enterprise aircraft.

| Drone | DroneMet hard wind and gust limit (m/s) | DJI aircraft operating temperature (°C) |
|---|---:|---:|
| [DJI Air 2S](https://www.dji.com/support/product/air-2s) | 10.7 | 0 to 40 |
| [DJI Air 3](https://www.dji.com/support/product/air-3) | 12 | −10 to 40 |
| [DJI Air 3S](https://www.dji.com/air-3s/specs) | 12 | −10 to 40 |
| [DJI Avata](https://www.dji.com/avata/specs) | 10.7 | −10 to 40 |
| [DJI Avata 2](https://www.dji.com/avata-2/specs) | 10.7 | −10 to 40 |
| [DJI Avata 360](https://www.dji.com/se/avata-360/specs?set_region=SE) | 10.7 | −10 to 40 |
| [DJI Flip](https://www.dji.com/flip/specs) | 10.7 | −10 to 40 |
| [DJI FPV](https://dl.djicdn.com/downloads/DJI_FPV/20230725/DJI_FPV_Explorer_Combo_Safety_Guidelines_v1.0_5langs.pdf#page=2) | 13.8 | −10 to 40 |
| [DJI Inspire 1](https://www.dji.com/support/product/inspire-1) | 10 | −10 to 40 |
| [DJI Inspire 1 Pro](https://www-v1.dji.com/inspire-1-pro-and-raw/spec.html) | 10 | −10 to 40 |
| [DJI Inspire 1 RAW](https://www.dji.com/downloads/products/inspire-1-pro-and-raw) | 10 | −10 to 40 |
| [DJI Inspire 1 V2.0](https://www.dji.com/products/compare-inspire) | 10 | −10 to 40 |
| [DJI Inspire 2](https://www.dji.com/inspire-2/specs) | 10 | −20 to 40 |
| [DJI Inspire 3](https://www.dji.com/inspire-3/specs) | 12 at takeoff and landing | −20 to 40 |
| [DJI Lito 1](https://www.dji.com/uk/lito-1/specs?set_region=GB&site=brandsite) | 10.7 | 0 to 40 |
| [DJI Lito X1](https://www.dji.com/se/lito-x1/specs?set_region=SE) | 10.7 | −10 to 40 |
| [DJI Mavic 2 Pro](https://www.dji.com/mavic-2/info#specs) | 8 | −10 to 40 |
| [DJI Mavic 2 Zoom](https://www.dji.com/mavic-2/info#specs) | 8 | −10 to 40 |
| [DJI Mavic 3](https://www.dji.com/mavic-3/specs) | 12 | −10 to 40 |
| [DJI Mavic 3 Cine](https://www.dji.com/mavic-3/specs) | 12 | −10 to 40 |
| [DJI Mavic 3 Classic](https://www.dji.com/mavic-3-classic/specs) | 12 | −10 to 40 |
| [DJI Mavic 3 Pro](https://www.dji.com/mavic-3-pro/specs) | 12 | −10 to 40 |
| [DJI Mavic 3 Pro Cine](https://www.dji.com/mavic-3-pro/specs) | 12 | −10 to 40 |
| [DJI Mavic 4 Pro](https://www.dji.com/mavic-4-pro/specs) | 12 | −10 to 40 |
| [DJI Mavic Air](https://www.dji.com/mavic-air/info#specs) | 8 | 0 to 40 |
| [DJI Mavic Air 2](https://www.dji.com/mavic-air-2/specs) | 8.5 | −10 to 40 |
| [DJI Mavic Mini](https://www.dji.com/support/product/mavic-mini) | 8 | 0 to 40 |
| [DJI Mavic Pro](https://www.dji.com/mavic/info) | 8 | 0 to 40 |
| [DJI Mavic Pro Platinum](https://www.dji.com/support/product/mavic-pro-platinum) | 8 | 0 to 40 |
| [DJI Mini 2](https://www.dji.com/mini-2/specs) | 8.5 | 0 to 40 |
| [DJI Mini 2 SE](https://www.dji.com/mini-2-se/specs) | 10.7 | 0 to 40 |
| [DJI Mini 3](https://www.dji.com/mini-3/specs) | 10.7 | −10 to 40 |
| [DJI Mini 3 Pro](https://www.dji.com/support/product/mini-3-pro) | 10.7 | −10 to 40 |
| [DJI Mini 4 Pro](https://www.dji.com/mini-4-pro/specs) | 10.7 | −10 to 40 |
| [DJI Mini 4K](https://www.dji.com/mini-2-se/specs) | 10.7 | 0 to 40 |
| [DJI Mini 5 Pro](https://www.dji.com/uk/mini-5-pro/specs?set_region=GB&site=brandsite) | 12 | −10 to 40 |
| [DJI Mini SE](https://www.dji.com/mini-se/specs) | 8.5 | 0 to 40 |
| [DJI Neo](https://www.dji.com/neo/specs) | 8 | −10 to 40 |
| [DJI Neo 2](https://www.dji.com/uk/neo-2/specs?set_region=GB&site=brandsite) | 10.7 | −10 to 40 |
| [DJI Phantom 1](https://dl.djicdn.com/downloads/phantom/en/PHANTOM_Quick_Start_Manual_v1.7_en.pdf) | 7.9 | −10 to 50 |
| [DJI Phantom 2](https://dl.djicdn.com/downloads/phantom_2/en/PHANTOM2_User_Manual_v1.2_en.pdf#page=24) | 7.9 | — |
| [DJI Phantom 2 Vision](https://dl.djicdn.com/downloads/phantom-2-vision/en/Phantom_2_Vision_User_Manual_v1.8_en.pdf#page=31) | 7.9 | — |
| [DJI Phantom 2 Vision+](https://dl.djicdn.com/downloads/phantom_2_vision_plus/en/Phantom_2_Vision_Plus_User_Manual_v1.8_en.pdf#page=25) | 7.9 | — |
| [DJI Phantom 3 4K](https://dl.djicdn.com/downloads/phantom_3_4k/en/Phantom_3_Safety_Guidelines_and_Disclaimer_en.pdf#page=4) | 10 | 0 to 40 |
| [DJI Phantom 3 Advanced](https://dl.djicdn.com/downloads/phantom_3/en/Safety_Guidelines_Disclaimer_en_201509.pdf#page=5) | 10 | 0 to 40 |
| [DJI Phantom 3 Professional](https://dl.djicdn.com/downloads/phantom_3/en/Safety_Guidelines_Disclaimer_en_201509.pdf#page=5) | 10 | 0 to 40 |
| [DJI Phantom 3 SE](https://dl.djicdn.com/downloads/phantom_3_se/20170810/Phantom+3+Series+Disclaimer+and+Safety+Guidelines-EN.pdf#page=4) | 10 | 0 to 40 |
| [DJI Phantom 3 Standard](https://www.dji.com/downloads/products/phantom-3-standard) | 10 | 0 to 40 |
| [DJI Phantom 4](https://www.dji.com/support/product/phantom-4) | 10 | 0 to 40 |
| [DJI Phantom 4 Advanced](https://www.dji.com/support/product/phantom-4-adv) | 10 | 0 to 40 |
| [DJI Phantom 4 Pro](https://www.dji.com/support/product/phantom-4-pro) | 10 | 0 to 40 |
| [DJI Phantom 4 Pro V2.0](https://www.dji.com/phantom-4-pro-v2/specs) | 10 | 0 to 40 |
| [DJI Phantom FC40](https://dl.djicdn.com/downloads/phantom_fc40/en/Phantom_FC40_User_Manual_v1.06_en.pdf) | 7.9 | −10 to 50 |
| [DJI Spark](https://dl.djicdn.com/downloads/Spark/20170719/Disclaimer_and_Safety_Guidelines/Spark_Disclaimer_and_Safety_Guidelines_V1.2_EN.pdf#page=3) | 10 | 0 to 40 |

DroneMet uses DJI's published wind rating or flight guidance for wind and
gusts. Where DJI gives a wind-resistance range, DroneMet uses its lower end,
rounding down to one decimal place when converting from km/h. The early
Phantom manuals advise against flying above a moderate breeze or force 4.
Those presets use 7.9 m/s, the upper end of force 4 on the
[Beaufort scale](https://www.weather.gov/media/marine/SeaState.pdf#page=51).
The recommended limits are at most 7 m/s for wind and 9 m/s for gusts, with at
least 2 m/s and 1 m/s of headroom, respectively. The DJI presets use 0–40 °C
as the hard temperature range and 5–38 °C as the recommended range.
A dash in the table marks unavailable manufacturer temperature data.

### Planned flight ceiling

The default planned-flight ceiling is 120 m AGL and the default cloud-base
caution buffer is 100 m. Set the ceiling to 100 m (or your lower applicable
limit) in **Configure**. This field describes the mission envelope; it is not a
claim that a given altitude is legal. EU open-category operations have a
general 120 m maximum, while geographical zones can impose lower limits; see
the [EASA overview](https://www.easa.europa.eu/en/domains/drones-air-mobility/operating-drone/open-category-low-risk-civil-drones).

Wind scoring uses the maximum available model wind at or below the configured
flight ceiling. Open-Meteo exposes 10 m, 80 m, and 120 m; DMI adds 50 m, 100 m,
and 150 m detail. All fetched levels remain visible in entity attributes, even
when a level above the ceiling is excluded from scoring. This is deliberately
more conservative than surface wind alone, but it is still model data rather
than an observation at the exact flight height.

## Data precedence

Each field is merged independently:

1. A specifically configured local sensor.
2. A configured Home Assistant `weather` entity attribute.
3. The selected provider.
4. Unknown.

This means a local wind station can override wind while Open-Meteo still fills
visibility, precipitation probability, and cloud cover. Unknown required data
never produces a green result.

Supported optional local inputs are wind speed, gust speed, current
precipitation/rain, precipitation probability, temperature, visibility, cloud
cover, low-cloud cover, cloud base, outdoor illuminance, and real satellite
count. Common Home Assistant units for speed, temperature, and distance are
converted to m/s, °C, km, and m as appropriate.

The precipitation input must represent **current rain or current precipitation
rate/amount**, not a daily accumulation. A binary sensor is treated as rain when
it is `on`; a numeric sensor is treated as rain when its value is greater than
zero.

## Daylight model

Astral calculates solar elevation from the configured latitude, longitude, and
current UTC time, so season and location are naturally included. If no local
outdoor illuminance sensor is selected, DroneMet estimates lux from solar
elevation and current cloud cover. It distinguishes daylight, civil twilight,
nautical twilight, and darkness, but it remains an approximation: terrain,
buildings, fog, snow cover, and local cloud structure can differ greatly. Use a
real outdoor lux sensor when available.

## Installation

### HACS custom repository (recommended for beta testing)

1. In HACS, open **Integrations → ⋮ → Custom repositories**.
2. Add `https://github.com/PolarRaccoon/ha-dronemet` with category
   **Integration**.
3. Install **DroneMet** and restart Home Assistant.
4. Go to **Settings → Devices & services → Add integration → DroneMet**.

### Manual

Copy `custom_components/drone_met` into the same path under your Home
Assistant configuration directory, restart Home Assistant, and add the
integration from the UI.

Home Assistant 2026.8 or newer is declared for this first public beta because
that is the release line currently covered by the compatibility tests. The
minimum can be lowered later after testing older Core versions.

If you tested an earlier Drone Pilot beta, do not install both domains side by
side. Follow the one-time rename procedure in [`TESTING.md`](TESTING.md).

## Configuration

During setup, choose:

- a label and exact coordinates for the usual launch location;
- a DJI preset or **Custom drone**;
- Open-Meteo, MET Norway with Open-Meteo fallback, DMI HARMONIE with
  Open-Meteo fallback, or local weather inputs only.

Use **Reconfigure** from the DroneMet entry menu to change the aircraft. When
switching to a different DJI preset, leave **Use preset weather limits when
changing drone** on to load its wind, gust, and temperature defaults. Turn it
off to keep your previously saved values. Other limits and sensor settings are
kept either way. To monitor two aircraft separately, add one DroneMet entry per
aircraft and use distinct location labels, such as **Home Lito X1** and
**Home Avata 2**.

Open **Configure** afterward to select local entities, decide whether daylight,
cloud clearance, Kp, or satellite count should affect the overall result, and
edit every limit.
Kp is still fetched from NOAA when it is advisory. The default Kp 5 and 7
boundaries correspond to NOAA geomagnetic-storm levels; see the
[NOAA space-weather scales](https://www.swpc.noaa.gov/noaa-scales-explanation).
The “local only” selection
applies to weather; NOAA remains the independent space-weather source.

## Entities

- `sensor.*_flight_conditions`: `good`, `caution`, `bad`, or unavailable.
- `binary_sensor.*_flight_conditions_problem`: `off` only when all required
  conditions are good; `on` when at least one is caution/bad.
- One condition sensor and one raw-value sensor for each input.
- Raw total-cloud, low-cloud, and cloud-base entities plus a
  disabled-by-default fog-cover entity. Cloud clearance is advisory unless
  explicitly required.
- Satellite entities only when a real satellite-count sensor is configured.
- A disabled-by-default provider update timestamp diagnostic sensor.

Condition attributes include the raw value, source, thresholds, and whether the
condition is required. The overall entity includes every issue and provider
error, making it suitable for a tap-to-investigate dashboard.

Cloud provider data is polled every 15 minutes. Configured local entities are
re-evaluated when their state changes, while solar elevation and estimated
illuminance are recalculated every minute. The overall sensor's `retrieved_at`
attribute records the last completed provider poll.

## Dashboard and automation examples

Entity IDs depend on your location label. Replace the placeholders in
[`examples/dashboard.yaml`](examples/dashboard.yaml) and
[`examples/automation.yaml`](examples/automation.yaml) with your generated
entity IDs.

For a pre-flight automation, require the problem binary sensor to be `off`.
That check naturally fails closed if data is unavailable. Do not automate an
aircraft launch from this integration.

## Troubleshooting

- **Overall result unavailable:** open the overall sensor attributes and inspect
  `issues` and `data_errors`. At least one required input is missing or stale.
- **Local value is ignored:** verify the entity is available and uses a
  supported unit. The raw entity's `source` attribute shows what won.
- **Provider values never refresh:** verify that the manifest version is beta 4
  or newer. The overall sensor's `retrieved_at` attribute should advance about
  every 15 minutes even when the visible rounded values happen to stay equal.
- **Daylight unavailable:** configure cloud cover or an outdoor illuminance
  sensor. With local-only weather and neither input, the estimate intentionally
  remains unknown.
- **No satellite entities:** configure a real numeric satellite-count sensor.
  DroneMet no longer fabricates counts from Kp.
- **Cloud base unavailable:** ordinary Open-Meteo and MET Norway data do not
  provide a dependable cloud-base field here. Select DMI HARMONIE in its
  coverage region or configure a local cloud-base sensor. DroneMet deliberately
  does not synthesize cloud base from temperature and dew point.
- **MET Norway selected but Open-Meteo appears as a source:** Open-Meteo fills
  fields that the compact MET response does not provide at that location.

When reporting a bug, download diagnostics from the integration entry and
attach them to the issue. Coordinates, location name, and local entity IDs are
redacted.

## Provider and safety limitations

- Provider observations and forecasts can be delayed, spatially coarse, or
  wrong for a launch site. Look outside and check the aircraft app.
- The current precipitation probability is a forecast/model field. Actual rain
  detection is stronger when backed by a local rain sensor.
- Visibility is accepted only from a provider or explicit entity; it is never
  guessed from cloud cover or humidity.
- “Low cloud cover” is a broad model-layer percentage, not the height of the
  lowest cloud. Open-Meteo defines its low layer up to 3 km; MET Norway's low
  layer is below 2 km AGL. It is displayed as context and never scored by
  itself.
- Cloud base is a model estimate or local sensor reading at one point. It can
  be missing or wrong and does not describe every part of a route. Requiring
  cloud clearance fails closed when the value is unavailable.
- DMI can encode “no cloud base” as 0 m. DroneMet treats that as clear only when
  low-cloud cover is also exactly 0%; otherwise the clearance remains unknown.
- Kp is a broad planetary geomagnetic index, not a prediction of the drone's
  local GNSS performance.
- A satellite count from another receiver is contextual only and may not match
  the aircraft's sky view, constellations, antenna, or time.
- No airspace or restriction service is included in this beta.

Weather data is requested from [Open-Meteo](https://open-meteo.com/), its
[DMI HARMONIE endpoint](https://open-meteo.com/en/docs/dmi-api), and/or
[MET Norway](https://api.met.no/), depending on configuration. Planetary Kp is
from [NOAA SWPC](https://www.swpc.noaa.gov/).

## Privacy

Open-Meteo (including its DMI model endpoint) and MET Norway receive the
configured coordinates rounded to three decimal places, plus the network
information inherent in an HTTPS request.
NOAA receives no launch coordinates. Selecting local-only weather prevents
coordinate requests to weather providers, although the global Kp request still
goes to NOAA. Local entity IDs stay inside Home Assistant. Downloaded
diagnostics redact the location label, coordinates, and local entity IDs.

## Development

```bash
python -m compileall custom_components tests
python -m unittest discover -s tests -t .
ruff check .
ruff format --check .
```

See [`CONTRIBUTING.md`](CONTRIBUTING.md) before opening a pull request.

## License

MIT. See [`LICENSE`](LICENSE).
