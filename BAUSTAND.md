# BAUSTAND vorziehkauf-demo (Session bau-vorziehkauf2, 2026-12-07)

Stück 3 der Seite „Handel und Filiale“. Präfix `vzk_`, Port 11253. **Stand: lokal gebaut.** Nichts committet (nur `git init -b main` aus dem Gerüst), nichts gepusht, kein Repo angelegt, nichts deployt,
kein Docker, kein Linux-Check, kein Browser-Lauf. Keine Änderung außerhalb dieses Ordners (außer `handel-planung\BAU_vorziehkauf.md`).

## Fertig / fehlt

| Teil | Stand |
|---|---|
| Modelle `vzk_model.py` (Tabellen, beste Politik, Ereignisstudie, Bilanz), `vzk_sim.py` (gepaarte Simulation), `vzk_store.py` (Filiale), `vzk_pack.py` (Großpackung), `vzk_rng.py` (SplitMix64) | fertig (vom Vorgänger `bau-vorziehkauf`, unverändert übernommen) |
| Gefrorene Dateien `vzk_tab_{abbau,zufall,filiale,grosspackung,stueckgrenze}.json` mit Erzeuger `vzk_tabellen.py` + `tools/vzk_make_tabellen.py` (`--check`) | fertig; **eine Korrektur** (siehe unten): `vzk_tab_abbau.json` neu erzeugt (NaN → null) |
| Konstanten, Presets (9, Voreinstellung „Verbrauch fest“), Layout, Auswertung mit reinen Verdikt-Funktionen, Visualisierung, Texte, App (vier Ansichten, Kernfragen, drei Expander, Footer) | fertig |
| Kein Regler „Markenwechsel“, nur erklärender Absatz (`vzk_texts.MARKENWECHSEL`, in der Ansicht „Aktion und Loch“) | fertig (Entscheidung des Nutzers 2026-12-06) |
| Absatz § 11 PAngV (Lesestufe T, kein Rechtsrat) im Tab „Grenzen und Literatur“ | fertig |
| Tests: Handbeispiele, Orakel, Eigenschaften, Randfälle, Verdikte, Presets, Layout, AppTest, Footer, Laufzeit-Importe, gefrorene Tabellen, `modul_frisch`, Zufallsgenerator | fertig (vom Vorgänger) |
| `tests/test_claims.py` (Zahl → Test, README gegen Rechnung) | **neu in dieser Session** |
| Smoke-Test | `add_smoke_test.py --force` lief und schrieb `tests/test_app_smoke.py`; **ich habe die Datei wieder gelöscht**: die Vorlage sucht `st.slider` in der Standardansicht, die App benutzt dort nur `st.select_slider` (Test „keine Slider gefunden“, kein Fehler der App). Den Zweck erfüllt das eigene `tests/test_app.py` (21 Tests: jede Ansicht lädt, jeder Regler an seinen Grenzen, Worst-Case, Buttons). `portfolio_audit.py` meldet die Abweichung von der Vorlage vermutlich als Hinweis |
| README | **neu geschrieben** (vorher Gerüst mit 8 TODO-Marken), alle Pflichtabschnitte, keine TODO-Marke |
| Footer | steht im Standardtext des Gerüsts (Startseite, Über mich, Interaktive Demos); `set_demo_footer.py` kann die Fall-Demo-Fassung (Link auf die Themenseite) erst setzen, wenn die Demo in `demo_registry.py` steht: das ist eine Website-Änderung und gehört zur Einbindung |
| Website-Einbindung, Erklärseite, `claim_review.py`, Linux-Check, Browser-Check, Push, Deploy | **nicht Teil des Auftrags, offen** |

## Tests (Test-venv, OMP_NUM_THREADS=1)

**245 Tests, alle grün** (Orakel 62 in `test_oracle_vorziehkauf.py`, Handbeispiele 7 in `test_handbeispiele.py`, Zahl → Test 29 in `test_claims.py`, Rest: Verdikte 22, Layout 36, App 21, Randfälle 14, Eigenschaften 10, Presets 9, gefrorene Tabellen 12, `modul_frisch` 15, Zufall 5, Footer 2, Laufzeit-Importe 1).
Vollständiger Lauf 245 s (ein Rechenkern). Lauf der Bestandsaufnahme (vor meinen Änderungen): 214 grün, 2 rot (NaN, siehe unten). Danach ergänzt: 29 Claims-Tests, Smoke-Vorlage geprüft und wieder entfernt.
Gefrorene Dateien neu gerechnet: `filiale`, `grosspackung`, `stueckgrenze` mit `--check` gleich; `abbau` und `zufall` neu geschrieben (nur NaN → null verändert, `zufall --check` danach gleich).
`text_lint --strict`: 0 Treffer; `readme_links --offline`: 0 Treffer; `readme_test_counts check`: ok; keine TODO-Marke in README, App und Modulen.

