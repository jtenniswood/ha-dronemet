const CARD_TAG = "dronemet-flight-card";
const DOMAIN = "drone_met";

const VERDICTS = {
  good: { title: "Good flight conditions", summary: "Required conditions are within your limits." },
  caution: { title: "Fly with caution", summary: "Review conditions before flying." },
  bad: { title: "Poor flight conditions", summary: "One or more conditions exceed your limits." },
  unknown: { title: "Conditions unknown", summary: "DroneMet needs more data to assess this flight." },
};

const FORECAST_VERDICTS = { good: "Good", caution: "Caution", bad: "Poor", unknown: "Unknown" };

// Weather SVG paths adapted from Home Assistant Frontend's weather renderer
// https://github.com/home-assistant/frontend/blob/20260729.7/src/data/weather.ts
// Copyright Home Assistant Frontend contributors. Apache-2.0, see HA-FRONTEND-LICENSE.md.
// The original paths are grouped here for use in the standalone card.
const WEATHER_ART = {
  sun: `
    <path class="sun" d="m 14.39303,8.4033507 c 0,3.3114723 -2.684145,5.9956173 -5.9956169,5.9956173 -3.3114716,0 -5.9956168,-2.684145 -5.9956168,-5.9956173 0,-3.311471 2.6841452,-5.995617 5.9956168,-5.995617 3.3114719,0 5.9956169,2.684146 5.9956169,5.995617"/>
  `,
  moon: `
    <path class="moon" d="m 13.502891,11.382935 c -1.011285,1.859223 -2.976664,3.121381 -5.2405751,3.121381 -3.289929,0 -5.953329,-2.663833 -5.953329,-5.9537625 0,-2.263911 1.261724,-4.228856 3.120948,-5.240575 -0.452782,0.842738 -0.712753,1.806363 -0.712753,2.832381 0,3.289928 2.663833,5.9533275 5.9533291,5.9533275 1.026017,0 1.989641,-0.259969 2.83238,-0.712752"/>
  `,
  partlyCloudyNight: `
    <path class="moon" d="m14.981 4.2112c0 1.9244-1.56 3.4844-3.484 3.4844-1.9244 0-3.4844-1.56-3.4844-3.4844s1.56-3.484 3.4844-3.484c1.924 0 3.484 1.5596 3.484 3.484"/>
  `,
  partlyCloudyDay: `
    <path class="sun" d="m14.981 4.2112c0 1.9244-1.56 3.4844-3.484 3.4844-1.9244 0-3.4844-1.56-3.4844-3.4844s1.56-3.484 3.4844-3.484c1.924 0 3.484 1.5596 3.484 3.484"/>
  `,
  cloud: `
    <path class="cloud-back" d="m3.8863 5.035c-0.54892 0.16898-1.04 0.46637-1.4372 0.8636-0.63077 0.63041-1.0206 1.4933-1.0206 2.455 0 1.9251 1.5589 3.4682 3.4837 3.4682h6.9688c1.9251 0 3.484-1.5981 3.484-3.5232 0-1.9251-1.5589-3.5232-3.484-3.5232h-1.0834c-0.25294-1.6916-1.6986-2.9083-3.4463-2.9083-1.7995 0-3.2805 1.4153-3.465 3.1679"/>
    <path class="cloud-front" d="m4.1996 7.6995c-0.33902 0.10407-0.64276 0.28787-0.88794 0.5334-0.39017 0.38982-0.63147 0.92322-0.63147 1.5176 0 1.1896 0.96414 2.1431 2.1537 2.1431h4.3071c1.1896 0 2.153-0.98742 2.153-2.1777 0-1.1896-0.96344-2.1777-2.153-2.1777h-0.66992c-0.15593-1.0449-1.0499-1.7974-2.1297-1.7974-1.112 0-2.0274 0.87524-2.1417 1.9586"/>
  `,
  rain: `
    <path class="rain" d="m5.2852 14.734c-0.22401 0.24765-0.57115 0.2988-0.77505 0.11395-0.20391-0.1845-0.18732-0.53481 0.036689-0.78281 0.14817-0.16298 0.59126-0.32914 0.87559-0.42369 0.12453-0.04092 0.22684 0.05186 0.19791 0.17956-0.065617 0.2921-0.18732 0.74965-0.33514 0.91299"/>
    <path class="rain" d="m11.257 14.163c-0.22437 0.24765-0.57115 0.2988-0.77505 0.11395-0.2039-0.1845-0.18768-0.53481 0.03669-0.78281 0.14817-0.16298 0.59126-0.32914 0.8756-0.42369 0.12453-0.04092 0.22684 0.05186 0.19791 0.17956-0.06562 0.2921-0.18732 0.74965-0.33514 0.91299"/>
    <path class="rain" d="m8.432 15.878c-0.15452 0.17039-0.3937 0.20567-0.53446 0.07867-0.14041-0.12735-0.12876-0.36865 0.025753-0.53975 0.10195-0.11218 0.40711-0.22684 0.60325-0.29175 0.085725-0.02858 0.15628 0.03563 0.13652 0.12382-0.045508 0.20108-0.12912 0.51647-0.23107 0.629"/>
    <path class="rain" d="m7.9991 14.118c-0.19226 0.21237-0.49001 0.25612-0.66499 0.09737-0.17462-0.15804-0.16051-0.45861 0.03175-0.67098 0.12665-0.14005 0.50729-0.28293 0.75071-0.36336 0.10689-0.03563 0.19473 0.0441 0.17004 0.15346-0.056092 0.25082-0.16051 0.64347-0.28751 0.78352"/>
  `,
  heavyRain: `
    <path class="rain" d="m10.648 16.448c-0.19226 0.21449-0.49001 0.25894-0.66499 0.09878-0.17498-0.16016-0.16087-0.4639 0.03175-0.67874 0.12665-0.14146 0.50694-0.2854 0.75071-0.36724 0.10689-0.03563 0.19473 0.0448 0.17004 0.15558-0.05645 0.25365-0.16051 0.65017-0.28751 0.79163"/>
    <path class="rain" d="m5.9383 16.658c-0.22437 0.25012-0.5715 0.30162-0.77505 0.11501-0.20391-0.18627-0.18768-0.54046 0.036689-0.79093 0.14817-0.1651 0.59126-0.33267 0.87559-0.42827 0.12418-0.04127 0.22648 0.05221 0.19791 0.18168-0.065617 0.29528-0.18732 0.75741-0.33514 0.92251"/>
  `,
  wind: `
    <path class="cloud-back" d="m 13.59616,15.30968 c 0,0 -0.09137,-0.0071 -0.250472,-0.0187 -0.158045,-0.01235 -0.381353,-0.02893 -0.64382,-0.05715 -0.262466,-0.02716 -0.564444,-0.06385 -0.877358,-0.124531 -0.156986,-0.03034 -0.315383,-0.06844 -0.473781,-0.111478 -0.157691,-0.04551 -0.313266,-0.09842 -0.463902,-0.161219 l -0.267406,-0.0949 c -0.09984,-0.02646 -0.205669,-0.04904 -0.305153,-0.06738 -0.193322,-0.02716 -0.3838218,-0.03316 -0.5640912,-0.02011 -0.3626556,0.02611 -0.6847417,0.119239 -0.94615,0.226483 -0.2617611,0.108656 -0.4642556,0.230364 -0.600075,0.324203 -0.1358195,0.09419 -0.2049639,0.160514 -0.2049639,0.160514 0,0 0.089958,-0.01623 0.24765,-0.04445 0.1559278,-0.02575 0.3764139,-0.06174 0.6367639,-0.08714 0.2596444,-0.02646 0.5591527,-0.0441 0.8678333,-0.02328 0.076905,0.0035 0.1538111,0.01658 0.2321278,0.02293 0.077611,0.01058 0.1534581,0.02893 0.2314221,0.04022 0.07267,0.01834 0.1397,0.03986 0.213078,0.05644 l 0.238125,0.08925 c 0.09207,0.03281 0.183444,0.07055 0.275872,0.09878 0.09243,0.0261 0.185208,0.05327 0.277636,0.07161 0.184856,0.0388 0.367947,0.06174 0.543983,0.0702 0.353131,0.01905 0.678745,-0.01341 0.951442,-0.06456 0.27305,-0.05292 0.494595,-0.123119 0.646642,-0.181681 0.152047,-0.05785 0.234597,-0.104069 0.234597,-0.104069"/>
    <path class="cloud-back" d="m 4.7519154,13.905801 c 0,0 0.091369,-0.0032 0.2511778,-0.0092 0.1580444,-0.0064 0.3820583,-0.01446 0.6455833,-0.03281 0.2631722,-0.01729 0.5662083,-0.04269 0.8812389,-0.09137 0.1576916,-0.02434 0.3175,-0.05609 0.4776611,-0.09384 0.1591027,-0.03951 0.3167944,-0.08643 0.4699,-0.14358 l 0.2702277,-0.08467 c 0.1008945,-0.02222 0.2074334,-0.04127 0.3072695,-0.05574 0.1943805,-0.01976 0.3848805,-0.0187 0.5651499,0.0014 0.3608917,0.03951 0.67945,0.144639 0.936625,0.261761 0.2575278,0.118534 0.4554364,0.247297 0.5873754,0.346781 0.132291,0.09913 0.198966,0.168275 0.198966,0.168275 0,0 -0.08925,-0.01976 -0.245886,-0.05397 C 9.9423347,14.087088 9.7232597,14.042988 9.4639681,14.00736 9.2057347,13.97173 8.9072848,13.94245 8.5978986,13.95162 c -0.077258,7.06e-4 -0.1541638,0.01058 -0.2328333,0.01411 -0.077964,0.0078 -0.1545166,0.02328 -0.2331861,0.03175 -0.073025,0.01588 -0.1404055,0.03422 -0.2141361,0.04798 l -0.2420055,0.08008 c -0.093486,0.02963 -0.1859139,0.06421 -0.2794,0.0889 C 7.3028516,14.23666 7.2093653,14.2603 7.116232,14.27512 6.9303181,14.30722 6.7465209,14.3231 6.5697792,14.32486 6.2166487,14.33046 5.8924459,14.28605 5.6218654,14.224318 5.3505793,14.161565 5.1318571,14.082895 4.9822793,14.01869 4.8327015,13.95519 4.7519154,13.905801 4.7519154,13.905801"/>
  `,
  snow: `
    <path class="snow" d="m 8.4319893,15.348341 c 0,0.257881 -0.209197,0.467079 -0.467078,0.467079 -0.258586,0 -0.46743,-0.209198 -0.46743,-0.467079 0,-0.258233 0.208844,-0.467431 0.46743,-0.467431 0.257881,0 0.467078,0.209198 0.467078,0.467431"/>
    <path class="snow" d="m 11.263878,14.358553 c 0,0.364067 -0.295275,0.659694 -0.659695,0.659694 -0.364419,0 -0.6596937,-0.295627 -0.6596937,-0.659694 0,-0.364419 0.2952747,-0.659694 0.6596937,-0.659694 0.36442,0 0.659695,0.295275 0.659695,0.659694"/>
    <path class="snow" d="m 5.3252173,13.69847 c 0,0.364419 -0.295275,0.660047 -0.659695,0.660047 -0.364067,0 -0.659694,-0.295628 -0.659694,-0.660047 0,-0.364067 0.295627,-0.659694 0.659694,-0.659694 0.36442,0 0.659695,0.295627 0.659695,0.659694"/>
  `,
  lightning: `
    <path class="sun" d="m 9.9252695,10.935875 -1.6483986,2.341014 1.1170184,0.05929 -1.2169864,2.02141 3.0450261,-2.616159 H 9.8864918 L 10.97937,11.294651 10.700323,10.79794 h -0.508706 l -0.2663475,0.137936"/>
  `
};

