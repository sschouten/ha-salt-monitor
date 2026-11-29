# Salt Monitor

[English](README.md)

Zoutprognose en bijvulregistratie voor waterontharders in Home Assistant.

Salt Monitor neemt een sensor die het zoutniveau als percentage geeft, leert hoe snel het zout opgaat en vertelt wanneer je moet bijvullen. Het werkt met een zelfbouwsensor (een ESPHome-voorbeeld zit erbij) of met een ontharder-integratie die al een niveau geeft.

Alles zit in deze ene repository: de integratie brengt zijn eigen dashboardkaart mee, dus je hoeft niets anders te installeren.

## Wat het doet

- **Eigen dashboardkaart.** Een zoutbak met niveau, status, bijvulprognose en drempel. Hij verschijnt vanzelf in de kaartkiezer, in het Nederlands of Engels.
- **Prognose.** Dagen tot het zout bijna op is, dagen tot leeg, verwachte bijvuldatum en verbruik per dag, uit een robuuste trend door de dagwaarden sinds de laatste keer bijvullen. Er komt pas een prognose als er genoeg consistente data is.
- **Bijvuldetectie.** Een stijging van het niveau die aanhoudt telt als bijvullen, start een nieuwe cyclus en wordt vastgelegd met de hoeveelheid en hoe lang de vorige vulling meeging. Een stijging die weer terugvalt (open deksel, verschoven zoutoppervlak) wordt genegeerd. Kleine bijvullingen markeer je met een knop.
- **Leert over bijvullingen heen.** Het verbruik van eerdere cycli wordt direct na het bijvullen gebruikt en daarna geleidelijk gemengd met de nieuwe cyclus, zodat de prognose niet elke keer een week wegvalt.
- **Uitschieters wegfilteren.** Het niveau is de mediaan van de laatste metingen, dus één foute ultrasone meting verandert niets en telt niet als bijvullen.
- **Meldingen.** Vooraf waarschuwen, zout bijna op (met een herhaalde herinnering), leeg, bijgevuld en niveausensor onbereikbaar. Maximaal twee meldingsacties (bijvoorbeeld WhatsApp en de mobiele app), in het Nederlands of Engels volgens de taal van Home Assistant.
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

Beide velden zijn keuzelijsten: bij de actie staan alle `notify.*`-acties en alle `*.send_message`-acties die jouw Home Assistant kent, bij het doel je notify-entiteiten. Je kunt ook zelf een waarde typen; zo vul je een WhatsApp-groeps-id in. De tweede actie en het tweede doel werken hetzelfde en zijn optioneel. Met de knop **Testmelding versturen** controleer je beide.

De overige instellingen staan onder **Configureren** bij de integratie:

| Instelling | Standaard | Betekenis |
| --- | --- | --- |
| Dagen data nodig voor een prognose | 7 | Korter is sneller maar minder betrouwbaar |
| Maximaal aantal dagen historie | 60 | Oudere metingen vervallen |
| Zoveel dagen vooraf waarschuwen | 7 | De vroege waarschuwing, één keer per vulling |
| Niveau dat als leeg telt | 5 % | Geeft de leeg-melding |
| Stijging die als bijvullen telt | 10 % | Kleinere bijvulling: gebruik de knop |
| Minuten dat een stijging moet aanhouden | 30 | 0 bevestigt direct |
| Opnieuw herinneren zolang het zout bijna op is | elke 3 dagen | 0 zet de herinnering uit |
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
| `sensor.salt_monitor_usage_per_day` | Verbruik in % per dag; attribuut `basis` is `measured`, `blended` of `previous_cycle` |
| `sensor.salt_monitor_forecast_status` | `Available`, `Learning`, `Low Salt`, `Insufficient Change`, `Confirming Refill` of `Waiting for Measurement` |
| `sensor.salt_monitor_forecast_details` | Toelichting, bijvoorbeeld `4 of 7 days collected` of `Based on 18 days of data` |
| `sensor.salt_monitor_forecast_confidence` | `Low`, `Medium` of `High`: op hoeveel data de prognose steunt |
| `sensor.salt_monitor_last_refill` | Tijdstip van de laatste bijvulling; attributen bevatten de hoeveelheid en de historie |
| `sensor.salt_monitor_days_since_refill` | Dagen sinds bijvullen |
| `sensor.salt_monitor_average_refill_interval` | Gemiddeld aantal dagen dat een vulling meegaat |
| `binary_sensor.salt_monitor_low_salt` | Aan als het niveau op of onder de drempel is |
| `binary_sensor.salt_monitor_sensor_problem` | Aan als de niveausensor te lang onbereikbaar is |
| `number.salt_monitor_low_threshold` | Drempel zout bijna op |
| `button.salt_monitor_mark_refilled` | Handmatig een nieuwe cyclus starten |
| `button.salt_monitor_reset_forecast` | Het geleerde verbruik vergeten |
| `button.salt_monitor_test_notification` | Testmelding versturen |

