/*
 * Salt Monitor Card
 * Dashboard card for the Salt Monitor integration. It is served and registered
 * by the integration itself, so there is nothing extra to install.
 */

const CARD_VERSION = "0.2.2";
const PLATFORM = "salt_monitor";

// translation_key -> fallback entity id (single instance, default ids)
const ENTITIES = {
  level: "sensor.salt_monitor_level",
  status: "sensor.salt_monitor_status",
  days_until_low: "sensor.salt_monitor_days_until_low",
  days_until_empty: "sensor.salt_monitor_days_until_empty",
  expected_low_date: "sensor.salt_monitor_expected_low_date",
  usage_per_day: "sensor.salt_monitor_usage_per_day",
  forecast_status: "sensor.salt_monitor_forecast_status",
  forecast_details: "sensor.salt_monitor_forecast_details",
  last_refill: "sensor.salt_monitor_last_refill",
  low_threshold: "number.salt_monitor_low_threshold",
  mark_refilled: "button.salt_monitor_mark_refilled",
};

const TEXT = {
  en: {
    title: "Salt level",
    good: "Good",
    low: "Low salt",
    empty: "Almost empty",
    fault: "Sensor fault",
    initializing: "Starting",
    no_reading: "No reading",
    not_found: "Salt Monitor not found",
    not_found_hint: "Add the Salt Monitor integration first, then pick it in the card editor.",
    refill_in: (d) => (d === 1 ? "Refill in about 1 day" : `Refill in about ${d} days`),
    refill_now: "Refill now",
    around: (date) => `around ${date}`,
    learning: (a, b) => `Learning usage: ${a} of ${b} days`,
    confirming: "Checking possible refill",
    insufficient: "Not enough salt usage yet for a forecast",
    inconsistent: "Readings too inconsistent for a forecast",
    waiting: "Waiting for a reading",
    no_forecast: "No forecast yet",
    usage: (v) => `${v}% per day`,
    refilled_today: "Refilled today",
    refilled_ago: (d) => (d === 1 ? "Refilled 1 day ago" : `Refilled ${d} days ago`),
    threshold: (v) => `Low at ${v}%`,
    mark: "Refilled",
    confirm: "Mark the salt as refilled now?",
    ed_device: "Salt Monitor",
    ed_name: "Title (optional)",
    ed_details: "Show usage and last refill",
    ed_button: "Show the Refilled button",
    ed_compact: "Compact layout",
    ed_navigate: "Open this view on tap (empty: level history)",
  },
  nl: {
    title: "Zoutniveau",
    good: "Goed",
    low: "Bijna op",
    empty: "Bijna leeg",
    fault: "Sensorstoring",
    initializing: "Bezig met opstarten",
    no_reading: "Geen meting",
    not_found: "Salt Monitor niet gevonden",
    not_found_hint: "Voeg eerst de integratie Salt Monitor toe en kies hem daarna in de kaarteditor.",
    refill_in: (d) => (d === 1 ? "Bijvullen over ongeveer 1 dag" : `Bijvullen over ongeveer ${d} dagen`),
    refill_now: "Nu bijvullen",
    around: (date) => `rond ${date}`,
    learning: (a, b) => `Verbruik leren: ${a} van ${b} dagen`,
    confirming: "Mogelijke bijvulling wordt gecontroleerd",
    insufficient: "Nog te weinig zoutverbruik voor een prognose",
    inconsistent: "Metingen te wisselend voor een prognose",
    waiting: "Wachten op een meting",
    no_forecast: "Nog geen prognose",
    usage: (v) => `${v}% per dag`,
    refilled_today: "Vandaag bijgevuld",
    refilled_ago: (d) => (d === 1 ? "1 dag geleden bijgevuld" : `${d} dagen geleden bijgevuld`),
    threshold: (v) => `Bijna op bij ${v}%`,
    mark: "Bijgevuld",
    confirm: "Het zout nu als bijgevuld markeren?",
    ed_device: "Salt Monitor",
    ed_name: "Titel (optioneel)",
    ed_details: "Verbruik en laatste bijvulling tonen",
    ed_button: "Knop Bijgevuld tonen",
    ed_compact: "Compacte weergave",
    ed_navigate: "Open deze view bij tikken (leeg: verloop van het niveau)",
  },
};

const INVALID = new Set(["", "unknown", "unavailable", "none", "nan"]);

