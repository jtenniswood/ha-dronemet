# Beta test plan

Test this beta in Home Assistant before tagging a public release. The primary
test target is Home Assistant OS 18.2, Core 2026.8.3, Supervisor 2026.08.0, and
Frontend 20260729.7. Do not rely on
it as the only pre-flight check during testing.

## Install the DroneMet rename build

Home Assistant config entries cannot migrate between integration domains.
Beta 6 therefore requires one clean reinstall from `drone_pilot` to
`drone_met`. Your old dashboard YAML can be kept as a reference, but the new
entities will have new registry identities.

1. Create a Home Assistant backup.
2. Record the current Drone Pilot provider, local entities, required-condition
   switches, custom limits, location, and dashboard entity IDs.
3. Remove the **Drone Pilot** entry under **Settings → Devices & services**.
4. Delete `custom_components/drone_pilot`, then copy this repository's
   `custom_components/drone_met` directory into `custom_components`.
5. Restart Home Assistant; do not only reload YAML.
6. Add **DroneMet**, restore the recorded configuration, and check
   **Settings → System → Logs** for `drone_met`.
7. Replace old dashboard and automation entity IDs with the newly created
   DroneMet entity IDs. For a location named Home they will normally begin
   with `sensor.dronemet_home_` and `binary_sensor.dronemet_home_`.

Do not delete the old entry before recording its options: changing the domain
necessarily creates a fresh config entry. Satellite entities are created only
when a real local satellite-count sensor is configured.

## Acceptance matrix

Record the raw value, condition, overall result, problem binary sensor, and
source attribute for each case.

| Test | Expected result |
|---|---|
| Open Add integration and the configured integration entry | Bundled DroneMet icon appears instead of the generic placeholder |
| Normal dry conditions, all required inputs known and inside good limits | Overall `good`; problem sensor `off` |
| Leave the integration running for 20 minutes | Overall `retrieved_at` advances without reloading; provider data is polled again |
| Required input unavailable with no fallback | Overall unavailable; problem sensor unavailable, never green |
| Wind exactly 7.0 m/s | Wind `good` with default Mini 4 Pro limits |
| Wind just above 7.0 m/s | Wind and overall `caution`; problem sensor `on` |
| Wind above 10.7 m/s | Wind and overall `bad`; problem sensor `on` |
| Current rain binary sensor changes to `on` | Precipitation `bad` immediately, without waiting for cloud refresh |
| Rain sensor is `off`, provider probability is 10–30% | Precipitation `caution` |
| Cloud weather provider is configured | Forecast sensor counts good hours and exposes up to 72 upcoming scores in hourly attributes |
| Forecast provider is unavailable or missing fields | Current conditions still use available inputs, and missing required forecast values cannot score good |
| An hourly Home Assistant weather entity and a cloud provider are configured | The entity supplies its forecast values and the provider fills gaps |
| Local-only mode is configured with an hourly Home Assistant weather entity | Forecast values come from the selected entity |
| Local-only mode is configured without a weather entity | Current conditions continue working without a forecast sensor |
| Local wind sensor is selected and available | Wind source is the local entity; provider fills unrelated fields |
| Local wind sensor becomes unavailable | Wind falls back to weather entity/provider, or becomes unknown |
| Outdoor lux sensor is selected | Daylight attribute `estimated: false` |
| No lux sensor, cloud cover available | Daylight updates each minute and reports `estimated: true` |
| Kp reaches 5 while Kp is advisory | Kp `caution`; otherwise-good overall remains `good` |
| Enable “Make Kp part of overall result” at Kp 5 | Overall becomes `caution` |
| No real satellite sensor configured | No current satellite entities are created |
| Meshtastic/other numeric satellite sensor configured | Satellite raw and condition entities appear |
| Open-Meteo selected | Low-cloud cover is populated; cloud base may remain unavailable and advisory |
| DMI HARMONIE selected inside its coverage | Low-cloud and cloud-base sources report DMI HARMONIE when the model supplies them |
| Cloud base equals configured flight ceiling | Cloud clearance is `bad` |
| Cloud base is above ceiling but inside the caution buffer | Cloud clearance is `caution` |
| Cloud base is above ceiling plus buffer | Cloud clearance is `good` |
| Cloud cover/low-cloud cover is 100% but cloud base is high | Percentage alone does not make cloud clearance bad |
| Require cloud clearance while cloud base is unavailable | Overall and problem sensor are unavailable, never green |
| Local cloud-base sensor is selected with ft or km units | Raw cloud base is converted to metres and overrides provider data |
| Provider temporarily unavailable, local inputs cover only some fields | Covered fields remain local; uncovered required fields become unavailable |

## Twilight checks

Test around local sunset if practical:

- Solar elevation should match the configured flight coordinates, not
  necessarily Home Assistant's home coordinates.
- Estimated lux should decline continuously through sunset; it must not jump
  back to a daytime value after the sun goes below the horizon.
- Increasing cloud cover should lower estimated lux at the same solar
  elevation.
- Compare the estimate with outdoor perception. Note terrain, fog, snow, and
  obstructions that the model cannot see.

## Provider checks

For Open-Meteo, confirm that wind attributes include `wind_by_height_ms` and
that the scored value is the maximum available current wind at or below the
configured flight ceiling. Levels above the ceiling should remain in the
attribute but not affect the score. For MET Norway, seeing Open-Meteo as the
source of visibility or precipitation is expected because those fields are
merged per field.

For DMI HARMONIE, confirm that a covered location exposes a model cloud base,
low-cloud cover, near-surface fog when available, and wind levels at 10, 50,
100, and 150 m. DMI's coverage and individual model fields may be unavailable;
the source attributes should clearly show any Open-Meteo fallback.

## Before public release

- Complete the matrix on the Home Assistant version named in `hacs.json` and
  on the current stable version.
- Run the GitHub validation workflow successfully.
- Confirm the repository owner, links, code owner, and MIT copyright name.
- Add screenshots using fresh-install entity names.
- Create a GitHub prerelease for `0.2.0-beta.7` and test installation through
  HACS as a custom repository.
- Resolve every warning in Home Assistant logs before promoting a stable tag.

When reporting results, include the Home Assistant version, provider, local
entity IDs and units, relevant condition attributes, and redacted diagnostics.