const WEATHER_LAYERS = {
  "clear-night": ["moon"],
  cloudy: ["cloud"],
  fog: ["cloud"],
  hail: ["cloud", "rain"],
  lightning: ["cloud", "lightning"],
  "lightning-rainy": ["cloud", "rain", "lightning"],
  partlycloudy: ["partlyCloudyDay", "cloud"],
  pouring: ["cloud", "rain", "heavyRain"],
  rainy: ["cloud", "rain"],
  snowy: ["cloud", "snow"],
  "snowy-rainy": ["cloud", "snow"],
  sunny: ["sun"],
  windy: ["cloud", "wind"],
  "windy-variant": ["cloud", "wind"],
};

const SEVERITY = { bad: 0, caution: 1, unknown: 2 };

const SCORE_LABELS = {
  good: "Within limits",
  caution: "Caution",
  bad: "Outside limits",
  unknown: "Unknown",
};

const CONDITIONS = [
  { key: "wind", raw: "wind_speed", label: "Wind", icon: "weather-windy" },
  { key: "gusts", raw: "gust_speed", label: "Gusts", icon: "weather-windy-variant" },
  { key: "precipitation", raw: "precipitation_probability", label: "Rain", icon: "weather-pouring" },
  { key: "temperature", raw: "temperature", label: "Temperature", icon: "thermometer" },
  { key: "visibility", raw: "visibility", label: "Visibility", icon: "eye-outline" },
  { key: "daylight", raw: "illuminance", label: "Daylight", icon: "white-balance-sunny" },
  { key: "cloud_clearance", raw: "cloud_base", label: "Cloud base", icon: "cloud-arrow-down-outline", optional: true },
  { key: "kp_index", condition: "kp", raw: "kp_index", label: "Kp index", icon: "magnet", optional: true },
  { key: "satellites", raw: "satellite_count", label: "Satellites", icon: "satellite-variant", optional: true },
];

