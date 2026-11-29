# Salt Monitor

[English](README.md)

Zoutprognose en bijvulregistratie voor waterontharders in Home Assistant.

Salt Monitor neemt een sensor die het zoutniveau als percentage geeft, leert hoe snel het zout opgaat en vertelt wanneer je moet bijvullen. Het werkt met een zelfbouwsensor (een ESPHome-pakket zit erbij) of met een ontharder-integratie die al een niveau geeft.

Alles zit in deze ene repository: de integratie brengt zijn eigen dashboardkaart mee, dus je hoeft niets anders te installeren.

## Wat het doet

- **Eigen dashboardkaart.** Een ontharder met het zoutniveau, de status en de bijvulprognose. In de uitgebreide weergave toont dezelfde kaart ook een grafiek, de bijvulhistorie en de instellingen.
- **Prognose, vanaf dag één.** Dagen tot het zout bijna op is, de verwachte bijvuldatum en het verbruik per dag, uit een robuuste trend door de dagwaarden sinds de laatste keer bijvullen. Bij het toevoegen leest de integratie de historie van je niveausensor in, dus met een paar weken historie heb je meteen een prognose en je eerdere bijvullingen.
- **Geen prognose op dun bewijs.** Zonder genoeg consistente data zegt de status waarom.
- **Bijvuldetectie.** Een stijging van het niveau telt als bijvullen zodra de metingen vijf minuten stabiel zijn, dus kort nadat het deksel er weer op zit. Een stijging die weer terugvalt (open deksel) wordt genegeerd. Elke bijvulling wordt vastgelegd met de hoeveelheid en hoe lang de vorige vulling meeging. Kleine bijvullingen markeer je met een knop.
- **Leert over vullingen heen.** Het verbruik van eerdere vullingen wordt direct na het bijvullen gebruikt en daarna geleidelijk gemengd met de nieuwe.
- **Zoutbrug-detectie.** Met een watermeter: als er water verbruikt blijft worden maar het zoutniveau niet zakt, is het zout waarschijnlijk samengeklonterd of regenereert de ontharder niet meer.
- **Kilo's en kosten.** Kilo's over, verbruik per maand, hoeveel zakken erbij passen en de kosten per jaar. Je hoeft de inhoud van je bak niet te weten: na het bijvullen vraagt de kaart hoeveel zakken je erin deed en rekent het uit.
- **Meldingen.** Vooraf waarschuwen, bijna op met een herhaalde herinnering, leeg, bijgevuld, zoutbrug, sensor onbereikbaar en een maandoverzicht. Naar zoveel doelen als je wilt, in het Nederlands of Engels.
- **Knop Bijgevuld in de melding.** In de mobiele app heeft de melding een knop die het bijvullen markeert.
- **Boodschappenlijst.** Zet "Zout kopen voor de waterontharder" op een to-do-lijst als het zout bijna op raakt.
- **Rekening met vakantie.** De prognose pauzeert als er langer dan een dag niemand thuis is. Dit gebruikt de thuiszone van Home Assistant zelf, dus je hoeft niets in te stellen.

## Installatie

1. HACS → drie puntjes → **Custom repositories** → voeg `https://github.com/sschouten/ha-salt-monitor` toe, type **Integration**.
2. Installeer **Salt Monitor** en herstart Home Assistant.
3. **Instellingen → Apparaten & diensten → Integratie toevoegen → Salt Monitor**.

Handmatig: kopieer `custom_components/salt_monitor` naar `/config/custom_components/salt_monitor` en herstart.

## Instellen

Het eerste scherm vraagt drie dingen:

| Veld | Wat je invult |
| --- | --- |
| Naam | Laten staan, of de naam van je ontharder |
| Zoutniveausensor (%) | Al ingevuld als er een sensor is die op een zoutniveau lijkt |
| Meldingen sturen naar | Kies notify-entiteiten en notify-acties uit de lijst; optioneel |

Wil je via een andere actie melden, typ dan in datzelfde veld de actie gevolgd door het doel:

```
whatsapp.send_message 1203630000000@g.us
telegram_bot.send_message 123456789
```

