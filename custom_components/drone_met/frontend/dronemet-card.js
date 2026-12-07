const CARD_TAG = "dronemet-flight-card";
const DOMAIN = "drone_met";

const VERDICTS = {
  good: { title: "Good flight conditions", summary: "Required conditions are within your limits." },
  caution: { title: "Fly with caution", summary: "Review conditions before flying." },
  bad: { title: "Poor flight conditions", summary: "One or more conditions exceed your limits." },
  unknown: { title: "Conditions unknown", summary: "DroneMet needs more data to assess this flight." },
};

const FORECAST_VERDICTS = {
  good: { label: "Good", icon: "check-circle-outline" },
  caution: { label: "Caution", icon: "alert-outline" },
  bad: { label: "Poor", icon: "close-circle-outline" },
  unknown: { label: "Unknown", icon: "help-circle-outline" },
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
  <ha-icon class="current-icon" aria-hidden="true"></ha-icon>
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

function readForecast(state) {
  const hourly = state?.attributes.hourly;
  if (!state || ["unknown", "unavailable"].includes(state.state) || !Array.isArray(hourly)) {
    return [];
  }

  const now = Date.now();
  return hourly
    .map(({ start, condition }) => ({ start: Date.parse(start), score: scoreOf(condition) }))
    .filter(({ start }) => start >= now)
    .sort((left, right) => left.start - right.start);
}

function renderForecast(hass, list, forecast, showDay = false) {
  const timeFormat = formatDateTime(hass, { hour: "numeric", minute: "2-digit" });
  const dayFormat = formatDateTime(hass, { weekday: "short" });
  const dateFormat = formatDateTime(hass, { dateStyle: "full", timeStyle: "short" });
  const signature = JSON.stringify([timeFormat.resolvedOptions(), forecast]);
  if (list.dataset.forecast === signature) {
    return;
  }
  list.dataset.forecast = signature;
  const items = forecast.map(({ start, score }) => {
    const { label, icon } = FORECAST_VERDICTS[score];
    const item = document.createElement("li");
    item.className = "reading";
    item.dataset.score = score;

    const time = document.createElement("time");
    time.className = "reading-label";
    time.dateTime = new Date(start).toISOString();
    const clock = timeFormat.format(start);
    time.textContent = showDay ? dayFormat.format(start) + " " + clock : clock;
    const fullDate = dateFormat.format(start);
    time.setAttribute("aria-label", fullDate);
    item.title = fullDate;

    const glyph = document.createElement("ha-icon");
    glyph.className = "reading-icon";
    glyph.setAttribute("icon", "mdi:" + icon);
    glyph.setAttribute("aria-hidden", "true");

    const value = document.createElement("span");
    value.className = "reading-value";
    value.textContent = label;

    item.append(time, glyph, value);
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
          color: var(--flight-color);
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
        .strip.forecast .reading-icon { color: var(--flight-color); }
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
          grid-auto-columns: minmax(82px, 1fr);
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
    const icon = leadingIssue?.icon ?? (score === "unknown" ? "help-circle-outline" : "quadcopter");
    for (const surface of [card, content]) {
      const hero = surface.querySelector(".current");
      hero.dataset.score = score;
      hero.querySelector(".current-icon").setAttribute("icon", "mdi:" + icon);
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

    const forecast = current ? readForecast(hass.states[deviceEntities.get("flight_forecast")]) : [];
    card.querySelector(".readings").hidden = !conditions.length || !!forecast.length;
    content.querySelector(".condition-list").hidden = !conditions.length;
    content.querySelector(".outlook").hidden = !forecast.length;
    renderForecast(hass, card.querySelector(".forecast"), forecast.slice(0, 5));
    renderForecast(hass, content.querySelector(".forecast"), forecast, true);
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
