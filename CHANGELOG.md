# Changelog

## Unreleased

- Add DJI camera drone presets for current and discontinued models, including
  the Lito X1, Avata 2, Spark, and Phantom lineup. Convert published early
  Phantom wind guidance from the Beaufort scale.
- When changing to a different preset, apply its wind, gust, and temperature
  limits by default. The reconfigure form can keep previously saved limits.

## 0.2.0-beta.7

- Add raw low-cloud-cover and cloud-base entities plus an optional fog-cover
  entity without treating cloud percentage alone as unsafe.
- Add a cloud-clearance condition scored against a configurable planned flight
  ceiling and caution buffer. It is advisory by default and fails closed when
  made required without a usable cloud-base value.
- Add optional local low-cloud and cloud-base sensors with unit conversion.
- Add DMI HARMONIE via Open-Meteo, with the general Open-Meteo model as a
  per-field fallback, for regional cloud-base/fog and wind-at-height data.
- Add Open-Meteo low-level cloud cover and MET Norway low-cloud/fog fields.
- Score only wind model levels at or below the configured flight ceiling while
  retaining higher levels as contextual attributes.
- Normalize DMI's `0 m` no-cloud-base sentinel and treat confirmed 0% low cloud
  as clear instead of falsely reporting a ground-level cloud.
- Extend dashboard examples, documentation, and boundary/provider tests.

## 0.2.0-beta.6

- Rename the project, integration, repository, and domain from Drone Pilot
  (`drone_pilot`) to DroneMet (`drone_met`) before public release.
- Reset the new domain's config-entry version and remove migration code that
  cannot cross a Home Assistant integration-domain change.
- Update documentation, examples, tests, provider identification, and brand
  source naming for DroneMet.
- Document the one-time remove/reinstall procedure for earlier beta testers.
- Declare Home Assistant 2026.8 as the tested minimum for the initial public
  beta instead of claiming unverified compatibility with older Core versions.

## 0.2.0-beta.5

- Add bundled 256px and 512px brand icons for Home Assistant 2026.3 or newer
  and HACS publication.
- Add a dependency-free validation test for brand asset names and dimensions.

## 0.2.0-beta.4

- Fix provider values remaining frozen after startup. Minute-level local and
  twilight recalculation no longer resets the coordinator's 15-minute cloud
  polling interval.
- Add a regression test ensuring derived updates notify entities without
  postponing provider refreshes.

## 0.2.0-beta.3

- Fix the config flow on Home Assistant 2026.8.3. Coordinate fields now use
  the supported unrestricted number step instead of the rejected `0.0001`
  selector step, while retaining arbitrary latitude and longitude precision.
- Add a regression test that renders and serializes all form schemas with the
  real Home Assistant selector implementation.

## 0.2.0-beta.2

- Remove the incompatible `astral==3.2` custom requirement. Home Assistant
  2026.8 already bundles and pins Astral 2.2, which provides the APIs used by
  the integration. Declaring a conflicting version prevented integration setup
  and the config flow from loading on Home Assistant OS.

## 0.2.0-beta.1

- Rename the verdict to Flight conditions and fix binary-sensor semantics.
- Add editable DJI Mini 4 Pro and custom-drone limits.
- Prefer local Home Assistant inputs with provider fallback per field.
- Detect actual precipitation and remove synthetic visibility/satellite data.
- Add weather-aware, location-specific twilight illuminance.
- Make Kp and real satellite count advisory by default.
- Add shared/concurrent HTTP access, provenance, diagnostics, translations,
  tests, examples, HACS metadata, and release documentation.

## 0.1.0

- Personal prototype.