## Korrekturen an vorhandenen Dateien (begründet)

1. **`vzk_tab_abbau.json` und `vzk_tab_zufall.json` enthielten `NaN`** (Abbau ohne Mehrabsatz, ε = 5,75 in der Schwellenreihe: U = 0, Abbau nicht definiert). `NaN` ist kein gültiges JSON und riss
   `test_keine_nan_und_keine_unendlichen_werte_in_den_dateien` sowie `test_schwelle_und_gewinn_zeilen_gleich_live_rechnung` (die beiden einzigen roten Tests der Bestandsaufnahme).
   Änderung: `vzk_tabellen.tab_abbau` schreibt `null`, `vzk_frozen.schwelle_ergebnis` überspringt `null`, `test_frozen` erwartet dort `nan` aus der Live-Rechnung; Datei neu erzeugt
   (`tools/vzk_make_tabellen.py abbau`). Alle übrigen Zahlen der Datei sind unverändert (Vergleich mit der Sicherung vor dem Lauf siehe unten).
2. Zwei ungenutzte Importe in `tests/test_edge_cases.py` entfernt (`pytest`); `vzk_texts`/`vzk_frozen`/`vzk_evaluation` sonst nicht angefasst.

## Kernzahlen gegen Plan (Neumessung mit dem Code der Demo; es gilt die Neumessung)

Haushaltsrechnung exakt: Plan und Neumessung stimmen überein. Wo Zufall im Spiel ist (SplitMix64 statt `default_rng` der Planung), weichen die Zahlen leicht ab.