const CURRENT = `
  <span class="current-icon"></span>
  <div class="state">
    <strong class="verdict-text" aria-live="polite"></strong>
    <div class="subtitle"></div>
  </div>
  <div class="temperature">
    <span class="temperature-value"></span><span class="temperature-unit"></span>
    <div class="temperature-note"></div>
  </div>
`;

function readingMarkup({ key, label, icon }, detailed) {
  const iconMarkup = `<ha-icon class="reading-icon" icon="mdi:${icon}" aria-hidden="true"></ha-icon>`;
  const labelMarkup = `<span class="reading-label">${label}</span>`;
  return `<li class="reading" data-condition="${key}" hidden>
    ${detailed ? iconMarkup + labelMarkup : labelMarkup + iconMarkup}
    <span class="reading-value"></span>
    <span class="reading-score"></span>
  </li>`;
}

function formatDateTime(hass, options) {
  const format = hass.locale?.time_format;
  return new Intl.DateTimeFormat(hass.locale?.language || hass.language || undefined, {
    hour12: format === "am_pm" || format === "24" ? format === "am_pm" : undefined,
    timeZone: hass.locale?.time_zone === "server" ? hass.config?.time_zone : undefined,
    ...options,
  });
}

function renderWeatherIcon(element, condition, isDaytime, fallback = "weather-cloudy-alert") {
  const state = condition === "sunny" && isDaytime === false ? "clear-night" : condition;
  const signature = JSON.stringify([state, isDaytime, fallback]);
  if (element.dataset.weatherIcon === signature) {
    return;
  }
  element.dataset.weatherIcon = signature;
  if (!Object.hasOwn(WEATHER_LAYERS, state)) {
    const icon = document.createElement("ha-icon");
    icon.setAttribute("icon", "mdi:" + (state === "exceptional" ? "alert-circle-outline" : fallback));
    element.replaceChildren(icon);
    element.setAttribute("aria-hidden", "true");
    element.removeAttribute("role");
    element.removeAttribute("aria-label");
    element.removeAttribute("title");
    return;
  }

  const label = state === "partlycloudy" ? "partly cloudy" : state.replaceAll("-", " ");
  const layers = state === "partlycloudy" && isDaytime === false
    ? ["partlyCloudyNight", "cloud"]
    : WEATHER_LAYERS[state];
  element.innerHTML = `<svg viewBox="0 0 17 17" aria-hidden="true">${layers
    .map((layer) => WEATHER_ART[layer]).join("")}</svg>`;
  element.removeAttribute("aria-hidden");
  element.setAttribute("role", "img");
  element.setAttribute("aria-label", label);
  element.title = label;
}

