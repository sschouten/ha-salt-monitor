# Changelog

## 0.2.2

- Card option `navigation_path`: tapping the card opens a view of your choice.
- Extended dashboard view: forecast with confidence, refill history table, settings and maintenance buttons.

## 0.2.1

- Card drawing is now a water softener cabinet filled with salt tablets.

## 0.2.0

- Own dashboard card (`custom:salt-monitor-card`), served and registered by the integration. No separate card repository needed.
- Notification action and target are dropdowns of what Home Assistant knows.
- Dashboard views use the new card.

## 0.1.0

First version.

- Forecast: days until low, days until empty, expected date, usage per day and a confidence level, from a Theil-Sen trend through daily values.
- Quality gates: no forecast without enough days, enough decline and consistent readings.
- Refill detection with a confirmation time and history, plus a button for manual refills.
- Usage learned from earlier cycles, blended with the current cycle.
- Median filtering of the level against outliers.
- Notifications through up to two actions, in English and Dutch, with a repeating low-salt reminder.
- Entities compatible with saltwatch-card.
- Dashboard view, single card and an ESPHome example sensor with calibration buttons and stale-reading protection.