| Größe | Plan | Neumessung | Bemerkung |
|---|---|---|---|
| Standardzelle: Mehrabsatz, Abbau 4/8/26 Wochen | 4,31; 53,2 / 79,7 / 92,6 % | gleich | exakt |
| Abbau 26 Wochen bei ε = 0 / 0,25 / 0,5 / 1 / 2 | 92,6 / 82,7 / 78,4 / 67,4 / 44,5 % | gleich | exakt |
| Zerlegung ε = 1 / ε = 2 / Verderb 0,1 | 67,4 / 14,1 / 18,5; 44,5 / 24,3 / 31,2; 66,8 / 17,9 / 15,2 | gleich | exakt |
| 12 Zellen: fallend, unter 50 %, unter 25 % | 12; 0/0/2/4/12; 0/0/0/0/2 | gleich | exakt |
| Schwellensuche unter 25 % | ε ≈ 3 | **ε = 2,5 bis 3,25** (vier Zellen), Mehrabsatz dort 40 bis 69 % des Werts bei ε = 0 | wie Nachprüfung (E2-Verdikt „ε ≈ 3, ein Viertel“ nicht bestätigt); die App sagt „2,5 bis 3,25“ |
| Zufallsraster (300 Parametersätze, Zufalls-Seed 2026, SplitMix64) | Median 57,9; 10/90 % 41,5 / 73,2; kleinster 14,2; unter 50 % 25,8; unter 25 % 1,0; Rang ε −0,69, σ −0,52; Bänder 68,1 / 58,4 / 48,7 | Median 57,9; 42,7 / 75,4; kleinster 15,3; unter 50 % 23,8; unter 25 % 1,7 (5 von 298); −0,72, −0,52; 67,7 / 57,2 / 46,1 | **Abweichung** durch anderen Zufallsstrom; die App und die README nennen die Neumessung |
| Lagergrenze 28 gegen 14 | 15 von 16 gleich; breiteres Raster 47 von 80 (Nachprüfung) | 15 von 16; **35 von 80** (eigener Zufallsstrom, eigene Rasterbreite) | **Abweichung**, README nennt beide Zahlen mit Herkunft |
| Haushalt gegen Filiale | Haushalt 0,72 (abgezinst, unendlicher Horizont); Filiale −1,04 / −1,11 (c 0,5 / 0,7); ε = 2: 0,45; −0,20 / −0,44 | Haushalt **0,89** (Wochen 0 bis 26, nicht abgezinst); −1,04 / **−1,10**; ε = 2: 0,47; −0,20 | gleiche Basis wie verlangt (Plan B11: „im Bau auf gleiche Basis bringen“); Gegenfall: 4 Zeilen bei c = 0,5 nicht negativ (+0,001 bis +0,043), 0 bei c = 0,7: gleich |
| Prognosefehler MA(4) mit / ohne Aktionen (Basisszenario) | 155,1 / 4,9 %, Faktor 31 | **153,0 / 4,8 %, Faktor 32** | anderer Zufallsstrom |
| MA(52); ES; Kalender; Kalender bei ε = 1; σ 0,1 ε 0,5 | 135,5; 137,3; 52,8; 16,8; 14,1 % | 133,5; 135,3; 51,0; 16,5; 14,1 % | anderer Zufallsstrom |
| Bestellschwankung MA(4) / MA(52) / ES | 2,51 → 2,58 / 1,08 beide / 1,21 beide | gleich | |
| Bestellung über bekannte Nachfrage (L = 1 / L = 2) | 1,07 / 1,06 | 1,06 / 1,08 | anderer Zufallsstrom; negative Bestellung der Vormessungsregel in 20 von 20 Läufen: gleich |
| Großpackung, Beispiel q 4, m 12, λ 0,5, H 14: r* | „bei λH/m = 0,6: r* = 22 %“ | **35,2 % bei ε = 0**; 22,0 % bei ε = 0,5; 13,2 / 4,4 % bei ε = 1 / 2 | **Korrektur des Plans:** die 22 % im Plan-Verdikt gehören zu ε = 0,5, nicht zu ε = 0 |
| Raster λH/m ≥ 1,5: Verluste | 0 von 1095 / 1758 / 2071 | **0 von 1067 / 1676 / 2006** | anderer Zufallsstrom; feines Gitter: 1 von 10039 Punkten knapp über 5 % (r* 5,01 %), also „am Rand“ wie in der Nachprüfung |
| „Aktion immer nehmen“: Mehrkosten, Verlustanteil (schmal / mittel / breit) | 41,4 / 48,8 / 53,0 %; 56,9 / 54,2 / 52,1 % | 40,8 / 48,9 / 53,2 %; 57,0 / 54,0 / 53,1 % | anderer Zufallsstrom |
| Stückgrenze (hart 4 / 2 / 1; Fahrt 0,1; 0,03) | 54 / 25 / 5 %; 97 / 88 / 80 %; 98 / 96 / 97 % | gleich | exakt |
| Stückgrenze bei ε = 0,5, Mehrabsatz mit Grenze über dem ohne Grenze | „in 3 Zeilen (101 bis 105 %)“ | **6 von 16 Zeilen** (bis 105 %) | Plan zählte zu wenig; README nennt 6 von 16 |

## Entscheidungen (konservativ, ohne Rückfrage)

* Kein Regler „Markenwechsel“ (Nutzer 2026-12-06); der erklärende Absatz bleibt in der Ansicht „Aktion und Loch“.
* Der Gegensatz Haushalt/Filiale wird auf gleicher Basis gezeigt (nicht abgezinst, Wochen 0 bis 26); die abgezinste Haushaltszahl des Plans (0,72) kommt nicht vor.
* Bei der Lagergrenze nennt die README beide Zählungen (35 von 80 eigene Messung, 47 von 80 Nachprüfung mit anderem Zufallsstrom) statt einer.
* Der Footer bleibt der Standardtext des Gerüsts (siehe oben), keine Website-Änderung.
* Das Claim-Werkzeug des Auftrags (`portfolio_ops claim`): der Claim des Vorgängers `bau-vorziehkauf` (seit 07:43) blieb bestehen, `--force` wurde nicht benutzt; die Session `bau-vorziehkauf2` konnte ihn nicht übernehmen.

## Unsicher oder offen