function readForecast(state) {
  const hourly = state?.attributes.hourly;
  if (!state || ["unknown", "unavailable"].includes(state.state) || !Array.isArray(hourly)) {
    return [];
  }

  const now = Date.now();
  return hourly
    .map((hour) => ({ ...hour, start: Date.parse(hour.start), score: scoreOf(hour.condition) }))
    .filter(({ start }) => start >= now)
    .sort((left, right) => left.start - right.start);
}

function renderForecast(hass, list, forecast, windUnit, detailed = false) {
  const timeFormat = formatDateTime(hass, { hour: "numeric", minute: "2-digit" });
  const dayFormat = formatDateTime(hass, { weekday: "short" });
  const dateFormat = formatDateTime(hass, { dateStyle: "full", timeStyle: "short" });
  const numberFormat = new Intl.NumberFormat(hass.locale?.language || hass.language || undefined, {
    maximumFractionDigits: 1,
  });
  const signature = JSON.stringify([timeFormat.resolvedOptions(), windUnit, forecast]);
  if (list.dataset.forecast === signature) {
    return;
  }
  list.dataset.forecast = signature;
  const showWind = typeof windUnit === "string" && forecast.some((hour) => Number.isFinite(hour.wind_speed));
  const items = forecast.map((hour) => {
    const { start, score } = hour;
    const item = document.createElement("li");
    item.className = "reading";
    item.dataset.score = score;

    const time = document.createElement("time");
    time.className = "reading-label";
    time.dateTime = new Date(start).toISOString();
    const clock = timeFormat.format(start);
    time.textContent = detailed ? dayFormat.format(start) + " " + clock : clock;
    const fullDate = dateFormat.format(start);
    time.setAttribute("aria-label", fullDate);
    item.title = fullDate;
    item.append(time);

    const glyph = document.createElement("span");
    glyph.className = "reading-icon";
    renderWeatherIcon(glyph, hour.weather_condition, hour.is_daytime);
    item.append(glyph);

    if (showWind) {
      const wind = document.createElement("span");
      wind.className = "reading-value wind-speed";
      const speed = Number.isFinite(hour.wind_speed)
        ? numberFormat.format(hour.wind_speed) + " " + windUnit
        : "";
      wind.textContent = speed || "—";
      wind.setAttribute("aria-label", speed ? "Wind " + speed : "Wind unavailable");
      item.append(wind);
    }

    const rating = document.createElement("span");
    rating.className = showWind ? "reading-score" : "reading-value";
    rating.textContent = FORECAST_VERDICTS[score];
    item.append(rating);

    if (detailed && typeof windUnit === "string" && Number.isFinite(hour.gust_speed)) {
      const gusts = document.createElement("span");
      gusts.className = "forecast-detail";
      gusts.textContent = "Gusts " + numberFormat.format(hour.gust_speed) + " " + windUnit;
      item.append(gusts);
    }
    if (detailed && Number.isFinite(hour.precipitation_probability)) {
      const rain = document.createElement("span");
      rain.className = "forecast-detail";
      rain.textContent = "Rain " + numberFormat.format(hour.precipitation_probability) + "%";
      item.append(rain);
    }
    return item;
  });
  list.replaceChildren(...items);
  list.hidden = !items.length;
}

