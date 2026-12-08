/*
 * Salt Monitor Card
 * Dashboard card for the Salt Monitor integration. It is served and registered
 * by the integration itself, so there is nothing extra to install.
 */

const CARD_VERSION = "0.5.0";
const PLATFORM = "salt_monitor";
const CHART_DAYS = 30;
const CHART_REFRESH_MS = 30 * 60 * 1000;

// translation_key -> fallback entity id (single instance, default ids)
const ENTITIES = {
  level: "sensor.salt_monitor_level",
  status: "sensor.salt_monitor_status",
  days_until_low: "sensor.salt_monitor_days_until_low",
  expected_low_date: "sensor.salt_monitor_expected_low_date",
  usage_per_day: "sensor.salt_monitor_usage_per_day",
  forecast_status: "sensor.salt_monitor_forecast_status",
  last_refill: "sensor.salt_monitor_last_refill",
  low_threshold: "number.salt_monitor_low_threshold",
  warn_days: "number.salt_monitor_warn_days",
  bags_added: "number.salt_monitor_bags_added",
  notifications: "switch.salt_monitor_notifications",
  mark_refilled: "button.salt_monitor_mark_refilled",
  test_notification: "button.salt_monitor_test_notification",
  reset_forecast: "button.salt_monitor_reset_forecast",
};

