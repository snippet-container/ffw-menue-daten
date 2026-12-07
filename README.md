# ffw-menue-daten

Rezeptdaten für die Menüplanung der FFW Burghasungen (App `ffw-menue`):
**Komponenten**, **Zutaten** und fertige **Menüs**. Die Daten werden direkt hier
im GitHub-Webeditor gepflegt. Bei jedem Push und in jedem Pull Request prüft sich
das Repo selbst.

## Aufbau

```
geraet.yaml              # Einschübe, Behälterarten, Vorheiz-/Umstell-/Anrichtzeit
zutaten.yaml             # Kategorien und alle Zutaten
komponenten/<id>.yaml    # eine Datei pro Komponente
menues.yaml              # fertige Menüs
schema/*.json            # JSON Schema je Dateiart (Regeln für die Prüfung)
scripts/validate.py      # die Prüfung
```

Ids bestehen aus Kleinbuchstaben, Ziffern und Unterstrich (z. B. `rosmarinkartoffeln`).
Der Dateiname einer Komponente ist immer `<id>.yaml`. Kommentare beginnen mit `#`.

## So lege ich eine neue Komponente an

1. **Zutaten prüfen:** Steht jede Zutat der Komponente in `zutaten.yaml`? Wenn nicht,
   dort zuerst eintragen (Datei öffnen, Stift-Symbol, neuen Eintrag unter `zutaten:`
   ergänzen).
2. Im Repo in den Ordner `komponenten` wechseln, oben rechts **Add file** →
   **Create new file**.
3. Als Dateiname `<id>.yaml` eingeben, z. B. `ofenkartoffeln.yaml`. Die id in der Datei
   muss genauso heißen.
4. Die Vorlage unten einfügen und die Werte anpassen. Nicht benötigte optionale
   Felder dürfen gelöscht werden.
5. **Commit changes…** wählen. Besser nicht direkt auf `main`, sondern
   **Create a new branch for this commit and start a pull request** – dann zeigt
   die Prüfung im Pull Request, ob alles stimmt, bevor es übernommen wird.
6. Im Pull Request unten auf die Prüfung warten (grüner Haken = in Ordnung, rotes Kreuz
   = Fehler, siehe „Was passiert bei einem Fehler?“). Erst bei grünem Haken
   **Merge pull request** drücken.

### Vorlage (eine Phase)

```yaml
id: ofenkartoffeln            # wie der Dateiname, ohne .yaml
name: Ofenkartoffeln
rolle: beilage                 # hauptgericht | beilage | gemuese | sosse | extra
zutaten:
  - zutat: kartoffeln             # id aus zutaten.yaml
    menge_pro_person: 200
    einheit: g                  # g | ml | stueck
garklima:
  betriebsart: kombi            # dampf | kombi | heissluft
  temperatur: [170, 180]        # °C, von–bis
  feuchte: null                 # optional, Prozent
garzeit: [20, 25]               # Minuten, von–bis
behaelter:
  art: blech                    # Behälterart aus geraet.yaml
  kapazitaet: 3000              # Menge je Behälter, in der Einheit der Hauptzutat (die erste Zutat)
tropft: false                   # tropft die Komponente (Tropfschale darunter)?
kerntemperatur: null            # °C, optional
ruhezeit: 0                     # Minuten
warmhaltbar: true
vorgaren_moeglich: false
regenerieren: null              # optional: {temperatur: [120, 130], zeit: [30, 40]}
passt_zu: []                    # optional: ids von Komponenten, die gut dazu passen
hinweise:                       # optional
  - Kartoffeln in Spalten schneiden und würzen
```

### Was bedeuten die Felder?

