# Salt Monitor

[English](README.md)

Zoutprognose en bijvulregistratie voor waterontharders in Home Assistant.

Salt Monitor neemt een sensor die het zoutniveau als percentage geeft, leert hoe snel het zout opgaat en vertelt wanneer je moet bijvullen. Het werkt met een zelfbouwsensor (een ESPHome-voorbeeld zit erbij) of met een ontharder-integratie die al een niveau geeft.

Het is gemaakt voor [saltwatch-card](https://github.com/thomasgregg/saltwatch-card): de entiteiten gebruiken dezelfde statussen als de SaltWatch-firmware, dus de kaart toont niveau, status en prognose zonder extra templates.

## Wat het doet

- **Prognose.** Dagen tot het zout bijna op is, dagen tot leeg, verwachte bijvuldatum en verbruik per dag, uit een trendlijn door de uurwaarden sinds de laatste keer bijvullen.
- **Bijvuldetectie.** Een stijging van het niveau telt als bijvullen, start een nieuwe cyclus en wordt vastgelegd met de hoeveelheid en hoe lang de vorige vulling meeging. Kleine bijvullingen markeer je met een knop.
- **Direct weer een prognose na bijvullen.** Het verbruik van de vorige cyclus wordt gebruikt tot de nieuwe cyclus genoeg data heeft.
- **Uitschieters wegfilteren.** Het niveau is de mediaan van de laatste metingen, dus één foute ultrasone meting verandert niets en telt niet als bijvullen.
- **Meldingen.** Vooraf waarschuwen, zout bijna op, leeg, bijgevuld en niveausensor onbereikbaar. Maximaal twee meldingsacties (bijvoorbeeld WhatsApp en de mobiele app), in het Nederlands of Engels volgens de taal van Home Assistant.
- **Events.** Elke melding geeft ook het event `salt_monitor_alert` voor eigen automations.

## Installatie

### HACS (custom repository)

1. HACS → drie puntjes → **Custom repositories**.
2. Voeg `https://github.com/sschouten/ha-salt-monitor` toe, type **Integration**.
3. Installeer **Salt Monitor** en herstart Home Assistant.
4. **Instellingen → Apparaten & diensten → Integratie toevoegen → Salt Monitor**.

### Handmatig

Kopieer `custom_components/salt_monitor` naar `/config/custom_components/salt_monitor` en herstart Home Assistant.

## Instellen

Kies de sensor die het zoutniveau in % (0 tot 100) geeft en, als je wilt, waar meldingen heen gaan.

| Meldingsactie | Meldingsdoel |
| --- | --- |
| `whatsapp.send_message` | `120363...@g.us` (groeps-id) |
| `notify.mobile_app_iphone` | *(leeg)* |
| `notify.send_message` | `notify.mijn_notifier` (entiteit) |

De tweede actie en het tweede doel werken hetzelfde en zijn optioneel. Met de knop **Testmelding versturen** controleer je beide.

De overige instellingen staan onder **Configureren** bij de integratie:

| Instelling | Standaard | Betekenis |
| --- | --- | --- |
| Dagen data nodig voor een prognose | 7 | Korter is sneller maar minder betrouwbaar |
| Maximaal aantal dagen historie | 60 | Oudere metingen vervallen |
| Zoveel dagen vooraf waarschuwen | 7 | De vroege waarschuwing, één keer per vulling |
| Niveau dat als leeg telt | 5 % | Geeft de leeg-melding |
| Stijging die als bijvullen telt | 10 % | Kleinere bijvulling: gebruik de knop |
| Aantal metingen voor afvlakking | 5 | Mediaanfilter; gebruik 1 bij sensoren die zelden updaten |
| Minuten onbereikbaar voor een melding | 30 | Gezondheid van de niveausensor |

De drempel voor "bijna op" is een number-entiteit (`number.salt_monitor_low_threshold`, standaard 20 %), zodat je hem vanaf een dashboard kunt aanpassen.

## Entiteiten

| Entiteit | Omschrijving |
| --- | --- |
| `sensor.salt_monitor_level` | Gefilterd zoutniveau in % |
| `sensor.salt_monitor_status` | `Good`, `Low Salt`, `Sensor Fault` of `Initializing` |
| `sensor.salt_monitor_days_until_low` | Dagen tot de drempel is bereikt |
| `sensor.salt_monitor_days_until_empty` | Dagen tot 0 % |
| `sensor.salt_monitor_expected_low_date` | Datum waarop de drempel naar verwachting wordt bereikt |
| `sensor.salt_monitor_usage_per_day` | Verbruik in % per dag; attribuut `basis` is `measured` of `previous_cycle` |
| `sensor.salt_monitor_forecast_status` | `Available`, `Learning`, `Low Salt`, `Insufficient Change`, `Confirming Refill` of `Waiting for Measurement` |
| `sensor.salt_monitor_forecast_details` | Waarom er nog geen prognose is, bijvoorbeeld `4 of 7 days collected` |
| `sensor.salt_monitor_last_refill` | Tijdstip van de laatste bijvulling; attributen bevatten de hoeveelheid en de historie |
| `sensor.salt_monitor_days_since_refill` | Dagen sinds bijvullen |
| `sensor.salt_monitor_average_refill_interval` | Gemiddeld aantal dagen dat een vulling meegaat |
| `binary_sensor.salt_monitor_low_salt` | Aan als het niveau op of onder de drempel is |
| `binary_sensor.salt_monitor_sensor_problem` | Aan als de niveausensor te lang onbereikbaar is |
| `number.salt_monitor_low_threshold` | Drempel zout bijna op |
| `button.salt_monitor_mark_refilled` | Handmatig een nieuwe cyclus starten |
| `button.salt_monitor_reset_forecast` | Het geleerde verbruik vergeten |
| `button.salt_monitor_test_notification` | Testmelding versturen |

De status- en prognosewaarden zijn bewust Engels: saltwatch-card leest precies deze teksten en vertaalt ze zelf.

## Dashboard

Installeer [saltwatch-card](https://github.com/thomasgregg/saltwatch-card) via HACS (custom repository, type **Dashboard**). Gebruik daarna een van deze:

- [`dashboards/salt-card.yaml`](dashboards/salt-card.yaml): de losse kaart, om overal te plakken.
- [`dashboards/salt-view.nl.yaml`](dashboards/salt-view.nl.yaml): een complete view (tab) met de kaart, prognose, bijvullingen en verloop. De Engelse versie is [`dashboards/salt-view.yaml`](dashboards/salt-view.yaml).

## ESPHome-sensor

[`esphome/salt-level.yaml`](esphome/salt-level.yaml) is een D1 mini met een ultrasone sensor in het deksel van de zoutbak. De afstanden voor vol en leeg zijn number-entiteiten, dus kalibreren kan zonder opnieuw te flashen.

## Events

`salt_monitor_alert` wordt gegeven met `type` gelijk aan `forecast`, `low`, `empty`, `refill`, `sensor_unavailable` of `sensor_recovered`.

```yaml
triggers:
  - trigger: event
    event_type: salt_monitor_alert
    event_data:
      type: low
```

## Hoe de prognose werkt

Eén keer per uur wordt het gefilterde niveau opgeslagen. Het verbruik is de helling van een kleinste-kwadratenlijn door de metingen sinds de laatste bijvulling; dat gaat goed om met de stapsgewijze daling door regeneraties en met sensorruis. Dagen tot bijna op is de afstand tot de drempel gedeeld door dat verbruik. Een ultrasone sensor meet de bovenkant van het zout, dus zoutbruggen of een scheef oppervlak zie je terug in het niveau; strijk het zout glad na het bijvullen voor het beste resultaat.

## Licentie

MIT
