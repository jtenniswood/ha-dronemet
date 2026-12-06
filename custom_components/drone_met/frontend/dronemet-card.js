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
          color: var(--primary-text-color, #20252b);
        }
        [hidden] { display: none !important; }
        ha-card {
          container-type: inline-size;
          overflow: hidden;
          --flight-color: var(--secondary-text-color, #54616c);
        }
        ha-card[data-score="good"] { --flight-color: var(--success-color, #25874c); }
        ha-card[data-score="caution"] { --flight-color: var(--warning-color, #a65d07); }
        ha-card[data-score="bad"] { --flight-color: var(--error-color, #c23a33); }
        header {
          padding: 17px 17px 15px;
          background: linear-gradient(125deg, color-mix(in srgb, var(--flight-color) 13%, transparent), transparent 90%);
        }
        h2 {
          margin: 0;
          font-size: 15px;
          font-weight: 600;
          overflow-wrap: anywhere;
        }
        .profile, .summary, footer {
          color: var(--secondary-text-color, #54616c);
        }
        .profile {
          margin: 3px 0 0;
          font-size: 12px;
          overflow-wrap: anywhere;
        }
        .current {
          display: flex;
          align-items: center;
          justify-content: space-between;
          gap: 12px;
          margin-top: 14px;
        }
        .verdict {
          display: flex;
          align-items: center;
          gap: 12px;
          min-width: 0;
        }
        .drone {
          display: grid;
          place-items: center;
          width: 56px;
          height: 56px;
          flex: 0 0 56px;
          border-radius: 50%;
          background: color-mix(in srgb, var(--flight-color) 15%, transparent);
          color: var(--flight-color);
        }
        .drone ha-icon { --mdc-icon-size: 32px; }
        .verdict-text {
          font-size: clamp(18px, 5cqi, 25px);
          line-height: 1.15;
          font-weight: 650;
          overflow-wrap: anywhere;
        }
        .temperature {
          font-size: clamp(18px, 6cqi, 28px);
          line-height: 1.12;
          font-weight: 350;
          font-variant-numeric: tabular-nums;
          flex-shrink: 0;
        }
        .summary {
          margin: 10px 0 0;
          font-size: 13px;
          line-height: 1.45;
          overflow-wrap: anywhere;
        }
        .readings {
          margin: 0;
          padding: 12px 16px;
          list-style: none;
          border-top: 1px solid var(--divider-color, #e3e7eb);
          display: grid;
          grid-template-columns: repeat(3, minmax(0, 1fr));
          gap: 14px 8px;
        }
        @container (max-width: 330px) {
          .readings { grid-template-columns: repeat(2, minmax(0, 1fr)); }
          .drone { width: 44px; height: 44px; flex-basis: 44px; }
        }
        .reading { min-width: 0; }
        .reading-label, .reading-score {
          display: flex;
          align-items: center;
          gap: 5px;
          font-size: 12px;
          line-height: 1.3;
          color: var(--secondary-text-color, #54616c);
        }
        .reading-label ha-icon { --mdc-icon-size: 16px; }
        .reading-value {
          display: block;
          margin-top: 3px;
          font-size: 15px;
          font-weight: 600;
          line-height: 1.25;
          font-variant-numeric: tabular-nums;
          overflow-wrap: anywhere;
        }
        .reading-score { margin-top: 3px; }
        .reading-score::before {
          content: "";
          flex: 0 0 6px;
          height: 6px;
          border-radius: 50%;
          background: var(--reading-color, currentColor);
        }
        .reading[data-score="good"] { --reading-color: var(--success-color, #25874c); }
        .reading[data-score="caution"] { --reading-color: var(--warning-color, #a65d07); }
        .reading[data-score="bad"] { --reading-color: var(--error-color, #c23a33); }
        footer {
          display: flex;
          align-items: center;
          flex-wrap: wrap;
          justify-content: space-between;
          gap: 4px 12px;
          padding: 3px 16px 10px;
          font-size: 12px;
        }
        button {
          appearance: none;
          border: 0;
          border-radius: 5px;
          padding: 7px 0;
          margin-inline-start: auto;
          background: transparent;
          color: var(--primary-text-color, #20252b);
          font: inherit;
          cursor: pointer;
        }
        button:hover { text-decoration: underline; }
        button:focus-visible { outline: 2px solid var(--primary-color, #0889c3); outline-offset: 3px; }
      </style>
      <ha-card>
        <header>
          <h2></h2>
          <p class="profile"></p>
          <div class="current">
            <div class="verdict">
              <span class="drone" aria-hidden="true"><ha-icon icon="mdi:drone"></ha-icon></span>
              <strong class="verdict-text" aria-live="polite"></strong>
            </div>
            <span class="temperature"></span>
          </div>
          <p class="summary"></p>
        </header>
        <ul class="readings" aria-label="Flight readings">
          ${CONDITIONS.filter(({ key }) => key !== "temperature").map(({ key, label, icon }) => `
            <li class="reading" data-condition="${key}" hidden>
              <span class="reading-label"><ha-icon icon="mdi:${icon}" aria-hidden="true"></ha-icon>${label}</span>
              <strong class="reading-value"></strong>
              <span class="reading-score"></span>
            </li>`).join("")}
        </ul>
        <footer>
          <span class="updated"></span>
          <button type="button">View details</button>
        </footer>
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
    return 5;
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
    const temperature = root.querySelector(".temperature");
    temperature.textContent = formatReading(hass, hass.states[deviceEntities.get("temperature")]);
    temperature.hidden = !temperature.textContent;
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
        tile.querySelector(".reading-score").textContent = condition.advisory
          ? (condition.score === "good" ? "Advisory" : "Advisory · " + label)
          : label;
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
    updated.hidden = !updated.textContent;
    root.querySelector("button").hidden = !overall;
    root.querySelector("footer").hidden = !overall && !updated.textContent;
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