* **Quellen** (erledigt am 2026-12-26, siehe „Quellen nachgelesen“ weiter unten).
* **Browser-Check** (Presets, Permalink, jeder Reiter, KaTeX-Blöcke, Plotly) und **Linux-Check** (Docker) stehen aus; auch die Laufzeit der App im Browser ist nicht gemessen (AppTest-Worst-Case-Test grün).
* **Erklärseite**, `claim_review.py` mit frischem Prüfer und Website-Einbindung stehen aus (Standardablauf `WEBSITE-PLAYBOOK` §2a).
* Aussagen, die ich selbst nicht unabhängig geprüft habe: die Texte in `vzk_texts.py`/`vzk_evaluation.py` (Vorgänger) habe ich gelesen und gegen die Neumessung abgeglichen, ein frischer Aussagenprüfer ist nicht gelaufen.
* `ruff` mit Standardregeln meldet noch `E741` (Variable `I` für den Bestand, bewusst wie in der Mathematik) und `E402` in `vzk_rng.py` (Kopie der Vorlage); die Website-CI prüft nur das Website-Repo.
* Die Kaufabstands-Definition des Vorziehens, einfache Haushaltsregeln gegen die DP und ein Aktionszyklus sind nicht gemessen (wie im Plan).

## Nach der Aussagenprüfung (2026-12-07)

Grundlage: unabhängiger Prüfbericht `handel-planung/aussagenpruefung/aussagen_P3.json`. Nur Texte und Tests geändert, keine Rechenlogik, keine gefrorene Datei, kein Seed. Nichts committet, nichts gepusht (kein Commit freigegeben); es gibt keine Kachel (kein Kachel-JSON).

**Geändert (README, `app.py`, `vzk_texts.py`, `vzk_evaluation.py`, `vzk_constants.py`):**

* Feldwerte (übertrieben): „nur bei hohem ε und kleinem Mehrabsatz“ ersetzt durch „hohem ε (ab etwa 2,5 bei Verbrauchsrate 1) oder hohem Verderb; Mehrabsatz kleiner als bei ε = 0, aber nicht klein“; die Ursachenvermutung (Markenwechsel, neue Käufer) ist jetzt „nicht gemessen“. Schwellenzellen: „klein“ ersetzt durch „40 bis 69 % des Werts bei ε = 0; absolut 1,15 bis 1,70 Stück je Haushalt“ (README, `grenzen_text`).
* Haushaltstypen (übertrieben): „wer viel hat, kaum mehr als sonst“ ersetzt durch „kauft nur wenig Vorrat (Typ h = 0,3: Kaufziel 2 statt 1 Stück)“; Preset „Nur hohe Lagerkosten“: „klein im Vergleich zu den Typen mit niedrigeren Lagerkosten“.
* Prognoseregeln (übertrieben): „abgestimmt“ ersetzt durch „fest; Werte am Rand des Abstimmungsrasters gewählt, beim Kalender in 3 von 4 Szenarien 4 statt 6 Folgewochen besser; eine abgestimmte Fassung wird nicht ausgewertet“ (README, App).
* Einschränkungen übernommen: Verdikt Gewinn („gilt im Modell ohne neue Käufer …, hängt an Rabatt und Einstandspreis“), Zerlegung bei ε = 0 (nur Standardzelle 92,6 %, Spanne 55,6 bis 95,1 %), Gegenprobe nur für den ersten Haushaltstyp, Gitter mit Parametergrenzen, „Großpackung immer nehmen“ statt „Aktion immer nehmen“, Stückgrenze (Obergrenze nur bei ε = 0; 96 bis 98 % bei Ausweichfahrt zu 0,03; bei ε = 0,5 kann der Mehrabsatz darüber liegen), Bestellschwankung („bei den Regeln ohne Kalender“), „des Lochs (Minderkauf in 52 Wochen)“, PAngV („eine der Ausnahmen, neben Nummer 1“), van Lin u. a. („wenn mehr als üblich gekauft wurde“).
* Neue Tests in `tests/test_claims.py`: sieben (Feldwerte-Zählung, Typ h = 0,3, feste Prognoseregeln, Gitter und Gegenprobe, Stückgrenze, Gewinnverdikt, Zerlegung). README-Testzahl: 245 → 252 (`readme_test_counts check`: ok). Vollständiger Lauf: 252 grün in 225 s (ein Rechenkern); `text_lint --demos vorziehkauf-demo`: 0 Fehler, 0 Warnungen.

**Nicht übernommen:** Leeflang „netto 22 %“ (Bericht: im Abstract nicht belegt, aber kein Vorschlag, Quelle nicht eingesehen, deshalb unverändert); Hendel/Nevo und O’Connell u. a. (Quellen vom Prüfer nicht eingesehen, unverändert); Lesestufe „V“ bei Hendel/Nevo bleibt, wie sie ist. „47 von 80“ der Nachprüfung (nicht prüfbar) bleibt mit Herkunft stehen. Codeverdacht: keiner.