function esc(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

function num(stateObj) {
  if (!stateObj || INVALID.has(String(stateObj.state).toLowerCase())) return undefined;
  const value = Number(stateObj.state);
  return Number.isFinite(value) ? value : undefined;
}

function text(stateObj) {
  if (!stateObj || INVALID.has(String(stateObj.state).toLowerCase())) return "";
  return String(stateObj.state);
}

class SaltMonitorCard extends HTMLElement {
  static getConfigForm() {
    return {
      schema: [
        { name: "device_id", selector: { device: { integration: PLATFORM } } },
        { name: "name", selector: { text: {} } },
        { name: "show_details", selector: { boolean: {} } },
        { name: "show_refill_button", selector: { boolean: {} } },
        { name: "compact", selector: { boolean: {} } },
        { name: "navigation_path", selector: { navigation: {} } },
      ],
      computeLabel: (schema, localize) => {
        const lang = (document.documentElement.lang || "en").startsWith("nl") ? "nl" : "en";
        const labels = {
          device_id: TEXT[lang].ed_device,
          name: TEXT[lang].ed_name,
          show_details: TEXT[lang].ed_details,
          show_refill_button: TEXT[lang].ed_button,
          compact: TEXT[lang].ed_compact,
          navigation_path: TEXT[lang].ed_navigate,
        };
        return labels[schema.name] || schema.name;
      },
    };
  }

  static getStubConfig() {
    return { show_details: true, show_refill_button: false };
  }

  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._config = {};
    this._signature = "";
  }

  setConfig(config) {
    this._config = { show_details: true, show_refill_button: false, compact: false, ...config };
    this._signature = "";
    if (this._hass) this._render();
  }

  set hass(hass) {
    this._hass = hass;
    this._render();
  }

  getCardSize() {
    return this._config.compact ? 2 : 4;
  }

  getGridOptions() {
    return this._config.compact
      ? { columns: 12, rows: 2, min_columns: 6, min_rows: 2 }
      : { columns: 12, rows: 4, min_columns: 6, min_rows: 3 };
  }

  get _lang() {
    const lang = this._hass?.locale?.language || this._hass?.language || "en";
    return TEXT[lang.startsWith("nl") ? "nl" : "en"];
  }

  /** Find the entities of one Salt Monitor device, by translation key. */
  _resolve() {
    const registry = this._hass.entities || {};
    const mine = Object.values(registry).filter((e) => e.platform === PLATFORM);
    let deviceId = this._config.device_id;
    if (!deviceId && mine.length) deviceId = mine[0].device_id;
    const ids = {};
    for (const entry of mine) {
      if (entry.device_id !== deviceId || !entry.translation_key) continue;
      ids[entry.translation_key] = entry.entity_id;
    }
    // Per-entity overrides in YAML, then the default ids.
    for (const key of Object.keys(ENTITIES)) {
      ids[key] = this._config[`${key}_entity`] || ids[key] || ENTITIES[key];
    }
    return ids;
  }

  _forecast(ids, level, low) {
    const t = this._lang;
    const states = this._hass.states;
    const days = num(states[ids.days_until_low]);
    const status = text(states[ids.forecast_status]).toLowerCase();
    const details = text(states[ids.forecast_details]);
    if (level === undefined) return { main: t.waiting };
    if (low || days === 0) return { main: t.refill_now, strong: true };
    if (days !== undefined) {
      const rounded = Math.max(1, Math.round(days));
      const date = text(states[ids.expected_low_date]);
      let sub = "";
      if (date) {
        const parsed = new Date(`${date}T12:00:00`);
        if (!Number.isNaN(parsed.getTime())) {
          sub = t.around(
            parsed.toLocaleDateString(this._hass.locale?.language || undefined, {
              day: "numeric",
              month: "long",
            })
          );
        }
      }
      return { main: t.refill_in(rounded), sub };
    }
    const learning = details.match(/^(\d+)\s+of\s+(\d+)\s+days?\s+collected$/i);
    if (learning) return { main: t.learning(learning[1], learning[2]), muted: true };
    if (status === "confirming refill") return { main: t.confirming, muted: true };
    if (/inconsistent/i.test(details)) return { main: t.inconsistent, muted: true };
    if (status === "insufficient change") return { main: t.insufficient, muted: true };
    return { main: t.no_forecast, muted: true };
  }

  _render() {
    if (!this._hass || !this.shadowRoot) return;
    const t = this._lang;
    const ids = this._resolve();
    const states = this._hass.states;
    const levelObj = states[ids.level];

    if (!levelObj) {
      const signature = "missing";
      if (signature === this._signature) return;
      this._signature = signature;
      this.shadowRoot.innerHTML = `
        <style>${this._styles()}</style>
        <ha-card>
          <div class="missing">
            <ha-icon icon="mdi:shaker-outline"></ha-icon>
            <div class="missing-title">${esc(t.not_found)}</div>
            <div class="missing-hint">${esc(t.not_found_hint)}</div>
          </div>
        </ha-card>`;
      return;
    }

    const level = num(levelObj);
    const threshold = num(states[ids.low_threshold]) ?? 20;
    const rawStatus = text(states[ids.status]).toLowerCase();
    const usage = num(states[ids.usage_per_day]);
    const refill = states[ids.last_refill];

    let tone = "good";
    let label = t.good;
    if (rawStatus.includes("fault")) {
      tone = "fault";
      label = t.fault;
    } else if (rawStatus.includes("initializing")) {
      tone = "neutral";
      label = t.initializing;
    } else if (level === undefined) {
      tone = "neutral";
      label = t.no_reading;
    } else if (level <= threshold || rawStatus.includes("low")) {
      tone = level <= threshold / 4 ? "fault" : "low";
      label = level <= threshold / 4 ? t.empty : t.low;
    }
    const low = tone === "low" || (tone === "fault" && level !== undefined);
    const forecast = this._forecast(ids, level, low);

    let refillText = "";
    if (refill && !INVALID.has(String(refill.state).toLowerCase())) {
      const when = new Date(refill.state);
      if (!Number.isNaN(when.getTime())) {
        const days = Math.floor((Date.now() - when.getTime()) / 86400000);
        refillText = days <= 0 ? t.refilled_today : t.refilled_ago(days);
      }
    }
    const usageText =
      usage !== undefined
        ? t.usage(
            usage.toLocaleString(this._hass.locale?.language || undefined, {
              maximumFractionDigits: 1,
            })
          )
        : "";

    const signature = JSON.stringify([
      level,
      threshold,
      tone,
      label,
      forecast,
      usageText,
      refillText,
      this._config,
      t.title,
    ]);
    if (signature === this._signature) return;
    this._signature = signature;

    const title = this._config.name || t.title;
    const shown = level === undefined ? "–" : Math.round(level);
    const details = [usageText, refillText].filter(Boolean);

    this.shadowRoot.innerHTML = `
      <style>${this._styles()}</style>
      <ha-card class="tone-${tone}${this._config.compact ? " compact" : ""}">
        <div class="wrap" role="button" tabindex="0" aria-label="${esc(title)}: ${esc(shown)}%, ${esc(label)}">
          <div class="tank">${this._tank(level, threshold)}</div>
          <div class="info">
            <div class="head">
              <span class="title">${esc(title)}</span>
              <span class="chip"><span class="dot"></span>${esc(label)}</span>
            </div>
            <div class="level">${esc(shown)}${level === undefined ? "" : `<span class="unit">%</span>`}</div>
            <div class="forecast${forecast.muted ? " muted" : ""}${forecast.strong ? " strong" : ""}">
              <ha-icon icon="${forecast.strong ? "mdi:alert-circle-outline" : "mdi:calendar-clock"}"></ha-icon>
              <div>
                <div class="forecast-main">${esc(forecast.main)}</div>
                ${forecast.sub ? `<div class="forecast-sub">${esc(forecast.sub)}</div>` : ""}
              </div>
            </div>
            ${
              this._config.show_details && details.length
                ? `<div class="details">${details.map((d) => `<span>${esc(d)}</span>`).join("")}</div>`
                : ""
            }
            ${
              this._config.show_refill_button
                ? `<button class="refill" type="button"><ha-icon icon="mdi:check-circle-outline"></ha-icon>${esc(t.mark)}</button>`
                : ""
            }
          </div>
        </div>
      </ha-card>`;

    const wrap = this.shadowRoot.querySelector(".wrap");
    const open = () =>
      this._config.navigation_path
        ? this._navigate(this._config.navigation_path)
        : this._moreInfo(ids.level);
    wrap.addEventListener("click", open);
    wrap.addEventListener("keydown", (ev) => {
      if (ev.key === "Enter" || ev.key === " ") {
        ev.preventDefault();
        open();
      }
    });
    const button = this.shadowRoot.querySelector(".refill");
    if (button) {
      button.addEventListener("click", (ev) => {
        ev.stopPropagation();
        if (!this._armed) {
          // First press arms the button, second press within 4 s confirms.
          this._armed = true;
          button.classList.add("armed");
          button.lastChild.textContent = `${t.mark}?`;
          clearTimeout(this._armTimer);
          this._armTimer = setTimeout(() => {
            this._armed = false;
            this._signature = "";
            this._render();
          }, 4000);
          return;
        }
        clearTimeout(this._armTimer);
        this._armed = false;
        this._hass.callService("button", "press", { entity_id: ids.mark_refilled });
        this._signature = "";
        this._render();
      });
      button.addEventListener("keydown", (ev) => ev.stopPropagation());
    }
  }

  _tank(level, threshold) {
    // A water softener cabinet: control head on top, salt compartment below.
    const left = 24;
    const right = 96;
    const top = 46;
    const bottom = 154;
    const height = bottom - top;
    const fill = level === undefined ? 0 : Math.min(100, Math.max(0, level));
    const y = bottom - (fill / 100) * height;
    const markY = bottom - (Math.min(100, Math.max(0, threshold)) / 100) * height;
    const unknown = level === undefined;

    // Salt tablets, stacked like bricks from the bottom up. The small shifts
    // are fixed per position so the pile does not jump around between updates.
    const tabletW = 16;
    const tabletH = 9;
    const gap = 2;
    let tablets = "";
    let row = 0;
    for (let ty = bottom - tabletH - 1; ty > top - tabletH; ty -= tabletH + gap, row += 1) {
      const offset = row % 2 ? -(tabletW + gap) / 2 : 0;
      let col = 0;
      for (let tx = left + offset; tx < right; tx += tabletW + gap, col += 1) {
        const seed = (row * 7 + col * 13) % 5;
        const dx = (seed - 2) * 0.5;
        const dy = ((seed * 3) % 5 - 2) * 0.4;
        const tilt = (seed - 2) * 2.5;
        const cx = tx + tabletW / 2 + dx;
        const cy = ty + tabletH / 2 + dy;
        tablets += `<rect class="tablet" x="${(tx + dx).toFixed(1)}" y="${(ty + dy).toFixed(1)}" width="${tabletW}" height="${tabletH}" rx="${tabletH / 2}" transform="rotate(${tilt} ${cx.toFixed(1)} ${cy.toFixed(1)})"></rect>`;
      }
    }
    const surface = `M${left} ${y + 2} Q${left + 12} ${y - 3} ${left + 24} ${y + 1} T${left + 48} ${y} T${right} ${y + 1} V${bottom} H${left} Z`;

    return `
      <svg viewBox="0 0 120 170" aria-hidden="true">
        <defs>
          <clipPath id="window"><rect x="${left}" y="${top}" width="${right - left}" height="${height}" rx="6"></rect></clipPath>
          <clipPath id="pile"><path d="${surface}"></path></clipPath>
        </defs>
        <rect class="cabinet" x="14" y="30" width="92" height="134" rx="10"></rect>
        <rect class="head" x="24" y="6" width="72" height="30" rx="8"></rect>
        <rect class="display" x="34" y="14" width="30" height="13" rx="3"></rect>
        <circle class="knob" cx="76" cy="20.5" r="3.5"></circle>
        <circle class="knob" cx="87" cy="20.5" r="3.5"></circle>
        <g clip-path="url(#window)">
          <rect class="void" x="${left}" y="${top}" width="${right - left}" height="${height}"></rect>
          ${
            unknown
              ? `<text class="unknown" x="60" y="${top + height / 2 + 14}" text-anchor="middle">?</text>`
              : `<g clip-path="url(#pile)">
                   <rect class="bed" x="${left}" y="${top}" width="${right - left}" height="${height}"></rect>
                   ${tablets}
                 </g>`
          }
        </g>
        <rect class="frame" x="${left}" y="${top}" width="${right - left}" height="${height}" rx="6"></rect>
        <line class="mark" x1="16" x2="104" y1="${markY}" y2="${markY}"></line>
      </svg>`;
  }

  _navigate(path) {
    window.history.pushState(null, "", path);
    window.dispatchEvent(
      new CustomEvent("location-changed", {
        bubbles: true,
        composed: true,
        detail: { replace: false },
      })
    );
  }

  _moreInfo(entityId) {
    this.dispatchEvent(
      new CustomEvent("hass-more-info", {
        bubbles: true,
        composed: true,
        detail: { entityId },
      })
    );
  }

  _styles() {
    return `
      :host { display: block; height: 100%; }
      ha-card {
        height: 100%;
        box-sizing: border-box;
        --salt-tone: var(--success-color, #43a047);
        overflow: hidden;
      }
      ha-card.tone-low { --salt-tone: var(--warning-color, #ffa600); }
      ha-card.tone-fault { --salt-tone: var(--error-color, #db4437); }
      ha-card.tone-neutral { --salt-tone: var(--disabled-color, #9e9e9e); }
      .wrap {
        display: flex;
        align-items: center;
        gap: 16px;
        height: 100%;
        box-sizing: border-box;
        padding: 16px;
        cursor: pointer;
        outline: none;
      }
      .wrap:focus-visible { box-shadow: inset 0 0 0 2px var(--primary-color); border-radius: var(--ha-card-border-radius, 12px); }
      .tank { flex: 0 0 auto; width: 108px; }
      .compact .tank { width: 64px; }
      svg { display: block; width: 100%; height: auto; }
      .cabinet { fill: var(--secondary-background-color, rgba(127,127,127,0.12)); stroke: var(--secondary-text-color); stroke-width: 3; stroke-opacity: 0.6; }
      .head { fill: var(--secondary-text-color); opacity: 0.7; }
      .display { fill: var(--salt-tone); }
      .knob { fill: var(--card-background-color, #fff); opacity: 0.75; }
      .void { fill: var(--card-background-color, #fff); }
      .frame { fill: none; stroke: var(--secondary-text-color); stroke-width: 2; stroke-opacity: 0.45; }
      .bed { fill: var(--salt-tone); opacity: 0.85; }
      .tablet { fill: #fbfcfe; stroke: rgba(40, 60, 90, 0.28); stroke-width: 0.8; }
      .mark { stroke: var(--primary-text-color); stroke-width: 2; stroke-dasharray: 5 4; opacity: 0.8; }
      .unknown { fill: var(--secondary-text-color); font-size: 44px; font-weight: 600; }
      .info { flex: 1 1 auto; min-width: 0; display: flex; flex-direction: column; gap: 6px; }
      .head { display: flex; align-items: center; justify-content: space-between; gap: 8px; flex-wrap: wrap; }
      .title { color: var(--secondary-text-color); font-size: 14px; font-weight: 500; }
      .chip {
        display: inline-flex; align-items: center; gap: 6px;
        padding: 2px 10px; border-radius: 999px;
        font-size: 12px; font-weight: 600; white-space: nowrap;
        color: var(--primary-text-color);
        background: color-mix(in srgb, var(--salt-tone) 18%, transparent);
      }
      .dot { width: 8px; height: 8px; border-radius: 50%; background: var(--salt-tone); }
      .level { font-size: 44px; line-height: 1; font-weight: 600; color: var(--primary-text-color); }
      .compact .level { font-size: 30px; }
      .unit { font-size: 0.5em; font-weight: 500; margin-left: 2px; color: var(--secondary-text-color); }
      .forecast { display: flex; align-items: flex-start; gap: 8px; color: var(--primary-text-color); font-size: 14px; }
      .forecast ha-icon { --mdc-icon-size: 20px; color: var(--salt-tone); flex: 0 0 auto; }
      .forecast.muted { color: var(--secondary-text-color); }
      .forecast.muted ha-icon { color: var(--secondary-text-color); }
      .forecast.strong .forecast-main { font-weight: 600; }
      .forecast-main { line-height: 20px; }
      .forecast-sub { color: var(--secondary-text-color); font-size: 12px; }
      .details { display: flex; flex-wrap: wrap; gap: 4px 12px; color: var(--secondary-text-color); font-size: 12px; }
      .compact .details { display: none; }
      .refill {
        align-self: flex-start; display: inline-flex; align-items: center; gap: 6px;
        margin-top: 2px; padding: 6px 12px; border-radius: 999px; cursor: pointer;
        font: inherit; font-size: 13px; font-weight: 500;
        color: var(--primary-color); background: transparent;
        border: 1px solid var(--divider-color, rgba(127,127,127,0.4));
      }
      .refill ha-icon { --mdc-icon-size: 18px; }
      .refill.armed { color: var(--text-primary-color, #fff); background: var(--primary-color); border-color: var(--primary-color); }
      .missing { padding: 24px 16px; text-align: center; color: var(--secondary-text-color); }
      .missing ha-icon { --mdc-icon-size: 36px; }
      .missing-title { margin-top: 8px; font-weight: 600; color: var(--primary-text-color); }
      .missing-hint { margin-top: 4px; font-size: 13px; }
    `;
  }
}

if (!customElements.get("salt-monitor-card")) {
  customElements.define("salt-monitor-card", SaltMonitorCard);
}

window.customCards = window.customCards || [];
if (!window.customCards.some((card) => card.type === "salt-monitor-card")) {
  window.customCards.push({
    type: "salt-monitor-card",
    name: "Salt Monitor Card",
    description: "Salt level, status and refill forecast of your water softener.",
    preview: true,
    documentationURL: "https://github.com/sschouten/ha-salt-monitor",
  });
}

console.info(`%c SALT-MONITOR-CARD %c ${CARD_VERSION} `, "color:#fff;background:#1565c0", "color:#1565c0;background:#fff");