const TEXT = {
  en: {
    title: "Salt level",
    good: "Good",
    low: "Low salt",
    empty: "Almost empty",
    bridge: "Possible salt bridge",
    fault: "Sensor fault",
    unstable: "Unreliable reading",
    unstable_wait: "Level dropped suddenly; waiting until it is steady",
    initializing: "Starting",
    no_reading: "No reading",
    not_found: "Salt Monitor not found",
    not_found_hint: "Add the Salt Monitor integration first, then pick it in the card editor.",
    refill_in: (d) => (d === 1 ? "Refill in about 1 day" : `Refill in about ${d} days`),
    refill_now: "Refill now",
    around: (date) => `around ${date}`,
    learning: (a, b) => `Learning usage: ${a} of ${b} days`,
    confirming: "Checking a possible refill",
    insufficient: "Not enough salt usage yet for a forecast",
    inconsistent: "Readings too inconsistent for a forecast",
    paused: "Forecast paused while nobody is home",
    waiting: "Waiting for a reading",
    no_forecast: "No forecast yet",
    usage: (v) => `${v}% per day`,
    refilled_today: "Refilled today",
    refilled_ago: (d) => (d === 1 ? "Refilled 1 day ago" : `Refilled ${d} days ago`),
    mark: "Refilled",
    h_forecast: "Forecast",
    h_chart: `Level, last ${CHART_DAYS} days`,
    h_history: "Refills",
    h_settings: "Settings",
    s_days_low: "Days until low",
    s_date: "Refill around",
    s_days_empty: "Days until empty",
    s_usage: "Usage per day",
    s_confidence: "Confidence",
    s_remaining: "Salt left",
    s_bags: "Bags that fit",
    s_month: "Per month",
    s_cost: "Per year",
    c_low: "Low",
    c_medium: "Medium",
    c_high: "High",
    col_date: "Date",
    col_from: "From",
    col_to: "To",
    col_added: "Added",
    col_lasted: "Lasted",
    no_refills: "No refills recorded yet.",
    no_chart: "No history yet.",
    threshold: "Low salt threshold",
    warn_days: "Warn this many days ahead",
    notifications: "Notifications",
    on: "On",
    off: "Off",
    bags_question: (kg) => `How many bags of ${kg} kg did you put in?`,
    bags_hint: "Part of a bag is fine. The tank capacity in kilograms is worked out from this.",
    save: "Save",
    bags_last: (when, added) => `Bags at the last refill (${when}, +${added}%)`,
    saved: "Saved",
    test: "Test notification",
    reset: "Reset forecast",
    days_short: "d",
    more: "More in Settings → Devices & services → Salt Monitor → Configure.",
    ed_device: "Salt Monitor",
    ed_name: "Title (optional)",
    ed_layout: "Layout",
    ed_details: "Show usage and last refill",
    ed_button: "Show the Refilled button",
    ed_navigate: "Open this view on tap (empty: level history)",
    l_compact: "Compact",
    l_normal: "Normal",
    l_full: "Full (everything in one card)",
  },
  nl: {
    title: "Zoutniveau",
    good: "Goed",
    low: "Bijna op",
    empty: "Bijna leeg",
    bridge: "Mogelijk zoutbrug",
    fault: "Sensorstoring",
    unstable: "Meting onbetrouwbaar",
    unstable_wait: "Niveau zakte plotseling; wachten tot het stabiel is",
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
    paused: "Prognose gepauzeerd zolang er niemand thuis is",
    waiting: "Wachten op een meting",
    no_forecast: "Nog geen prognose",
    usage: (v) => `${v}% per dag`,
    refilled_today: "Vandaag bijgevuld",
    refilled_ago: (d) => (d === 1 ? "1 dag geleden bijgevuld" : `${d} dagen geleden bijgevuld`),
    mark: "Bijgevuld",
    h_forecast: "Prognose",
    h_chart: `Niveau, laatste ${CHART_DAYS} dagen`,
    h_history: "Bijvullingen",
    h_settings: "Instellingen",
    s_days_low: "Dagen tot bijna op",
    s_date: "Bijvullen rond",
    s_days_empty: "Dagen tot leeg",
    s_usage: "Verbruik per dag",
    s_confidence: "Betrouwbaarheid",
    s_remaining: "Zout over",
    s_bags: "Zakken die erbij passen",
    s_month: "Per maand",
    s_cost: "Per jaar",
    c_low: "Laag",
    c_medium: "Gemiddeld",
    c_high: "Hoog",
    col_date: "Datum",
    col_from: "Van",
    col_to: "Naar",
    col_added: "Erbij",
    col_lasted: "Ging mee",
    no_refills: "Nog geen bijvullingen geregistreerd.",
    no_chart: "Nog geen historie.",
    threshold: "Drempel bijna op",
    warn_days: "Zoveel dagen vooraf waarschuwen",
    notifications: "Meldingen",
    on: "Aan",
    off: "Uit",
    bags_question: (kg) => `Hoeveel zakken van ${kg} kg heb je erin gedaan?`,
    bags_hint: "Een deel van een zak kan ook. Hieruit wordt de inhoud van de bak in kilo's berekend.",
    save: "Opslaan",
    bags_last: (when, added) => `Zakken bij de laatste bijvulling (${when}, +${added}%)`,
    saved: "Opgeslagen",
    test: "Testmelding",
    reset: "Prognose resetten",
    days_short: "d",
    more: "Meer onder Instellingen → Apparaten & diensten → Salt Monitor → Configureren.",
    ed_device: "Salt Monitor",
    ed_name: "Titel (optioneel)",
    ed_layout: "Weergave",
    ed_details: "Verbruik en laatste bijvulling tonen",
    ed_button: "Knop Bijgevuld tonen",
    ed_navigate: "Open deze view bij tikken (leeg: verloop van het niveau)",
    l_compact: "Compact",
    l_normal: "Normaal",
    l_full: "Uitgebreid (alles in één kaart)",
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

function valid(stateObj) {
  return stateObj && !INVALID.has(String(stateObj.state).toLowerCase());
}

function num(stateObj) {
  if (!valid(stateObj)) return undefined;
  const value = Number(stateObj.state);
  return Number.isFinite(value) ? value : undefined;
}

function text(stateObj) {
  return valid(stateObj) ? String(stateObj.state) : "";
}

function uiLanguage() {
  return (document.documentElement.lang || "en").startsWith("nl") ? "nl" : "en";
}

class SaltMonitorCard extends HTMLElement {
  static getConfigForm() {
    const t = TEXT[uiLanguage()];
    return {
      schema: [
        { name: "device_id", selector: { device: { integration: PLATFORM } } },
        { name: "name", selector: { text: {} } },
        {
          name: "layout",
          selector: {
            select: {
              mode: "dropdown",
              options: [
                { value: "compact", label: t.l_compact },
                { value: "normal", label: t.l_normal },
                { value: "full", label: t.l_full },
              ],
            },
          },
        },
        { name: "show_details", selector: { boolean: {} } },
        { name: "show_refill_button", selector: { boolean: {} } },
        { name: "navigation_path", selector: { navigation: {} } },
      ],
      computeLabel: (schema) => {
        const labels = {
          device_id: t.ed_device,
          name: t.ed_name,
          layout: t.ed_layout,
          show_details: t.ed_details,
          show_refill_button: t.ed_button,
          navigation_path: t.ed_navigate,
        };
        return labels[schema.name] || schema.name;
      },
    };
  }

  static getStubConfig() {
    return { layout: "normal", show_details: true, show_refill_button: false };
  }

  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._config = {};
    this._signature = "";
    this._armed = null;
    this._chart = null;
    this._chartAt = 0;
    this._chartFor = "";
    this._chartVisible = false;
    this._bags = 1;
  }

  connectedCallback() {
    if (!this._resize && typeof ResizeObserver !== "undefined") {
      this._resize = new ResizeObserver((entries) => {
        const width = Math.round(entries[0].contentRect.width);
        if (width && Math.abs(width - (this._width || 0)) > 8) {
          this._width = width;
          if (this._layout === "full") this._render();
        }
      });
      this._resize.observe(this);
    }
    // The chart needs a history query; only ask for it once the card is on screen.
    if (this._observer || typeof IntersectionObserver === "undefined") {
      this._chartVisible = this._chartVisible || typeof IntersectionObserver === "undefined";
      return;
    }
    this._observer = new IntersectionObserver((entries) => {
      if (entries.some((entry) => entry.isIntersecting)) {
        this._chartVisible = true;
        this._observer.disconnect();
        this._observer = null;
        this._render();
      }
    });
    this._observer.observe(this);
  }

  disconnectedCallback() {
    if (this._resize) {
      this._resize.disconnect();
      this._resize = null;
    }
    if (this._observer) {
      this._observer.disconnect();
      this._observer = null;
    }
  }

  setConfig(config) {
    const layout = config.layout || (config.compact ? "compact" : "normal");
    this._config = { show_details: true, show_refill_button: false, ...config, layout };
    this._signature = "";
    if (this._hass) this._render();
  }

  set hass(hass) {
    this._hass = hass;
    this._render();
  }

  get _layout() {
    return this._config.layout;
  }

  getCardSize() {
    return { compact: 2, normal: 4, full: 12 }[this._layout] || 4;
  }

  getGridOptions() {
    if (this._layout === "compact") return { columns: 12, rows: 2, min_columns: 6, min_rows: 2 };
    if (this._layout === "full") return { columns: 12, rows: "auto", min_columns: 6 };
    return { columns: 12, rows: 4, min_columns: 6, min_rows: 3 };
  }

  get _locale() {
    return this._hass?.locale?.language || this._hass?.language || undefined;
  }

  get _lang() {
    return TEXT[(this._locale || "en").startsWith("nl") ? "nl" : "en"];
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
    for (const key of Object.keys(ENTITIES)) {
      ids[key] = this._config[`${key}_entity`] || ids[key] || ENTITIES[key];
    }
    return ids;
  }

  _fmt(value, digits = 0) {
    return Number(value).toLocaleString(this._locale, {
      maximumFractionDigits: digits,
      minimumFractionDigits: 0,
    });
  }

  _date(value, options) {
    const parsed = new Date(value);
    return Number.isNaN(parsed.getTime()) ? "" : parsed.toLocaleDateString(this._locale, options);
  }

  _forecast(ids, level, low) {
    const t = this._lang;
    const states = this._hass.states;
    const days = num(states[ids.days_until_low]);
    const statusObj = states[ids.forecast_status];
    const status = text(statusObj);
    const attrs = statusObj?.attributes || {};
    if (level === undefined) return { main: t.waiting, muted: true };
    if (attrs.detail === "unstable") return { main: t.unstable_wait, muted: true };
    if (low || days === 0) return { main: t.refill_now, strong: true };
    if (status === "paused") return { main: t.paused, muted: true };
    if (days !== undefined) {
      const date = text(states[ids.expected_low_date]);
      const shown = date ? this._date(`${date}T12:00:00`, { day: "numeric", month: "long" }) : "";
      return { main: t.refill_in(Math.max(1, Math.round(days))), sub: shown ? t.around(shown) : "" };
    }
    if (status === "learning") {
      return {
        main: t.learning(Math.min(attrs.days_collected ?? 0, attrs.days_needed ?? 7), attrs.days_needed ?? 7),
        muted: true,
      };
    }
    if (status === "confirming_refill") return { main: t.confirming, muted: true };
    if (status === "insufficient_change") {
      return { main: attrs.detail === "inconsistent" ? t.inconsistent : t.insufficient, muted: true };
    }
    return { main: t.no_forecast, muted: true };
  }

  // ------------------------------------------------------------------ chart
  _loadChart(entityId) {
    const now = Date.now();
    if (this._chartFor === entityId && now - this._chartAt < CHART_REFRESH_MS) return;
    this._chartFor = entityId;
    this._chartAt = now;
    if (!this._hass.callWS) return;
    this._hass
      .callWS({
        type: "recorder/statistics_during_period",
        start_time: new Date(now - CHART_DAYS * 86400000).toISOString(),
        statistic_ids: [entityId],
        period: "hour",
        types: ["mean"],
      })
      .then((result) => {
        const rows = (result && result[entityId]) || [];
        this._chart = rows
          .map((row) => [new Date(row.start).getTime(), row.mean])
          .filter((point) => Number.isFinite(point[0]) && Number.isFinite(point[1]));
        this._signature = "";
        this._render();
      })
      .catch(() => {
        this._chart = [];
      });
  }

  _chartSvg(threshold, level, daysLow, samples) {
    const t = this._lang;
    // Long-term statistics where they exist, the forecast's own samples before that.
    const stats = this._chart || [];
    const firstStat = stats.length ? stats[0][0] : Infinity;
    const earliest = Date.now() - CHART_DAYS * 86400000;
    const points = (samples || [])
      .filter((p) => p[0] < firstStat && p[0] >= earliest)
      .concat(stats);
    if (points.length < 2) return `<div class="empty">${esc(t.no_chart)}</div>`;
    // Drawn at the real width of the card, so a wide card gets a wide chart
    // instead of a blown-up one.
    const width = Math.max(280, Math.round((this._width || 352) - 32));
    const height = 130;
    const pad = { left: 26, right: 6, top: 6, bottom: 16 };
    const now = Date.now();
    const start = now - CHART_DAYS * 86400000;
    // Room on the right for the projection, at most a third of the chart
    const ahead = daysLow && daysLow > 0 ? Math.min(daysLow, CHART_DAYS / 2) * 86400000 : 0;
    const end = now + ahead;
    const x = (ts) => pad.left + ((ts - start) / (end - start)) * (width - pad.left - pad.right);
    const y = (value) => pad.top + (1 - value / 100) * (height - pad.top - pad.bottom);
    const line = points.map((p, i) => `${i ? "L" : "M"}${x(p[0]).toFixed(1)} ${y(p[1]).toFixed(1)}`).join(" ");
    const area = `${line} L${x(points[points.length - 1][0]).toFixed(1)} ${y(0)} L${x(points[0][0]).toFixed(1)} ${y(0)} Z`;
    let projection = "";
    if (ahead && level !== undefined && daysLow > 0) {
      const slope = (level - threshold) / daysLow; // points per day
      const endLevel = Math.max(0, level - slope * (ahead / 86400000));
      projection = `<path class="projection" d="M${x(now).toFixed(1)} ${y(level).toFixed(1)} L${x(end).toFixed(1)} ${y(endLevel).toFixed(1)}"></path>`;
    }
    const grid = [0, 50, 100]
      .map(
        (value) =>
          `<line class="grid" x1="${pad.left}" x2="${width - pad.right}" y1="${y(value)}" y2="${y(value)}"></line>
           <text class="axis" x="${pad.left - 4}" y="${y(value) + 3}" text-anchor="end">${value}</text>`
      )
      .join("");
    const labelStart = this._date(start, { day: "numeric", month: "short" });
    const labelNow = this._date(now, { day: "numeric", month: "short" });
    return `
      <svg class="chart" viewBox="0 0 ${width} ${height}" role="img" aria-label="${esc(t.h_chart)}">
        ${grid}
        <path class="area" d="${area}"></path>
        <path class="line" d="${line}"></path>
        ${projection}
        <line class="mark" x1="${pad.left}" x2="${width - pad.right}" y1="${y(threshold)}" y2="${y(threshold)}"></line>
        ${ahead ? `<line class="now" x1="${x(now)}" x2="${x(now)}" y1="${pad.top}" y2="${height - pad.bottom}"></line>` : ""}
        <text class="axis" x="${pad.left}" y="${height - 3}">${esc(labelStart)}</text>
        <text class="axis" x="${x(now)}" y="${height - 3}" text-anchor="${ahead ? "middle" : "end"}">${esc(labelNow)}</text>
      </svg>`;
  }

  // ----------------------------------------------------------------- render
  _render() {
    if (!this._hass || !this.shadowRoot) return;
    const t = this._lang;
    const ids = this._resolve();
    const states = this._hass.states;
    const levelObj = states[ids.level];

    if (!levelObj) {
      if (this._signature === "missing") return;
      this._signature = "missing";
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

    const full = this._layout === "full";
    const level = num(levelObj);
    const levelAttrs = levelObj.attributes || {};
    const threshold = num(states[ids.low_threshold]) ?? levelAttrs.low_threshold ?? 20;
    const rawStatus = text(states[ids.status]);
    const usageObj = states[ids.usage_per_day];
    const usage = num(usageObj);
    const usageAttrs = usageObj?.attributes || {};
    const refill = states[ids.last_refill];
    const daysObj = states[ids.days_until_low];
    const daysLow = num(daysObj);
    const forecastAttrs = states[ids.forecast_status]?.attributes || {};

    let tone = "good";
    let label = t.good;
    if (rawStatus === "sensor_fault") {
      tone = "fault";
      label = t.fault;
    } else if (rawStatus === "initializing") {
      tone = "neutral";
      label = t.initializing;
    } else if (level === undefined) {
      tone = "neutral";
      label = t.no_reading;
    } else if (rawStatus === "sensor_unstable") {
      tone = "low";
      label = t.unstable;
    } else if (level <= threshold || rawStatus === "low") {
      tone = level <= threshold / 4 ? "fault" : "low";
      label = level <= threshold / 4 ? t.empty : t.low;
    } else if (rawStatus === "salt_bridge") {
      tone = "low";
      label = t.bridge;
    }
    const low =
      level !== undefined &&
      rawStatus !== "sensor_unstable" &&
      (level <= threshold || rawStatus === "low");
    const forecast = this._forecast(ids, level, low);

    let refillText = "";
    if (valid(refill)) {
      const when = new Date(refill.state);
      if (!Number.isNaN(when.getTime())) {
        const days = Math.floor((Date.now() - when.getTime()) / 86400000);
        refillText = days <= 0 ? t.refilled_today : t.refilled_ago(days);
      }
    }
    const usageText = usage !== undefined ? t.usage(this._fmt(usage, 1)) : "";
    const history = (refill?.attributes?.history || []).slice().reverse();

    if (full && this._chartVisible) this._loadChart(ids.level);
    const warnDays = num(states[ids.warn_days]);
    const notifications = text(states[ids.notifications]);
    const latest = history[0];
    const bagsKey = latest ? `${latest.time}|${latest.bags ?? ""}` : "";
    if (bagsKey !== this._bagsKey) {
      this._bagsKey = bagsKey;
      this._bags = latest && Number.isFinite(latest.bags) ? latest.bags : 1;
    }
    const canSetBags = full && !!latest && states[ids.bags_added] !== undefined;
    const askBags =
      full &&
      latest &&
      !Number.isFinite(latest.bags) &&
      !latest.imported &&
      latest.added >= 5 &&
      states[ids.bags_added] !== undefined &&
      Date.now() - new Date(latest.time).getTime() < 30 * 86400000;

    const signature = JSON.stringify([
      level, threshold, tone, label, forecast, usageText, refillText, this._config, t.title,
      this._armed, full ? [history, daysLow, { ...levelAttrs, chart: (levelAttrs.chart || []).length }, usageAttrs, forecastAttrs,
        warnDays, notifications, askBags, canSetBags, this._bags,
        this._width,
        this._chart ? [this._chart.length, this._chart[this._chart.length - 1]] : null] : null,
    ]);
    if (signature === this._signature) return;
    this._signature = signature;

    const title = this._config.name || t.title;
    const shown = level === undefined ? "–" : Math.round(level);
    const details = [usageText, refillText].filter(Boolean);
    const showButton = this._config.show_refill_button && !full;

    const head = `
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
          ${showButton ? this._button("mark_refilled", "mdi:check-circle-outline", t.mark, true) : ""}
        </div>
      </div>`;

    this.shadowRoot.innerHTML = `
      <style>${this._styles()}</style>
      <ha-card class="tone-${tone} layout-${this._layout}">
        ${head}
        ${full ? this._fullSections(ids, { level, threshold, daysLow, usage, usageAttrs, levelAttrs, forecastAttrs, history, warnDays, notifications, askBags, canSetBags }) : ""}
      </ha-card>`;

    this._bind(ids, full, { low_threshold: threshold, warn_days: warnDays ?? 7 });
  }

  _button(key, icon, label, confirm) {
    const armed = this._armed === key;
    return `<button class="action${armed ? " armed" : ""}" type="button" data-key="${key}" data-confirm="${confirm ? 1 : 0}">
      <ha-icon icon="${icon}"></ha-icon>${esc(armed ? `${label}?` : label)}</button>`;
  }

  _fullSections(ids, d) {
    const t = this._lang;
    const states = this._hass.states;
    const stat = (label, value) =>
      `<div class="stat"><div class="stat-value">${value === undefined || value === "" ? "–" : esc(value)}</div><div class="stat-label">${esc(label)}</div></div>`;
    const date = text(states[ids.expected_low_date]);
    const daysEmpty = states[ids.days_until_low]?.attributes?.days_until_empty;
    const confidence = d.forecastAttrs.confidence ? t[`c_${d.forecastAttrs.confidence}`] : undefined;
    const stats = [
      stat(t.s_days_low, d.daysLow !== undefined ? this._fmt(d.daysLow) : undefined),
      stat(t.s_date, date ? this._date(`${date}T12:00:00`, { day: "numeric", month: "short" }) : undefined),
      stat(t.s_days_empty, Number.isFinite(daysEmpty) ? this._fmt(daysEmpty) : undefined),
      stat(t.s_usage, d.usage !== undefined ? `${this._fmt(d.usage, 1)}%` : undefined),
      stat(t.s_confidence, confidence),
    ];
    if (d.levelAttrs.capacity_kg) {
      stats.push(
        stat(t.s_remaining, Number.isFinite(d.levelAttrs.remaining_kg) ? `${this._fmt(d.levelAttrs.remaining_kg)} kg` : undefined),
        stat(t.s_bags, Number.isFinite(d.levelAttrs.bags_needed) ? `${d.levelAttrs.bags_needed} × ${this._fmt(d.levelAttrs.bag_kg, 1)} kg` : undefined),
        stat(t.s_month, Number.isFinite(d.usageAttrs.kg_per_month) ? `${this._fmt(d.usageAttrs.kg_per_month, 1)} kg` : undefined)
      );
      if (Number.isFinite(d.usageAttrs.yearly_cost)) {
        let cost = this._fmt(d.usageAttrs.yearly_cost);
        try {
          cost = Number(d.usageAttrs.yearly_cost).toLocaleString(this._locale, {
            style: "currency",
            currency: d.usageAttrs.currency || "EUR",
            maximumFractionDigits: 0,
          });
        } catch (err) {
          /* unknown currency code: keep the plain number */
        }
        stats.push(stat(t.s_cost, cost));
      }
    }

    const rows = d.history
      .map((r) => {
        const kg = Number.isFinite(r.added_kg) ? ` (${this._fmt(r.added_kg)} kg)` : "";
        return `<tr>
          <td>${esc(this._date(r.time, { day: "numeric", month: "short", year: "numeric" }))}</td>
          <td>${esc(this._fmt(r.before))}%</td>
          <td>${esc(this._fmt(r.after))}%</td>
          <td>+${esc(this._fmt(r.added))}%${esc(kg)}</td>
          <td>${r.lasted_days ? `${esc(this._fmt(r.lasted_days))} ${t.days_short}` : "–"}</td>
        </tr>`;
      })
      .join("");

    const bagKg = this._fmt(d.levelAttrs.bag_kg ?? 25, 1);
    const bagsPrompt = d.askBags
      ? `<div class="section prompt">
          <div class="prompt-text">
            <strong>${esc(t.bags_question(bagKg))}</strong>
            <span>${esc(t.bags_hint)}</span>
          </div>
          <span class="stepper">
            <button class="bag" type="button" data-bag="-0.25" aria-label="-0.25">−</button>
            <strong class="bags">${esc(this._fmt(this._bags, 2))}<small>${esc(this._fmt(this._bags * (d.levelAttrs.bag_kg ?? 25), 1))} kg</small></strong>
            <button class="bag" type="button" data-bag="0.25" aria-label="+0.25">+</button>
            <button class="action save" type="button">${esc(t.save)}</button>
          </span>
        </div>`
      : "";
    const stepper = (key, label, value, unit) => `
        <div class="threshold">
          <span>${esc(label)}</span>
          <span class="stepper">
            <button class="step" type="button" data-entity="${key}" data-step="-1" aria-label="-1">−</button>
            <strong>${esc(this._fmt(value))}${unit}</strong>
            <button class="step" type="button" data-entity="${key}" data-step="1" aria-label="+1">+</button>
          </span>
        </div>`;
    const muted = d.notifications === "off";

    return `
      ${bagsPrompt}
      <div class="section">
        <div class="section-title">${esc(t.h_forecast)}</div>
        <div class="stats">${stats.join("")}</div>
      </div>
      <div class="section">
        <div class="section-title">${esc(t.h_chart)}</div>
        ${this._chartSvg(d.threshold, d.level, d.daysLow, d.levelAttrs.chart)}
      </div>
      <div class="section">
        <div class="section-title">${esc(t.h_history)}</div>
        ${
          rows
            ? `<table><thead><tr><th>${esc(t.col_date)}</th><th>${esc(t.col_from)}</th><th>${esc(t.col_to)}</th><th>${esc(t.col_added)}</th><th>${esc(t.col_lasted)}</th></tr></thead><tbody>${rows}</tbody></table>`
            : `<div class="empty">${esc(t.no_refills)}</div>`
        }
        ${
          d.canSetBags && !d.askBags
            ? `<div class="threshold bags-row">
                <span>${esc(t.bags_last(this._date(d.history[0].time, { day: "numeric", month: "short" }), this._fmt(d.history[0].added)))}</span>
                <span class="stepper">
                  <button class="bag" type="button" data-bag="-0.25" aria-label="-0.25">−</button>
                  <strong class="bags">${esc(this._fmt(this._bags, 2))}<small>${esc(this._fmt(this._bags * (d.levelAttrs.bag_kg ?? 25), 1))} kg</small></strong>
                  <button class="bag" type="button" data-bag="0.25" aria-label="+0.25">+</button>
                  <button class="action save" type="button"${Number.isFinite(d.history[0].bags) && d.history[0].bags === this._bags ? " disabled" : ""}>${esc(Number.isFinite(d.history[0].bags) && d.history[0].bags === this._bags ? t.saved : t.save)}</button>
                </span>
              </div>`
            : ""
        }
      </div>
      <div class="section">
        <div class="section-title">${esc(t.h_settings)}</div>
        ${stepper("low_threshold", t.threshold, d.threshold, "%")}
        ${d.warnDays !== undefined ? stepper("warn_days", t.warn_days, d.warnDays, ` ${t.days_short}`) : ""}
        ${
          d.notifications
            ? `<div class="threshold">
                <span>${esc(t.notifications)}</span>
                <button class="toggle${muted ? "" : " on"}" type="button" role="switch" aria-checked="${muted ? "false" : "true"}" aria-label="${esc(t.notifications)}">
                  <span class="toggle-label">${esc(muted ? t.off : t.on)}</span><span class="knob-track"><span class="knob-dot"></span></span>
                </button>
              </div>`
            : ""
        }
        <div class="actions">
          ${this._button("mark_refilled", "mdi:check-circle-outline", t.mark, true)}
          ${this._button("test_notification", "mdi:message-badge-outline", t.test, false)}
          ${this._button("reset_forecast", "mdi:restart", t.reset, true)}
        </div>
        <div class="more">${esc(t.more)}</div>
      </div>`;
  }

  _bind(ids, full, values) {
    const wrap = this.shadowRoot.querySelector(".wrap");
    const open = () =>
      this._config.navigation_path && !full
        ? this._navigate(this._config.navigation_path)
        : this._moreInfo(ids.level);
    wrap.addEventListener("click", open);
    wrap.addEventListener("keydown", (ev) => {
      if (ev.key === "Enter" || ev.key === " ") {
        ev.preventDefault();
        open();
      }
    });

    for (const button of this.shadowRoot.querySelectorAll(".action[data-key]")) {
      button.addEventListener("keydown", (ev) => ev.stopPropagation());
      button.addEventListener("click", (ev) => {
        ev.stopPropagation();
        const key = button.dataset.key;
        if (button.dataset.confirm === "1" && this._armed !== key) {
          // First press arms the button, a second press within 4 s confirms.
          this._armed = key;
          clearTimeout(this._armTimer);
          this._armTimer = setTimeout(() => {
            this._armed = null;
            this._render();
          }, 4000);
          this._render();
          return;
        }
        clearTimeout(this._armTimer);
        this._armed = null;
        this._hass.callService("button", "press", { entity_id: ids[key] });
        this._render();
      });
    }

    for (const step of this.shadowRoot.querySelectorAll(".step")) {
      step.addEventListener("click", (ev) => {
        ev.stopPropagation();
        const key = step.dataset.entity;
        const max = key === "warn_days" ? 60 : 100;
        const value = Math.min(max, Math.max(0, Math.round(values[key]) + Number(step.dataset.step)));
        this._hass.callService("number", "set_value", { entity_id: ids[key], value });
      });
    }

    const toggle = this.shadowRoot.querySelector(".toggle");
    if (toggle) {
      toggle.addEventListener("click", (ev) => {
        ev.stopPropagation();
        const on = toggle.classList.contains("on");
        this._hass.callService("switch", on ? "turn_off" : "turn_on", { entity_id: ids.notifications });
      });
    }

    for (const bag of this.shadowRoot.querySelectorAll(".bag")) {
      bag.addEventListener("click", (ev) => {
        ev.stopPropagation();
        this._bags = Math.min(20, Math.max(0.25, this._bags + Number(bag.dataset.bag)));
        this._render();
      });
    }
    const save = this.shadowRoot.querySelector(".save");
    if (save) {
      save.addEventListener("click", (ev) => {
        ev.stopPropagation();
        this._hass.callService("number", "set_value", { entity_id: ids.bags_added, value: this._bags });
      });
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
        <rect class="head-unit" x="24" y="6" width="72" height="30" rx="8"></rect>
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
        box-sizing: border-box;
        padding: 16px;
        cursor: pointer;
        outline: none;
      }
      ha-card:not(.layout-full) .wrap { height: 100%; }
      .wrap:focus-visible { box-shadow: inset 0 0 0 2px var(--primary-color); border-radius: var(--ha-card-border-radius, 12px); }
      .tank { flex: 0 0 auto; width: 108px; }
      .layout-compact .tank { width: 64px; }
      svg { display: block; width: 100%; height: auto; }
      .cabinet { fill: var(--secondary-background-color, rgba(127,127,127,0.12)); stroke: var(--secondary-text-color); stroke-width: 3; stroke-opacity: 0.6; }
      .head-unit { fill: var(--secondary-text-color); opacity: 0.7; }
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
      .layout-compact .level { font-size: 30px; }
      .unit { font-size: 0.5em; font-weight: 500; margin-left: 2px; color: var(--secondary-text-color); }
      .forecast { display: flex; align-items: flex-start; gap: 8px; color: var(--primary-text-color); font-size: 14px; }
      .forecast ha-icon { --mdc-icon-size: 20px; color: var(--salt-tone); flex: 0 0 auto; }
      .forecast.muted { color: var(--secondary-text-color); }
      .forecast.muted ha-icon { color: var(--secondary-text-color); }
      .forecast.strong .forecast-main { font-weight: 600; }
      .forecast-main { line-height: 20px; }
      .forecast-sub { color: var(--secondary-text-color); font-size: 12px; }
      .details { display: flex; flex-wrap: wrap; gap: 4px 12px; color: var(--secondary-text-color); font-size: 12px; }
      .layout-compact .details { display: none; }
      .action {
        display: inline-flex; align-items: center; gap: 6px;
        padding: 6px 12px; border-radius: 999px; cursor: pointer;
        font: inherit; font-size: 13px; font-weight: 500;
        color: var(--primary-color); background: transparent;
        border: 1px solid var(--divider-color, rgba(127,127,127,0.4));
      }
      .info > .action { align-self: flex-start; margin-top: 2px; }
      .action ha-icon { --mdc-icon-size: 18px; }
      .action.armed { color: var(--text-primary-color, #fff); background: var(--primary-color); border-color: var(--primary-color); }
      .section { padding: 12px 16px 14px; border-top: 1px solid var(--divider-color, rgba(127,127,127,0.25)); }
      .section-title { font-size: 13px; font-weight: 600; color: var(--secondary-text-color); margin-bottom: 10px; }
      .stats { display: grid; grid-template-columns: repeat(auto-fill, minmax(104px, 1fr)); gap: 10px 12px; }
      .stat-value { font-size: 18px; font-weight: 600; color: var(--primary-text-color); line-height: 1.2; }
      .stat-label { font-size: 12px; color: var(--secondary-text-color); }
      .chart { width: 100%; height: auto; }
      .chart .grid { stroke: var(--divider-color, rgba(127,127,127,0.25)); stroke-width: 1; }
      .chart .axis { fill: var(--secondary-text-color); font-size: 9px; }
      .chart .line { fill: none; stroke: var(--salt-tone); stroke-width: 2; stroke-linejoin: round; }
      .chart .area { fill: var(--salt-tone); opacity: 0.12; }
      .chart .projection { fill: none; stroke: var(--salt-tone); stroke-width: 2; stroke-dasharray: 3 4; opacity: 0.8; }
      .chart .mark { stroke-width: 1.2; opacity: 0.6; }
      .chart .now { stroke: var(--secondary-text-color); stroke-width: 1; opacity: 0.5; }
      table { width: 100%; border-collapse: collapse; font-size: 13px; }
      th { text-align: left; font-weight: 500; color: var(--secondary-text-color); font-size: 12px; padding: 0 6px 6px 0; }
      td { padding: 5px 6px 5px 0; color: var(--primary-text-color); border-top: 1px solid var(--divider-color, rgba(127,127,127,0.18)); font-variant-numeric: tabular-nums; }
      .empty { color: var(--secondary-text-color); font-size: 13px; }
      .threshold { display: flex; align-items: center; justify-content: space-between; gap: 12px; font-size: 14px; color: var(--primary-text-color); }
      .stepper { display: inline-flex; align-items: center; gap: 10px; }
      .stepper strong { min-width: 44px; text-align: center; font-variant-numeric: tabular-nums; }
      .stepper .bags { display: inline-flex; flex-direction: column; line-height: 1.15; }
      .stepper .bags small { font-size: 11px; font-weight: 400; color: var(--secondary-text-color); }
      .step {
        width: 32px; height: 32px; border-radius: 50%; cursor: pointer;
        font: inherit; font-size: 18px; line-height: 1;
        color: var(--primary-color); background: transparent;
        border: 1px solid var(--divider-color, rgba(127,127,127,0.4));
      }
      .threshold + .threshold { margin-top: 10px; }
      .toggle {
        display: inline-flex; align-items: center; gap: 10px; cursor: pointer;
        font: inherit; font-size: 13px; color: var(--secondary-text-color);
        background: transparent; border: 0; padding: 4px 0;
      }
      .knob-track { position: relative; width: 38px; height: 22px; border-radius: 999px; background: var(--disabled-color, #9e9e9e); transition: background 0.15s; }
      .knob-dot { position: absolute; top: 3px; left: 3px; width: 16px; height: 16px; border-radius: 50%; background: #fff; transition: left 0.15s; }
      .toggle.on .knob-track { background: var(--primary-color); }
      .toggle.on .knob-dot { left: 19px; }
      .prompt { display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap; background: color-mix(in srgb, var(--primary-color) 10%, transparent); }
      .prompt-text { display: flex; flex-direction: column; gap: 2px; font-size: 14px; color: var(--primary-text-color); flex: 1 1 180px; }
      .prompt-text span { font-size: 12px; color: var(--secondary-text-color); }
      .bag {
        width: 32px; height: 32px; border-radius: 50%; cursor: pointer;
        font: inherit; font-size: 18px; line-height: 1;
        color: var(--primary-color); background: transparent;
        border: 1px solid var(--divider-color, rgba(127,127,127,0.4));
      }
      .save { color: var(--text-primary-color, #fff); background: var(--primary-color); border-color: var(--primary-color); }
      .save[disabled] { opacity: 0.5; cursor: default; }
      .bags-row { margin-top: 12px; flex-wrap: wrap; }
      .bags-row > span:first-child { flex: 1 1 180px; }
      .actions { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 12px; }
      .more { margin-top: 12px; font-size: 12px; color: var(--secondary-text-color); }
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