## Nach der Liste der Auffälligkeiten zur Erklärseite (2026-12-07)

Grundlage: `handel-planung/erklaerseiten/vorziehkauf_auffaelligkeiten.md`. Nur Texte, Formeltexte, Beschriftungen und Tests; keine Modellrechnung, keine gemessene Zahl, keine Messreihe, keine gefrorene Zahl (in `vzk_tab_filiale.json` nur der Name des Basisszenarios).

* README: Lagergrenze K und die feste 14 im Verbrauchsterm; kein Nutzen aus dem Verbrauch; Symbole der Bilanz und Definition „Mehrverbrauch“; Schreibweise (q, r); Bestellregel mit d, L, ŷ; Bestellung über die bekannte Nachfrage der Vorlaufzeit; Kalenderregression; Großpackung mit ε (Tag 1, Rest, Verderb); Stückgrenze als Nebenbedingung und Kosten der weiteren Fahrt; Aufzählung der Zellen und Zeilen; Ziehung des Zufallsrasters; Bezugsgrößen (mittlere Wochenmenge, Stückgrenze-Prozente, Mehrkosten); Gewinn der Filiale, Vorzeichen, nicht abgezinst; „Feldwerte“ und die Marke „unter 25 %“.
* „Märkte“ heißt im Zufallsraster überall „Parametersätze“ (README, App, Texte, Test `test_zahl_zufallsraster_300_parametersaetze`); „Vormessung“ kommt in README, App und Beschriftungen nicht mehr vor (Preset „Verbrauch fest“, Regelname, Szenario „Basisszenario (ε 0)“); Gegenprobe „für den ersten der gewählten Haushaltstypen“.
* `FORMEL_BILANZ` steht in einer Zeichenkette (`aligned`), `FORMEL_ERTRAG` heißt `FORMEL_KOSTEN`; neue Formeln `FORMEL_STUECK`, `FORMEL_BESTELLUNG`, `FORMEL_KALENDER`; `T.SYMBOLE` führt nur noch Symbole, die die Lesehilfe (Spezifikation der Erklärseite) nicht erklärt.
* Offen, nicht aus dem Code ableitbar: Begründung für den fehlenden Verbrauchsnutzen; ob die Marke „unter 25 %“ dieselbe Messgröße wie die Quelle ist; Literaturangaben (Zeitschrift, Band, Seiten) und Quellenprüfung (Leeflang „netto 22 %“); Umbenennung der Symbole; Begriff „Vorziehkauf“ in der README.

## Nach den Entscheidungen des Nutzers zu Verbrauchsnutzen und Quellen (2026-12-07)

Nur Texte, Tests und die Spezifikation der Erklärseite; keine Modellrechnung, keine Zahl, keine gefrorene Datei, kein Seed. Nichts committet, nichts gepusht, keine HTML-Seite erzeugt, keine Blöcke eingespielt.

