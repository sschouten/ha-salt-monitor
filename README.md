# Salt Monitor

[Nederlands](README.nl.md)

Salt level forecast and refill tracking for water softeners in Home Assistant.

Salt Monitor takes any sensor that reports the salt level as a percentage, learns how fast the salt is used and tells you when to refill. It works with a DIY ultrasonic sensor (an ESPHome example is included) or with a softener integration that already reports a level.

Everything is in this one repository: the integration brings its own dashboard card, so there is nothing else to install.

## What it does

- **Own dashboard card.** A tank with the level, status, refill forecast and low marker. It appears in the card picker by itself, in English or Dutch.
- **Forecast.** Days until the salt is low, days until empty, expected refill date and usage per day, from a robust trend through the daily levels since the last refill. No forecast is shown until there is enough consistent evidence.
- **Refill detection.** A rise in the level that lasts counts as a refill, starts a new cycle and is logged with the amount added and how long the previous fill lasted. A rise that falls back again (an open lid, a shifted salt surface) is ignored. Small top-ups can be marked with a button.
- **Learns across refills.** The usage of earlier cycles is reused right after a refill and then gradually blended with the new cycle, so the forecast does not disappear for a week after every refill.
- **Outlier filtering.** The level is the median of the last readings, so a single bad ultrasonic reading does not move the level or fake a refill.
- **Notifications.** A warning some days ahead, low salt (with a repeating reminder), empty, refill detected and level sensor unreachable. Up to two notification actions (for example WhatsApp plus the mobile app), in English or Dutch following the language of Home Assistant.
- **Events.** Every alert also fires `salt_monitor_alert` for your own automations.

## Installation

### HACS (custom repository)

1. HACS → three dots → **Custom repositories**.
2. Add `https://github.com/sschouten/ha-salt-monitor`, type **Integration**.
3. Install **Salt Monitor** and restart Home Assistant.
4. **Settings → Devices & services → Add integration → Salt Monitor**.

### Manual

Copy `custom_components/salt_monitor` to `/config/custom_components/salt_monitor` and restart Home Assistant.

## Setup

Pick the sensor that reports the salt level in % (0 to 100) and, optionally, where notifications go.

| Notification action | Notification target |
| --- | --- |
| `whatsapp.send_message` | `120363...@g.us` (group id) |
| `notify.mobile_app_iphone` | *(empty)* |
| `notify.send_message` | `notify.my_notifier` (entity) |

Both fields are dropdowns: the action list shows every `notify.*` action and every `*.send_message` action your Home Assistant knows, the target list shows your notify entities. You can also type a value, which is how you enter a WhatsApp group id. The second action and target work the same way and are optional. Use the **Send test notification** button to check both.

All other settings are under **Configure** on the integration:

| Setting | Default | Meaning |
| --- | --- | --- |
| Days of data needed before forecasting | 7 | Shorter is faster but less reliable |
| Maximum days of history used | 60 | Older samples are dropped |
| Warn this many days before salt is low | 7 | The early warning, sent once per fill |
| Level that counts as empty | 5 % | Triggers the empty alert |
| Rise that counts as a refill | 10 % | Smaller top-ups: use the button |
| Minutes a rise must last to count as a refill | 30 | 0 confirms at once |
| Remind again while salt stays low | every 3 days | 0 turns the reminder off |
| Readings used for smoothing | 5 | Median filter; use 1 for sensors that update rarely |
| Minutes unreachable before alerting | 30 | Level sensor health |

The low salt threshold is a number entity (`number.salt_monitor_low_threshold`, default 20 %) so it can be changed from a dashboard.

## Entities

