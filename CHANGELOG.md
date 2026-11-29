# Changelog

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