Al het andere is optioneel en staat onder **Configureren**:

| Onderdeel | Instellingen |
| --- | --- |
| Meldingen | Doelen, één lijst met de meldingen die je wilt, het herinneringsinterval (standaard elke 3 dagen) |
| Kilo's en kosten | Zakgewicht (standaard 25 kg), prijs per zak, en het zout in een volle bak als je dat liever intypt dan laat leren |
| Watermeter, aanwezigheid en boodschappenlijst | Watermeter en liters zonder daling voor een zoutbrug-waarschuwing (standaard 4000 L), pauzeren als er niemand thuis is (aan), to-do-lijst. Een gevonden watermeter en boodschappenlijst zijn al ingevuld |
| Geavanceerd | Dagen nodig voor een prognose (7), leeg-niveau (5 %), stijging voor bijvullen (10 %) en langste bevestigingstijd (30 min), afvlakking (5), sensormarge (30 min) |

## Dashboardkaart

Bewerk een dashboard, kies **Kaart toevoegen** en zoek op "Salt Monitor". De kaart vindt zijn entiteiten zelf. Zie je hem niet direct na het installeren, ververs dan één keer je browser.

```yaml
type: custom:salt-monitor-card
layout: full
```

| Optie | Standaard | Betekenis |
| --- | --- | --- |
| `layout` | `normal` | `compact`, `normal`, of `full` voor alles in één kaart |
| `device_id` | eerste Salt Monitor | Welke Salt Monitor je toont |
| `name` | Zoutniveau | Titel |
| `show_details` | `true` | Verbruik per dag en laatste bijvulling |
| `show_refill_button` | `false` | Knop Bijgevuld in de compacte en normale weergave; twee keer drukken om te bevestigen |
| `navigation_path` | *(leeg)* | View die opent bij tikken; leeg opent het verloop van het niveau |

Een gangbare opzet is een `compact` kaartje op je hoofddashboard met `navigation_path` naar een view met de `full` kaart.

De uitgebreide kaart bevat ook de dagelijkse instellingen: de drempel, hoeveel dagen vooraf je gewaarschuwd wordt, een schakelaar die alle meldingen stilzet, en de vraag hoeveel zakken erin gingen na het bijvullen.

## Entiteiten

Standaard aan:

| Entiteit | Omschrijving |
| --- | --- |
| `sensor.salt_monitor_level` | Gefilterd zoutniveau in %; de attributen bevatten de kilo's als je een inhoud hebt ingesteld |
| `sensor.salt_monitor_status` | Goed, bijna op, mogelijk zoutbrug, sensorstoring of opstarten |
| `sensor.salt_monitor_days_until_low` | Dagen tot de drempel; attribuut `days_until_empty` |
| `sensor.salt_monitor_expected_low_date` | Datum waarop de drempel naar verwachting wordt bereikt |
| `sensor.salt_monitor_usage_per_day` | Verbruik in % per dag |
| `sensor.salt_monitor_forecast_status` | Beschikbaar, aan het leren, gepauzeerd enzovoort; de attributen zeggen waarom |
| `sensor.salt_monitor_last_refill` | Tijdstip van de laatste bijvulling; attribuut `history` bevat de laatste tien |
| `binary_sensor.salt_monitor_low_salt` | Aan als het niveau op of onder de drempel is |
| `binary_sensor.salt_monitor_sensor_problem` | Aan als de niveausensor te lang onbereikbaar is |
| `number.salt_monitor_low_threshold` | Drempel zout bijna op, standaard 20 % |
| `number.salt_monitor_warn_days` | Hoeveel dagen vooraf de waarschuwing komt, standaard 7 |
| `number.salt_monitor_bags_added` | Zakken bij de laatste bijvulling; hieruit wordt de inhoud van de bak geleerd |
| `switch.salt_monitor_notifications` | Uit zet alle meldingen stil; de events blijven komen |
| `button.salt_monitor_mark_refilled` | Handmatig een nieuwe vulling starten |
| `button.salt_monitor_reset_forecast` | Het geleerde verbruik vergeten |
| `button.salt_monitor_test_notification` | Testmelding versturen |