| Entity | Description |
| --- | --- |
| `sensor.salt_monitor_level` | Filtered salt level in % |
| `sensor.salt_monitor_status` | `Good`, `Low Salt`, `Sensor Fault` or `Initializing` |
| `sensor.salt_monitor_days_until_low` | Days until the low threshold is reached |
| `sensor.salt_monitor_days_until_empty` | Days until 0 % |
| `sensor.salt_monitor_expected_low_date` | Date on which the threshold is expected to be reached |
| `sensor.salt_monitor_usage_per_day` | Usage in % per day; attribute `basis` is `measured`, `blended` or `previous_cycle` |
| `sensor.salt_monitor_forecast_status` | `Available`, `Learning`, `Low Salt`, `Insufficient Change`, `Confirming Refill` or `Waiting for Measurement` |
| `sensor.salt_monitor_forecast_details` | Explanation, for example `4 of 7 days collected` or `Based on 18 days of data` |
| `sensor.salt_monitor_forecast_confidence` | `Low`, `Medium` or `High`: how much evidence the forecast rests on |
| `sensor.salt_monitor_last_refill` | Time of the last refill; attributes hold the amount and the history |
| `sensor.salt_monitor_days_since_refill` | Days since the last refill |
| `sensor.salt_monitor_average_refill_interval` | Average number of days a fill lasts |
| `binary_sensor.salt_monitor_low_salt` | On when the level is at or below the threshold |
| `binary_sensor.salt_monitor_sensor_problem` | On when the level sensor has been unreachable too long |
| `number.salt_monitor_low_threshold` | Low salt threshold |
| `button.salt_monitor_mark_refilled` | Start a new cycle by hand |
| `button.salt_monitor_reset_forecast` | Forget the learned usage |
| `button.salt_monitor_test_notification` | Send a test notification |

The status and forecast states are fixed English texts; the card translates them.

## Dashboard

The **Salt Monitor Card** is loaded by the integration. Edit a dashboard, choose **Add card** and search for "Salt Monitor". It finds its entities by itself; with more than one Salt Monitor you pick the one to show in the editor.

```yaml
type: custom:salt-monitor-card
```

| Option | Default | Meaning |
| --- | --- | --- |
| `device_id` | first Salt Monitor | Which Salt Monitor to show |
| `name` | Salt level | Title |
| `show_details` | `true` | Usage per day and last refill |
| `show_refill_button` | `false` | Button to mark a refill; press twice to confirm |
| `compact` | `false` | Smaller layout |
| `navigation_path` | *(empty)* | View to open on tap, for example `/dashboard-salt/salt`; empty opens the level history |

Tapping the card opens the history of the level, or the view set in `navigation_path`. That way a small card on your main dashboard can lead to the complete view below. If the card does not show up right after installing, refresh the browser once.

For a complete view (tab) with the card, forecast, refills and history, paste [`dashboards/salt-view.yaml`](dashboards/salt-view.yaml) or the Dutch [`dashboards/salt-view.nl.yaml`](dashboards/salt-view.nl.yaml).

The status and forecast entities use the same states as the SaltWatch firmware, so [saltwatch-card](https://github.com/thomasgregg/saltwatch-card) also works with these entities if you prefer it.

## ESPHome sensor

[`esphome/salt-level.yaml`](esphome/salt-level.yaml) is a D1 mini with an ultrasonic sensor in the lid of the salt tank.

- **Calibration without reflashing.** Fill the tank, close the lid, wait a few minutes and press **Set Current Distance as Full**. Do the same with **Set Current Distance as Empty** at the lowest useful level. Both values can also be typed in.
- **No stale levels.** Impossible distances are ignored and the level becomes unknown when no valid reading arrives for 10 minutes, so a failed sensor cannot keep showing an old value.

Changing the calibration shifts all percentages. Press **Reset forecast** afterwards so old and new levels are not mixed.

## Events

`salt_monitor_alert` is fired with `type` set to `forecast`, `low`, `low_reminder`, `empty`, `refill`, `sensor_unavailable` or `sensor_recovered`.

```yaml
triggers:
  - trigger: event
    event_type: salt_monitor_alert
    event_data:
      type: low
```

## How the forecast works

Once an hour the filtered level is stored, and each day with enough samples becomes one daily value (the median of that day). The usage is a Theil-Sen trend through the daily values since the last refill: the median of the slopes between all pairs of days. One bad day, a shifted lid or the stepwise drop of regenerations therefore barely moves it. A forecast needs 7 daily values, a drop of at least 2 points and readings that follow the trend closely enough; otherwise the status says why. When earlier cycles exist, their usage is blended in, with the current cycle taking over fully after 21 days. Days until low is the distance to the threshold divided by the usage. An ultrasonic sensor measures the top of the salt, so salt bridges or an uneven surface show up in the level; stir or level the salt after refilling for the best result.

## Credits

The forecast approach (daily values, robust trend, refill confirmation, learning across cycles) and the entity states follow [SaltWatch](https://github.com/thomasgregg/saltwatch) by Thomas Gregg, which does the same on dedicated hardware. Salt Monitor brings it to any level sensor in Home Assistant.

## License

MIT