De status- en prognosewaarden zijn vaste Engelse teksten; de kaart vertaalt ze.

## Dashboard

De **Salt Monitor Card** wordt door de integratie geladen. Bewerk een dashboard, kies **Kaart toevoegen** en zoek op "Salt Monitor". Hij vindt zijn entiteiten zelf; heb je meer dan één Salt Monitor, dan kies je in de editor welke je wilt zien.

```yaml
type: custom:salt-monitor-card
```

| Optie | Standaard | Betekenis |
| --- | --- | --- |
| `device_id` | eerste Salt Monitor | Welke Salt Monitor je toont |
| `name` | Zoutniveau | Titel |
| `show_details` | `true` | Verbruik per dag en laatste bijvulling |
| `show_refill_button` | `false` | Knop om bijvullen te markeren; twee keer drukken om te bevestigen |
| `compact` | `false` | Kleinere weergave |
| `navigation_path` | *(leeg)* | View die opent bij tikken, bijvoorbeeld `/dashboard-zout/zout`; leeg opent het verloop van het niveau |

Tikken op de kaart opent het verloop van het niveau, of de view uit `navigation_path`. Zo kan een klein kaartje op je hoofddashboard naar de complete view hieronder leiden. Zie je de kaart niet direct na het installeren, ververs dan één keer je browser.

Voor een complete view (tab) met de kaart, prognose, bijvullingen en verloop plak je [`dashboards/salt-view.nl.yaml`](dashboards/salt-view.nl.yaml) of de Engelse [`dashboards/salt-view.yaml`](dashboards/salt-view.yaml).

De status- en prognose-entiteiten gebruiken dezelfde waarden als de SaltWatch-firmware, dus [saltwatch-card](https://github.com/thomasgregg/saltwatch-card) werkt ook met deze entiteiten als je die liever gebruikt.

## ESPHome-sensor

[`esphome/salt-level.yaml`](esphome/salt-level.yaml) is een D1 mini met een ultrasone sensor in het deksel van de zoutbak.

- **Kalibreren zonder flashen.** Vul de bak, sluit het deksel, wacht een paar minuten en druk op **Set Current Distance as Full**. Doe hetzelfde met **Set Current Distance as Empty** bij het laagste bruikbare niveau. Je kunt beide waarden ook intypen.
- **Geen verouderde niveaus.** Onmogelijke afstanden worden genegeerd en het niveau wordt onbekend als er 10 minuten geen geldige meting komt, zodat een kapotte sensor geen oude waarde blijft tonen.

Een andere kalibratie verschuift alle percentages. Druk daarna op **Prognose resetten**, zodat oude en nieuwe niveaus niet door elkaar lopen.

## Events

`salt_monitor_alert` wordt gegeven met `type` gelijk aan `forecast`, `low`, `low_reminder`, `empty`, `refill`, `sensor_unavailable` of `sensor_recovered`.

```yaml
triggers:
  - trigger: event
    event_type: salt_monitor_alert
    event_data:
      type: low
```

## Hoe de prognose werkt

Eén keer per uur wordt het gefilterde niveau opgeslagen, en elke dag met genoeg metingen wordt één dagwaarde (de mediaan van die dag). Het verbruik is een Theil-Sen-trend door de dagwaarden sinds de laatste bijvulling: de mediaan van de hellingen tussen alle paren dagen. Eén slechte dag, een verschoven deksel of de stapsgewijze daling door regeneraties heeft daardoor nauwelijks invloed. Een prognose vraagt 7 dagwaarden, een daling van minstens 2 procentpunt en metingen die de trend goed genoeg volgen; anders zegt de status waarom. Zijn er eerdere cycli, dan wordt hun verbruik meegewogen; na 21 dagen telt alleen de huidige cyclus. Dagen tot bijna op is de afstand tot de drempel gedeeld door het verbruik. Een ultrasone sensor meet de bovenkant van het zout, dus zoutbruggen of een scheef oppervlak zie je terug in het niveau; strijk het zout glad na het bijvullen voor het beste resultaat.

## Met dank aan

De prognose-aanpak (dagwaarden, robuuste trend, bevestiging van bijvullen, leren over cycli) en de entiteitstatussen volgen [SaltWatch](https://github.com/thomasgregg/saltwatch) van Thomas Gregg, dat hetzelfde doet op eigen hardware. Salt Monitor brengt het naar elke niveausensor in Home Assistant.

## Licentie

MIT
