const CARD_TAG = "dronemet-flight-card";
const DOMAIN = "drone_met";

const VERDICTS = {
  good: { title: "Good flight conditions", summary: "Required conditions are within your limits." },
  caution: { title: "Fly with caution", summary: "Review conditions before flying." },
  bad: { title: "Poor flight conditions", summary: "One or more conditions exceed your limits." },
  unknown: { title: "Conditions unknown", summary: "DroneMet needs more data to assess this flight." },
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
          --current-icon-size: 48px;
          --current-gap: var(--ha-space-4, 16px);
          --flight-color: var(--secondary-text-color);
        }
        ha-card[data-score="good"] {
          --flight-color: var(--success-color, #25874c);
        }
        ha-card[data-score="caution"], .reading[data-score="caution"] {
          --flight-color: var(--warning-color, #a65d07);
        }
        ha-card[data-score="bad"], .reading[data-score="bad"] {
          --flight-color: var(--error-color, #c23a33);
        }
        header {
          position: relative;
          display: grid;
          grid-template-columns: var(--current-icon-size) minmax(0, 1fr) auto;
          align-items: start;
          column-gap: var(--current-gap);
        }
        .current-icon {
          align-self: center;
          --mdc-icon-size: var(--current-icon-size);
          color: var(--flight-color);
        }
        .verdict-text {
          display: block;
          font-size: clamp(18px, 4.8cqi, var(--ha-font-size-3xl, 24px));
          line-height: var(--ha-line-height-condensed, 1.2);
          font-weight: var(--ha-font-weight-normal, 400);
          overflow-wrap: anywhere;
        }
        h2, .profile {
          margin: 0;
          color: var(--secondary-text-color);
          line-height: var(--ha-line-height-condensed, 1.2);
          overflow-wrap: anywhere;
        }
        h2 {
          margin-top: 2px;
          font-size: var(--ha-font-size-m, 14px);
          font-weight: var(--ha-font-weight-normal, 400);
        }
        .profile {
          margin-top: 2px;
          font-size: var(--ha-font-size-s, 12px);
        }
        .temperature {
          font-size: clamp(22px, 6.3cqi, var(--ha-font-size-3xl, 24px));
          line-height: var(--ha-line-height-condensed, 1.2);
          font-variant-numeric: tabular-nums;
          white-space: nowrap;
        }
        .temperature-unit {
          font-size: var(--ha-font-size-l, 16px);
          vertical-align: top;
        }
        .summary {
          grid-column: 2 / -1;
          margin: var(--ha-space-1, 4px) 0 0;
          color: var(--secondary-text-color);
          font-size: var(--ha-font-size-s, 12px);
          line-height: 1.35;
          overflow-wrap: anywhere;
        }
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
          outline-offset: 4px;
        }
        .readings {
          margin: var(--ha-space-4, 16px) 0 0;
          padding: 0;
          list-style: none;
          display: grid;
          grid-template-columns: repeat(6, minmax(0, 1fr));
          gap: var(--ha-space-3, 12px) var(--ha-space-2, 8px);
          text-align: center;
        }
        .reading {
          display: grid;
          justify-items: center;
          align-content: start;
          gap: var(--ha-space-1, 4px);
          min-width: 0;
          --flight-color: var(--secondary-text-color);
          overflow-wrap: anywhere;
        }
        .reading-label, .reading-score {
          color: var(--secondary-text-color);
          font-size: var(--ha-font-size-s, 12px);
          line-height: 1.2;
        }
        .reading-icon {
          --mdc-icon-size: 30px;
          color: var(--secondary-text-color);
        }
        .reading[data-score="caution"] .reading-icon,
        .reading[data-score="bad"] .reading-icon { color: var(--flight-color); }
        .reading-value {
          font-size: var(--ha-font-size-m, 14px);
          font-variant-numeric: tabular-nums;
          line-height: 1.2;
        }
        footer {
          margin-top: var(--ha-space-3, 12px);
          color: var(--secondary-text-color);
          font-size: var(--ha-font-size-s, 12px);
          text-align: end;
        }
        @container (max-width: 440px) {
          .readings { grid-template-columns: repeat(3, minmax(0, 1fr)); }
        }
        @container (max-width: 355px) {
          header { --current-icon-size: 44px; --current-gap: var(--ha-space-3, 12px); }
          .reading-icon { --mdc-icon-size: 26px; }
        }
        @container (max-width: 235px) {
          header { --current-icon-size: 36px; --current-gap: var(--ha-space-2, 8px); }
          .temperature { font-size: var(--ha-font-size-xl, 20px); }
          .summary { grid-column: 1 / -1; }
          .readings { grid-template-columns: repeat(2, minmax(0, 1fr)); }
        }
      </style>
      <ha-card>
        <header>
          <ha-icon class="current-icon" icon="mdi:quadcopter" aria-hidden="true"></ha-icon>
          <div>
            <strong class="verdict-text" aria-live="polite"></strong>
            <h2></h2>
            <p class="profile"></p>
          </div>
          <div class="temperature">
            <span class="temperature-value"></span><span class="temperature-unit"></span>
          </div>
          <p class="summary"></p>
          <button class="details" type="button" aria-label="View details" title="View flight conditions details"></button>
        </header>
        <ul class="readings" aria-label="Flight readings">
          ${CONDITIONS.filter(({ key }) => key !== "temperature").map(({ key, label, icon }) => `
            <li class="reading" data-condition="${key}" hidden>
              <span class="reading-label">${label}</span>
              <ha-icon class="reading-icon" icon="mdi:${icon}" aria-hidden="true"></ha-icon>
              <span class="reading-value"></span>
              <span class="reading-score"></span>
            </li>`).join("")}
        </ul>
        <footer><time class="updated"></time></footer>
      </ha-card>`;
    this.shadowRoot.querySelector("button").addEventListener("click", () => {
      this.dispatchEvent(new CustomEvent("hass-more-info", {
        detail: { entityId: this._config.entity },
        bubbles: true,
        composed: true,
      }));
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
    root.querySelector("ha-card").dataset.score = score;
    root.querySelector("h2").textContent =
      this._config.name || device?.name_by_user || device?.name || "Drone flight conditions";
    const profile = root.querySelector(".profile");
    profile.textContent = device?.model?.replace(/^Flight conditions for /, "") ?? "";
    profile.hidden = !profile.textContent;
    const verdict = root.querySelector(".verdict-text");
    if (verdict.textContent !== VERDICTS[score].title) {
      verdict.textContent = VERDICTS[score].title;
    }
    const temperatureSensor = hass.states[deviceEntities.get("temperature")];
    const temperature = formatReading(hass, temperatureSensor);
    const parts = temperature ? hass.formatEntityStateToParts(temperatureSensor) : [];
    const unitIndex = parts.findIndex(({ type }) => type === "unit");
    root.querySelector(".temperature").hidden = !temperature;
    root.querySelector(".temperature-value").textContent = unitIndex < 0
      ? temperature
      : parts.slice(0, unitIndex).map(({ value }) => value).join("");
    root.querySelector(".temperature-unit").textContent = unitIndex < 0
      ? ""
      : parts.slice(unitIndex).map(({ value }) => value).join("");
    root.querySelector(".summary").textContent = summary;
    root.querySelector(".readings").hidden = !conditions.length;
    const byKey = new Map(conditions.map((condition) => [condition.key, condition]));
    for (const tile of root.querySelectorAll(".reading")) {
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

    const timestamp = Date.parse(current ? overall.attributes.retrieved_at : "");
    const updated = root.querySelector(".updated");
    updated.textContent = Number.isNaN(timestamp) ? "" : "Data refreshed " + new Intl.DateTimeFormat(
      hass.locale?.language || hass.language || undefined,
      {
        month: "short",
        day: "numeric",
        hour: "numeric",
        minute: "2-digit",
        timeZone: hass.locale?.time_zone === "server" ? hass.config?.time_zone : undefined,
      },
    ).format(timestamp);
    updated.dateTime = Number.isNaN(timestamp) ? "" : new Date(timestamp).toISOString();
    root.querySelector("footer").hidden = !updated.textContent;
    root.querySelector("button").hidden = !overall;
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