function flightEntities(hass) {
  return Object.values(hass?.entities ?? {}).filter(
    (entity) => entity.platform === DOMAIN
      && entity.translation_key === "flight_conditions"
      && entity.entity_id.startsWith("sensor."),
  );
}

function scoreOf(value) {
  return Object.hasOwn(VERDICTS, value) ? value : "unknown";
}

function formatReading(hass, state) {
  if (!state || state.state === "" || !Number.isFinite(Number(state.state))) {
    return "";
  }
  return hass.formatEntityState(state);
}

function conditionReading(hass, key, condition, raw) {
  const attributes = condition?.attributes ?? {};
  if (key === "precipitation" && attributes.precipitation_active === true) {
    return "Raining";
  }
  if (key === "cloud_clearance" && attributes.clear_sky_inferred === true) {
    return "Clear";
  }
  const reading = formatReading(hass, raw);
  if (key === "precipitation" && attributes.precipitation_active === false && !reading) {
    return "Dry now";
  }
  if (key === "daylight" && attributes.estimated === true && reading) {
    return "≈ " + reading;
  }
  return reading || "—";
}

function readConditions(hass, overall, entityEntries) {
  const issues = overall.attributes.issues ?? {};
  return CONDITIONS.map((definition) => {
    const condition = hass.states[entityEntries.get("condition_" + (definition.condition ?? definition.key))];
    const raw = hass.states[entityEntries.get(definition.raw)];
    return {
      ...definition,
      shown: !definition.optional || Boolean(condition || raw),
      score: scoreOf(condition?.state ?? issues[definition.key]),
      advisory: condition?.attributes.required === false,
      reading: conditionReading(hass, definition.key, condition, raw),
    };
  }).filter((condition) => condition.shown);
}

class DroneMetFlightCard extends HTMLElement {
  static getStubConfig(hass) {
    const [entity] = flightEntities(hass);
    return entity ? { entity: entity.entity_id } : {};
  }