* **Verbrauchsnutzen** (Entscheidung: bewusste Vereinfachung, keine Modelländerung): README (Modell, „Ehrliche Grenzen“, „Bewusst nicht umgesetzt“), `vzk_texts.KONVENTIONEN`, `grenzen_text()` und `FESTWERTE` nennen den fehlenden Nutzen als **bewusste Vereinfachung und Grenze der Aussage**: Ein Haushalt, der mehr verbraucht, hat davon im Modell keinen Wert; „Nutzen“ ist nur der negative Wert von Kaufpreis, Lager- und Fehlmengenkosten; die Ersparnis des Haushalts ist kein Maß für den Wert der Aktion. Test: `test_fehlender_verbrauchsnutzen_ist_als_bewusste_vereinfachung_und_grenze_der_aussage_genannt`.
* **Quellen:** Titel, Zeitschrift, Band, Seiten, doi und Lesestufe je Quelle in der Tafel (`vzk_texts.LITERATUR`) und in der README („Ehrliche Grenzen“) einheitlich, nach `handel-planung/QUELLEN_GEHOBEN_C.md` (Abschnitt 13 vor den älteren Urteilen), `QUELLEN.md` und `ZUSCHNITT.md`. Band und Seiten der Zeitschriftenfassungen stammen aus Katalog- und Abstract-Seiten, nicht am Heft geprüft. Die Marke „Abbau unter 25 %“ trägt jetzt ihre Fundstelle (van Heerde u. a. 2000, JMR 37(3):383–395, nur Abstract der Vorfassung 1999, Research Report 99B36) in README (Methodik) und `grenzen_text()`; sie bleibt eine Einordnung, kein Test. Test: `test_quellentafel_nennt_titel_fundstelle_und_lesestufe_und_stimmt_mit_der_readme_ueberein`.
* **Leeflang „netto 22 %“** (oben als offen geführt): durch `QUELLEN_GEHOBEN_C.md` §4c geklärt. Der Abstract nennt 22 % für den Wechsel zwischen Artikeln (und 26 % substitutiv, 4 % komplementär); „netto“ ist die Differenz-Lesart der Quellenprüfung (eigene Deutung, nicht ausdrücklich im Abstract bestätigt). Die Tafel nennt das so; die Zahl 22 % bleibt unverändert.
* **O'Connell u. a.:** Die frühere Wendung „(etwa 70 % über die extensive Marge)“ stand hinter „mehr Haushalten, die kaufen“; laut IFS-Arbeitspapier (S. 11 bis 13) sind die 70 % der Anteil der extensiven Marge (Haushalte, die kaufen, und häufigerer Kauf), nicht allein „mehr Haushalte“. Die Tafel sagt jetzt „mehr Haushalte, die kaufen, und häufigerem Kauf“. Fahrten „etwa 5 %“: aus einer Abbildung geschätzt (S. 30).
* **van Lin u. a.:** „weniger Abfall, wenn mehr als üblich gekauft wurde“ ersetzt durch „weniger Abfall, vor allem bei Überkauf (nach Gramm signifikant, nach Packungen knapp nicht)“ (`QUELLEN_GEHOBEN_C.md` §3).
* **Teststand:** zwei neue Tests in `tests/test_claims.py`; README-Testzahl 266 → 268 (`readme_test_counts check`).
* **Offen (kein Beleg in den Quellendateien):** Verlagsabstract und Verlagsfassung van Heerde u. a. 2000 (4 bis 25 % in der Verlagsfassung ungeprüft); Volltexte Ailawadi/Neslin 1998 und Leeflang u. a. 2008; Zeitschriftenfassungen Hendel/Nevo und O'Connell u. a.; ob die Marke „unter 25 %“ dieselbe Messgröße wie die Quelle ist (Zeitraum, Bezugsgröße).

## Quellen nachgelesen (2026-12-26)

App und README zitieren nur noch gelesene Fassungen: Bell u. a. 1999 (Autorenfassung), Hendel/Nevo (Autorenfassung März 2005), O'Connell u. a. (IFS W20/34), Lee u. a. (Sloan Management Review 1997) und den Wortlaut von § 11 PAngV. Gestrichen sind die nur im Abstract oder in Teilen gelesenen Arbeiten (Leeflang 2008, van Heerde 2000 und 2004, Ailawadi/Neslin, van Lin) und damit die „Feldwerte“; die Marke „unter 25 %“ ist eine gewählte Marke ohne Literaturwert. Berichtigt: Bei Hendel/Nevo ist der Verbrauch nicht fest, die Haushalte wählen ihn.

## Befehle zum Nachrechnen

```bash
PY="C:/Users/sebas/Claude Code Projects/_venvs/test/Scripts/python.exe"      # in dieser Shell immer voller Pfad, "< /dev/null"
cd "C:/Users/sebas/Claude Code Projects/vorziehkauf-demo"
OMP_NUM_THREADS=1 "$PY" -X utf8 -m pytest tests -q -p no:cacheprovider                       # alle Tests, rund 4 Minuten
OMP_NUM_THREADS=1 "$PY" -X utf8 tools/vzk_make_tabellen.py --check                           # alle fünf Dateien neu rechnen und vergleichen (rund 10 Minuten)
"$PY" -X utf8 "C:/Users/sebas/Claude Code Projects/sebastianhanisch-website/tools/text_lint.py" --demos . --strict
"$PY" -X utf8 "C:/Users/sebas/Claude Code Projects/sebastianhanisch-website/tools/readme_links.py" --offline --demos .
"$PY" -X utf8 "C:/Users/sebas/Claude Code Projects/sebastianhanisch-website/tools/readme_test_counts.py" check vorziehkauf-demo
```