Worden aangemaakt als je ze instelt:

| Entiteit | Vereist |
| --- | --- |
| `sensor.salt_monitor_remaining`, `..._usage_per_month`, `..._bags_needed` | Inhoud van de bak in kg, ingetypt of geleerd uit een aantal zakken |
| `sensor.salt_monitor_yearly_cost` | Inhoud van de bak en prijs per zak |
| `binary_sensor.salt_monitor_salt_bridge`, `sensor.salt_monitor_water_since_level_drop`, `sensor.salt_monitor_usage_per_m3` | Watermeter |

Standaard uit; zet ze aan op de apparaatpagina als je ze wilt: dagen tot leeg, dagen sinds bijvullen, gemiddeld bijvulinterval, betrouwbaarheid, toelichting en prognosemetingen.

## ESPHome-sensor

[`esphome/salt-level.yaml`](esphome/salt-level.yaml) is een D1 mini met een ultrasone sensor in het deksel van de zoutbak. Het meetgedeelte is een pakket dat ESPHome uit deze repository haalt, dus je eigen bestand blijft kort en verbeteringen komen mee met een gewone installatie.

- **Kalibreren zonder flashen.** Vul de bak, sluit het deksel, wacht een paar minuten en druk op **Set Current Distance as Full**. Doe hetzelfde met **Set Current Distance as Empty** bij het laagste bruikbare niveau.
- **Geen verouderde niveaus.** Onmogelijke afstanden worden genegeerd en het niveau wordt onbekend als er 10 minuten geen geldige meting komt.

Een andere kalibratie verschuift alle percentages. Druk daarna op **Prognose resetten**, zodat oude en nieuwe niveaus niet door elkaar lopen.

## Events

`salt_monitor_alert` wordt gegeven met `type` gelijk aan `forecast`, `low`, `low_reminder`, `empty`, `refill`, `salt_bridge`, `sensor_unavailable`, `sensor_recovered` of `monthly_summary`.

```yaml
triggers:
  - trigger: event
    event_type: salt_monitor_alert
    event_data:
      type: low
```

## Hoe de prognose werkt

Eén keer per uur wordt het gefilterde niveau opgeslagen, en elke dag met genoeg metingen wordt één dagwaarde (de mediaan van die dag). Het verbruik is een Theil-Sen-trend door de dagwaarden sinds de laatste bijvulling: de mediaan van de hellingen tussen alle paren dagen. Eén slechte dag, een verschoven deksel of de stapsgewijze daling door regeneraties heeft daardoor nauwelijks invloed. Een prognose vraagt 7 dagwaarden, een daling van minstens 2 procentpunt en metingen die de trend goed genoeg volgen; anders zegt de status waarom. Zijn er eerdere vullingen, dan wordt hun verbruik meegewogen; na 21 dagen telt alleen de huidige. Tijd op vakantie telt niet mee in de trend.

Een ultrasone sensor meet de bovenkant van het zout, dus een scheef oppervlak zie je terug in het niveau; strijk het zout glad na het bijvullen voor het beste resultaat.

## Upgraden

Vanaf 0.3: de meldingsschakelaars zijn één lijst geworden en de waarschuwingsdagen een number-entiteit; beide worden automatisch omgezet.

Vanaf 0.2:

- De twee velden voor meldingsactie en -doel zijn één lijst geworden; je instellingen worden automatisch omgezet.
- Status en prognose zijn nu vertaalde waarden (`good`, `low`, `available`, `learning`, ...) in plaats van vaste Engelse teksten. Automations die deze waarden vergelijken hebben de nieuwe waarden nodig. De entiteiten doen de SaltWatch-firmware niet meer na, dus saltwatch-card wordt niet meer ondersteund; gebruik de meegeleverde kaart.

## Met dank aan

De prognose-aanpak (dagwaarden, robuuste trend, bevestiging van bijvullen, leren over vullingen) volgt [SaltWatch](https://github.com/thomasgregg/saltwatch) van Thomas Gregg, dat hetzelfde doet op eigen hardware. Salt Monitor brengt het naar elke niveausensor in Home Assistant.

## Licentie

MIT