  static getConfigForm() {
    return {
      schema: [
        {
          name: "entity",
          required: true,
          selector: { entity: { filter: { integration: DOMAIN, domain: "sensor", device_class: "enum" } } },
        },
        { name: "name", selector: { text: {} } },
      ],
      computeLabel: (field) => field.name === "entity" ? "Flight conditions sensor" : "Card title",
      computeHelper: (field) => field.name === "entity"
        ? "Choose the overall Flight conditions sensor for your location."
        : undefined,
    };
  }

  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this.shadowRoot.innerHTML = `
      <style>
        :host {
          display: block;
          color: var(--primary-text-color);
        }
        [hidden] { display: none !important; }
        ha-card {
          container-type: inline-size;
          padding: var(--ha-space-4, 16px);
        }
        [data-score="good"] { --flight-color: var(--success-color); }
        [data-score="caution"] { --flight-color: var(--warning-color); }
        [data-score="bad"] { --flight-color: var(--error-color); }
        [data-score="unknown"] { --flight-color: var(--secondary-text-color); }
        .current {
          position: relative;
          display: grid;
          grid-template-columns: var(--flight-icon-size, 52px) minmax(0, 1fr) auto;
          align-items: center;
          column-gap: var(--ha-space-4, 16px);
        }
        .current-icon {
          --mdc-icon-size: var(--flight-icon-size, 52px);
          inline-size: var(--mdc-icon-size);
          block-size: var(--mdc-icon-size);
          color: var(--flight-color);
        }
        .current-icon svg, .forecast .reading-icon svg {
          display: block;
          inline-size: 100%;
          block-size: 100%;
        }
        svg .rain { fill: var(--weather-icon-rain-color, #30b3ff); }
        svg .sun { fill: var(--weather-icon-sun-color, #fdd93c); }
        svg .moon { fill: var(--weather-icon-moon-color, #fcf497); }
        svg .cloud-back { fill: var(--weather-icon-cloud-back-color, #d4d4d4); }
        svg .cloud-front { fill: var(--weather-icon-cloud-front-color, #f9f9f9); }
        svg .snow {
          fill: var(--weather-icon-snow-color, #f9f9f9);
          stroke: var(--weather-icon-snow-stroke-color, #d4d4d4);
          stroke-width: 1;
          paint-order: stroke;
        }
        .verdict-text, .temperature {
          display: block;
          font-size: var(--ha-font-size-3xl, 24px);
          line-height: var(--ha-line-height-condensed, 1.2);
          font-weight: var(--ha-font-weight-normal, 400);
        }
        .verdict-text, .subtitle, .temperature-note { overflow-wrap: anywhere; }
        .subtitle, .temperature-note {
          color: var(--secondary-text-color);
          font-size: var(--ha-font-size-m, 14px);
          line-height: var(--ha-line-height-condensed, 1.2);
        }
        .temperature {
          text-align: end;
          font-variant-numeric: tabular-nums;
        }
        .temperature-value, .temperature-unit { white-space: nowrap; }
        .temperature-unit {
          font-size: var(--ha-font-size-l, 16px);
          vertical-align: top;
        }
        .temperature-note { max-inline-size: 14ch; }
        .summary, .profile {
          color: var(--secondary-text-color);
          font-size: var(--ha-font-size-s, 12px);
          overflow-wrap: anywhere;
        }
        ha-card .summary { margin: var(--ha-space-2, 8px) 0 0; }
        .details {
          position: absolute;
          inset: 0;
          appearance: none;
          border: 0;
          border-radius: var(--ha-card-border-radius, 12px);
          background: transparent;
          cursor: pointer;
        }
        .details:focus-visible {
          outline: 2px solid var(--primary-color);
          outline-offset: var(--ha-space-1, 4px);
        }
        .strip {
          margin: var(--ha-space-4, 16px) 0 0;
          padding: 0;
          list-style: none;
          display: grid;
          grid-auto-columns: minmax(55px, 1fr);
          grid-auto-flow: column;
          gap: var(--ha-space-1, 4px);
          overflow-x: auto;
          overscroll-behavior-inline: contain;
          scrollbar-width: thin;
          text-align: center;
        }
        .strip .reading {
          display: grid;
          grid-template-rows: auto 38px auto;
          align-content: start;
          align-items: center;
          justify-items: center;
          gap: var(--ha-space-1, 4px);
          padding-block: var(--ha-space-1, 4px);
        }
        .strip .reading-label, .reading-score {
          color: var(--secondary-text-color);
          font-size: var(--ha-font-size-s, 12px);
          line-height: var(--ha-line-height-condensed, 1.2);
        }
        .strip .reading-value {
          font-size: var(--ha-font-size-m, 14px);
          font-variant-numeric: tabular-nums;
          line-height: var(--ha-line-height-condensed, 1.2);
        }
        .strip .reading-icon {
          --mdc-icon-size: 28px;
          color: var(--state-icon-color, var(--secondary-text-color));
        }
        .strip [data-score="caution"] .reading-icon,
        .strip [data-score="bad"] .reading-icon,
        .forecast .reading-score { color: var(--flight-color); }
        .forecast .reading-icon {
          --mdc-icon-size: 32px;
          inline-size: var(--mdc-icon-size);
          block-size: var(--mdc-icon-size);
        }
        .forecast-detail {
          color: var(--secondary-text-color);
          font-size: var(--ha-font-size-s, 12px);
        }
        .forecast .wind-speed { overflow-wrap: anywhere; }
        .dialog-content {
          --flight-icon-size: 64px;
          container-type: inline-size;
          padding-block: var(--ha-space-4, 16px);
          min-inline-size: 0;
        }
        .dialog-content .summary { margin: var(--ha-space-2, 8px) 0 0; }
        .profile { margin-block: var(--ha-space-1, 4px) 0; }
        .condition-list {
          display: grid;
          gap: var(--ha-space-2, 8px);
          margin: var(--ha-space-5, 20px) 0 0;
          padding: 0;
          list-style: none;
        }
        .condition-list .reading {
          display: grid;
          grid-template-columns: 24px minmax(0, 1fr) auto;
          align-items: center;
          column-gap: var(--ha-space-4, 16px);
          min-block-size: 26px;
          font-size: var(--ha-font-size-m, 14px);
        }
        .condition-list .reading-icon {
          color: var(--state-icon-color, var(--primary-color));
        }
        .condition-list .reading-value {
          grid-column: 3;
          text-align: end;
          font-variant-numeric: tabular-nums;
        }
        .condition-list .reading-score { grid-column: 2 / -1; }
        .outlook h3 {
          margin: var(--ha-space-5, 20px) 0 0;
          font-size: var(--ha-font-size-l, 16px);
          font-weight: var(--ha-font-weight-normal, 400);
        }
        .outlook .strip {
          grid-auto-columns: max(96px, calc((100% - var(--ha-space-4, 16px)) / 5));
          margin-top: var(--ha-space-2, 8px);
        }
        @container (max-width: 350px) {
          .current {
            --flight-icon-size: 40px;
            column-gap: var(--ha-space-3, 12px);
          }
          .verdict-text, .temperature { font-size: var(--ha-font-size-xl, 20px); }
          .readings .reading-value { font-size: var(--ha-font-size-s, 12px); }
        }
        @container (max-width: 235px) {
          .current {
            --flight-icon-size: 32px;
            column-gap: var(--ha-space-2, 8px);
          }
        }
      </style>
      <ha-card>
        <header class="current">
          ${CURRENT}
          <button class="details" type="button" aria-label="View flight details" aria-haspopup="dialog"></button>
        </header>
        <p class="summary" hidden></p>
        <ul class="strip readings" aria-label="Current flight readings" tabindex="0">
          ${CONDITIONS.filter(({ key, optional }) => key !== "temperature" && !optional)
            .map((definition) => readingMarkup(definition, false)).join("")}
        </ul>
        <ul class="strip forecast" aria-label="Upcoming flight conditions" tabindex="0" hidden></ul>
      </ha-card>
      <ha-dialog width="medium">
        <ha-icon-button class="entity-details" slot="headerActionItems" label="View Home Assistant entity">
          <ha-icon icon="mdi:chart-box-outline" aria-hidden="true"></ha-icon>
        </ha-icon-button>
        <div class="dialog-content">
          <header class="current">${CURRENT}</header>
          <p class="profile"></p>
          <p class="summary"></p>
          <ul class="condition-list" aria-label="Current flight conditions">
            ${CONDITIONS.map((definition) => readingMarkup(definition, true)).join("")}
          </ul>
          <section class="outlook" hidden>
            <h3>Hourly flight outlook</h3>
            <ul class="strip forecast" aria-label="Hourly flight outlook" tabindex="0"></ul>
          </section>
        </div>
      </ha-dialog>`;