| Feld | Pflicht? | Bedeutung, erlaubte Werte, Standard |
| --- | --- | --- |
| `id` | ja | Kleinbuchstaben, Ziffern, Unterstrich; gleich wie der Dateiname |
| `name` | ja | Anzeigename |
| `rolle` | ja | `hauptgericht`, `beilage`, `gemuese`, `sosse` oder `extra` |
| `zutaten` | ja | mindestens eine Zutat: `zutat` (id aus `zutaten.yaml`), `menge_pro_person` (Zahl größer 0, höchstens 100000, auch 1.5), `einheit` (`g`, `ml`, `stueck`) |
| `garklima` | Form 1 | `betriebsart` (`dampf`, `kombi`, `heissluft`), `temperatur` `[von, bis]` in °C, optional `feuchte` (0–100 oder `null`) |
| `garzeit` | Form 1 | `[von, bis]` in Minuten |
| `phasen` | Form 2 | Liste mit mindestens zwei Phasen `{name, garklima, garzeit}` |
| `ohne_kombidaempfer` | Form 3 | `true`, wenn die Komponente nicht im Kombidämpfer zubereitet wird |
| `behaelter` | Form 1 und 2 | `art` (Behälterart aus `geraet.yaml`), `kapazitaet` (Zahl, höchstens 100000, in der Einheit der Hauptzutat (die erste Zutat in `zutaten`) je Behälter; mindestens 100 bei g und ml, mindestens 1 bei Stück – fängt Tippfehler wie 3 statt 3000 ab) |
| `tropft` | nein | `true`/`false`, Standard `false` |
| `kerntemperatur` | nein | ganze Zahl 0–100 in °C oder `null`, Standard `null` |
| `ruhezeit` | nein | Minuten, Standard `0` |
| `warmhaltbar` | ja | `true`/`false` |
| `vorgaren_moeglich` | nein | `true`/`false`, Standard `false`; nötig, wenn die Komponente am Vortag gegart werden soll |
| `regenerieren` | nein | `null` oder `{temperatur: [von, bis], zeit: [von, bis]}`; sonst gilt der Standard aus `geraet.yaml` |
| `passt_zu` | nein | Liste von Komponenten-ids als Empfehlung, Standard leer |
| `hinweise` | nein | Liste von Texten, Standard leer |

Ein Bereich wie `[25, 35]` besteht immer aus genau zwei ganzen Zahlen; von und bis
dürfen gleich sein (`[190, 190]`), „von“ darf aber nicht größer sein als „bis“.
Die Temperatur muss im Bereich der Betriebsart aus `geraet.yaml` liegen.

### Die drei Formen

Genau eine davon ist anzugeben.

**1. Eine Phase** – `garklima` und `garzeit` direkt in der Komponente (siehe Vorlage).
Beispiel `komponenten/rosmarinkartoffeln.yaml`:

```yaml
garklima:
  betriebsart: kombi
  temperatur: [180, 200]
garzeit: [25, 35]
behaelter:
  art: blech
  kapazitaet: 3000
```

**2. Mehrere Phasen** – statt `garklima` und `garzeit` eine Liste `phasen` mit
mindestens zwei Einträgen. Beispiel Krustenbraten:

```yaml
phasen:
  - name: Garen
    garklima: {betriebsart: kombi, temperatur: [160, 160]}
    garzeit: [120, 150]
  - name: Kruste
    garklima: {betriebsart: heissluft, temperatur: [230, 230]}
    garzeit: [15, 20]
behaelter:
  art: gn65
  kapazitaet: 4000
```

**3. Ohne Kombidämpfer** – kein `garklima`, keine `garzeit`, keine `phasen`, kein
`behaelter`. Beispiel Kräuterquark:

```yaml
id: kraeuterquark
name: Kräuterquark
rolle: sosse
zutaten:
  - zutat: quark
    menge_pro_person: 50
    einheit: g
ohne_kombidaempfer: true
warmhaltbar: false
hinweise:
  - Kräuter unterrühren, kalt stellen
```

## Was passiert bei einem Fehler?

- Die Prüfung wird rot: im Pull Request als rotes Kreuz, sonst im Reiter
  **Actions**. Dort den fehlgeschlagenen Lauf öffnen und den Schritt
  „Prüfung (make check)“ aufklappen.
- `scripts/check.sh` führt immer alle Schritte aus (zuerst die Prüfung der Daten,
  dann ruff und die Tests). Die Meldungen der Datenprüfung stehen deshalb vollständig
  am Anfang des Logs, auch wenn danach noch andere Schritte fehlschlagen.
- Jeder Fehler steht in einer eigenen Zeile im Format `datei: feld – text`, z. B.
  `komponenten/gulasch.yaml: garzeit – „von“ (150) ist größer als „bis“ (120)`.
  Listenplätze werden ab 1 gezählt: `zutaten[1]` ist die erste Zutat der Liste.
  Betrifft der Fehler die ganze Datei, steht dort `(Datei)`.
- Fehler beheben, erneut committen – die Prüfung läuft von selbst noch einmal.
- Die App übernimmt einen ungültigen Stand nicht, sondern arbeitet mit dem letzten
  gültigen weiter. Die Fehler zeigt dort die Seite „Rezeptdaten“.

## Lokal prüfen

```
scripts/check.sh              # ruff, Tests und Validierung (wie make check)
uv run scripts/validate.py    # nur die Daten prüfen
```