    const root = this.shadowRoot;
    const dialog = root.querySelector("ha-dialog");
    const trigger = root.querySelector(".details");
    trigger.addEventListener("click", () => {
      this._render();
      dialog.open = true;
    });
    dialog.addEventListener("closed", () => {
      dialog.open = false;
      trigger.focus();
    });
    root.querySelector(".entity-details").addEventListener("click", () => {
      dialog.addEventListener("closed", () => {
        this.dispatchEvent(new CustomEvent("hass-more-info", {
          detail: { entityId: this._config.entity },
          bubbles: true,
          composed: true,
        }));
      }, { once: true });
      dialog.open = false;
    });
  }

  setConfig(config) {
    if (typeof config.entity !== "string" || !config.entity.startsWith("sensor.")) {
      throw new Error("Choose a DroneMet Flight conditions sensor.");
    }
    this._config = config;
    this._render();
  }

  set hass(hass) {
    const previous = this._hass;
    this._hass = hass;
    if (!previous || previous.entities !== hass.entities || previous.devices !== hass.devices
        || previous.connected !== hass.connected || previous.locale !== hass.locale
        || previous.config?.time_zone !== hass.config?.time_zone
        || this._observedEntities?.some((id) => previous.states[id] !== hass.states[id])) {
      this._render();
    }
  }

  getCardSize() {
    return 4;
  }

  getGridOptions() {
    return { columns: 12, rows: "auto", min_columns: 6 };
  }

  _render() {
    if (!this._config || !this._hass) {
      return;
    }
    const hass = this._hass;
    const entityId = this._config.entity;
    const registryEntry = hass.entities?.[entityId];
    const isFlightSensor = registryEntry?.platform === DOMAIN
      && registryEntry.translation_key === "flight_conditions";
    const device = isFlightSensor ? hass.devices?.[registryEntry.device_id] : undefined;
    const overall = isFlightSensor ? hass.states[entityId] : undefined;
    const connected = hass.connected !== false;
    const current = overall && connected && overall.state !== "unavailable";
    const score = current ? scoreOf(overall.state) : "unknown";
    const deviceEntities = new Map();
    if (current && registryEntry.device_id) {
      for (const entity of Object.values(hass.entities)) {
        if (entity.platform === DOMAIN && entity.device_id === registryEntry.device_id) {
          deviceEntities.set(entity.translation_key, entity.entity_id);
        }
      }
    }
    this._observedEntities = [entityId, ...deviceEntities.values()];
    const conditions = current ? readConditions(hass, overall, deviceEntities) : [];
    const limiting = conditions.filter(({ advisory, score }) => !advisory && score !== "good")
      .sort((left, right) => SEVERITY[left.score] - SEVERITY[right.score]);
    let summary = VERDICTS[score].summary;
    if (!connected) {
      summary = "Waiting for Home Assistant to reconnect.";
    } else if (!overall) {
      summary = "Choose an available DroneMet Flight conditions sensor in the card settings.";
    } else if (!current) {
      summary = "The DroneMet sensor is unavailable.";
    } else if (score !== "good" && limiting.length) {
      summary = limiting.slice(0, 2)
        .map(({ label, score }) => label + " · " + SCORE_LABELS[score].toLowerCase())
        .join("  /  ");
    }

    const root = this.shadowRoot;
    const name = this._config.name || device?.name_by_user
      || device?.name?.replace(/^DroneMet — /, "") || "DroneMet";
    const profile = device?.model?.replace(/^Flight conditions for /, "") ?? "";
    const card = root.querySelector("ha-card");
    const dialog = root.querySelector("ha-dialog");
    const content = root.querySelector(".dialog-content");
    const trigger = root.querySelector(".details");
    trigger.hidden = !overall;
    dialog.headerTitle = name;
    root.querySelector(".entity-details").hidden = !overall;

    const temperatureSensor = hass.states[deviceEntities.get("temperature")];
    const temperature = formatReading(hass, temperatureSensor);
    const parts = temperature ? hass.formatEntityStateToParts(temperatureSensor) : [];
    const unitIndex = parts.findIndex(({ type }) => type === "unit");
    const temperatureValue = unitIndex < 0
      ? temperature
      : parts.slice(0, unitIndex).map(({ value }) => value).join("");
    const temperatureUnit = unitIndex < 0
      ? ""
      : parts.slice(unitIndex).map(({ value }) => value).join("");
    const leadingIssue = score !== "good" ? limiting[0] : undefined;
    const weatherCondition = current ? overall.attributes.weather_condition : undefined;
    const elevation = Number(hass.states[deviceEntities.get("solar_elevation")]?.state);
    const fallbackIcon = ["wind", "gusts", "precipitation"].includes(leadingIssue?.key)
      ? leadingIssue.icon
      : "weather-cloudy-alert";
    for (const surface of [card, content]) {
      const hero = surface.querySelector(".current");
      hero.dataset.score = score;
      renderWeatherIcon(hero.querySelector(".current-icon"), weatherCondition, !(elevation < 0), fallbackIcon);
      const verdict = hero.querySelector(".verdict-text");
      if (verdict.textContent !== VERDICTS[score].title) {
        verdict.textContent = VERDICTS[score].title;
      }
      hero.querySelector(".temperature").hidden = !temperature;
      hero.querySelector(".temperature-value").textContent = temperatureValue;
      hero.querySelector(".temperature-unit").textContent = temperatureUnit;
    }

    card.querySelector(".subtitle").textContent = name;
    const advisory = conditions.find(({ advisory, score }) =>
      advisory && (score === "caution" || score === "bad"));
    card.querySelector(".temperature-note").textContent = leadingIssue?.label
      ?? (advisory ? advisory.label + " advisory" : "");
    card.querySelector(".summary").textContent = summary;
    card.querySelector(".summary").hidden = Boolean(temperature && leadingIssue) || score === "good";

    const stamp = Date.parse(current ? overall.attributes.retrieved_at : "");
    content.querySelector(".subtitle").textContent = Number.isFinite(stamp)
      ? "Updated " + formatDateTime(hass, {
        month: "short", day: "numeric", hour: "numeric", minute: "2-digit",
      }).format(stamp)
      : "";
    content.querySelector(".profile").textContent = profile;
    content.querySelector(".profile").hidden = !profile;
    content.querySelector(".summary").textContent = summary;

    const byKey = new Map(conditions.map((condition) => [condition.key, condition]));
    for (const tile of root.querySelectorAll("[data-condition]")) {
      const condition = byKey.get(tile.dataset.condition);
      tile.hidden = !condition;
      if (condition) {
        tile.dataset.score = condition.score;
        tile.querySelector(".reading-value").textContent = condition.reading;
        const label = SCORE_LABELS[condition.score];
        const status = tile.querySelector(".reading-score");
        status.textContent = condition.advisory
          ? (condition.score === "good" ? "Advisory" : "Advisory · " + label)
          : label;
        status.hidden = condition.score === "good" && !condition.advisory;
      }
    }

    const forecastState = current ? hass.states[deviceEntities.get("flight_forecast")] : undefined;
    const forecast = readForecast(forecastState);
    const windUnit = forecastState?.attributes.wind_speed_unit;
    card.querySelector(".readings").hidden = !conditions.length || !!forecast.length;
    content.querySelector(".condition-list").hidden = !conditions.length;
    content.querySelector(".outlook").hidden = !forecast.length;
    renderForecast(hass, card.querySelector(".forecast"), forecast.slice(0, 5), windUnit);
    renderForecast(hass, content.querySelector(".forecast"), forecast, windUnit, true);
  }
}

if (!customElements.get(CARD_TAG)) {
  customElements.define(CARD_TAG, DroneMetFlightCard);
  window.customCards ??= [];
  window.customCards.push({
    type: CARD_TAG,
    name: "DroneMet Flight Conditions",
    description: "Current flight conditions and weather for a DroneMet location.",
  });
}
