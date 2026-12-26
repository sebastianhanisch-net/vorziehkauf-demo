"""Texte der App. Zahlen, die die Demo selbst misst, stehen nicht hier, sondern kommen aus den gefrorenen Tabellen oder aus der Rechnung (Funktionen unten);
feste Zahlen sind Modellannahmen (vzk_constants) oder Literaturangaben mit der gelesenen Fassung. Alle Daten sind erfunden."""

import vzk_constants as C
import vzk_evaluation as E
import vzk_frozen as F

EINLEITUNG = """
**Die Aktion verkauft in einer Woche ein Vielfaches der üblichen Menge. Wie viel davon fehlt hinterher, und wer hat etwas davon?**
Ein erfundener Supermarkt-Artikel (Nudeln): Bei einer **Aktion** (Rabatt δ, in einem Teil q der Wochen) füllen Haushalte ihren **Vorratsschrank** und kaufen danach weniger.
Die Demo rechnet für jeden Haushaltstyp die **beste Kaufpolitik im Modell** (exakte dynamische Optimierung, kein Lernverfahren) und misst den **Mehrabsatz** der Aktionswoche,
das **Loch** danach (englisch Post-Promotion-Dip, hier: Minderkauf), die Zerlegung des Mehrabsatzes, was die **Filiale** nur als Summe sieht, wann sich eine **Großpackung**
lohnt und was eine **Stückgrenze** je Fahrt bewirkt.

**Voraussetzung, von der alles abhängt:** ein Artikel, nur bestehende Kundschaft, keine neuen Käufer und kein Markenwechsel. Ist der Verbrauch fest vorgegeben (ε = 0, die
Voreinstellung), ist das Loch **zum Teil Konstruktion**: Alles, was zusätzlich gekauft wird, wird später weniger gekauft. Der Regler **ε** („Verbrauch reagiert auf Vorrat“)
lockert das; sein Wert ist **nicht gemessen**.

**Anwendungsbeispiel, keine Beratung; alle Daten sind erfunden.** Keine Zahl hier ist typisch für Supermärkte, Haushalte oder Deutschland.

Wer die Idee zuerst ohne Fachbegriffe verstehen will, öffnet „💬 In einfachen Worten“.

Vier Ansichten (oben wählbar): **Aktion und Loch**, **Was die Filiale sieht**, **Großpackung**, **Stückgrenze und Hamsterkäufe**. Weiter unten: die **Kernfragen** und die Expander
**🔧 Wie wir das erreichen – vollständiger Methodenvergleich**, **⚠️ Annahmen, Grenzen und bekannte Probleme**, **📐 Mathematische Formulierung**.
"""

KONVENTIONEN = f"""
**Schreibweise und Zähleinheiten (gelten für die ganze App):**

* **Zähleinheit:** Stück je Haushalt, wenn nichts anderes steht; Preiseinheiten: der reguläre Preis eines Stücks ist 1.
* **Mehrabsatz U:** Kauf in der Aktionswoche minus Kauf in derselben Woche ohne Aktion (gleicher Haushalt, gleicher Anfangsbestand, danach dieselben zufälligen Preise).
  Daneben steht die mittlere Wochenmenge (Mittel über alle Wochen), damit U einordnet werden kann.
* **Abbau nach w Wochen:** Minderkauf in den Wochen 1 bis w, in Prozent von U. „Nach 26 Wochen“ ist die Voreinstellung (Wochen 1 bis {C.W_HORIZONT}).
* **Zerlegung** (Prozent von U, exakte Bilanz über die Wochen 0 bis w): Verschiebung (Minderkauf) + Mehrverbrauch (Verbrauchswunsch) + weniger Notkäufe + Verderb + Restbestand = 100 %.
  „Weniger Notkäufe“ ist Absatz, der sonst außerhalb der Filiale stattfände (Fehlmenge), **kein** Vorziehen und **kein** Mehrverbrauch.
* **Mehrverbrauch** ist der Zuwachs des **Verbrauchswunsches** (ΔW, Aktion minus regulär), nicht des gedeckten Verbrauchs. Der gedeckte Verbrauch steigt um ΔW − ΔF, also um
  Mehrverbrauch **plus** weniger Notkäufe; denn gedeckt wird der Verbrauchswunsch abzüglich der Fehlmenge.
* **Verbrauch:** Wunsch je Woche Poisson(λ · (1 + ε · Bestand nach dem Kauf / {C.IREF})), λ = 1 (Großpackung: eigene Verbrauchsrate je Tag). Die {C.IREF} ist der feste Bezug von ε
  (bei {C.IREF} Stück Vorrat liegt die Rate um den Faktor 1 + ε über der Grundrate), **keine Lagergrenze**; sie bleibt auch bei einer anderen Lagergrenze K fest. Gedeckt wird höchstens
  der Bestand; der Rest ist Fehlmenge und kostet {E.zahl(C.FEHLMENGE, 1)} je Stück (Notkauf außerhalb der Filiale).
* **Kein Nutzen aus dem Verbrauch (bewusste Vereinfachung und Grenze der Aussage):** Der „Nutzen“ der Bellman-Gleichung ist der **negative Wert der Kosten** (Kaufpreis, Lagerkosten,
  Fehlmengenkosten). Ein eigener Nutzen aus dem Verbrauch kommt im Modell nicht vor: Ein Haushalt, der mehr verbraucht, hat davon im Modell **keinen Wert**. ε wirkt auf die Politik nur dadurch,
  dass der Verbrauchswunsch vom Kaufziel abhängt und damit die erwarteten Lager- und Fehlmengenkosten ändert. Die Ersparnis des Haushalts ist deshalb eine Ersparnis an Ausgaben, kein
  Maß für den Wert der Aktion für den Haushalt; wie sich Politik und Abbau mit einem Nutzen des Verbrauchs änderten, ist nicht gemessen.
* **Lagerkosten h** je Stück und Woche auf den **Rest nach dem Verbrauch** (vor dem Verderb), nicht auf den Bestand nach dem Kauf; bei Verderb σ > 0 ist das ein Unterschied.
* **Gleichstand:** Bei gleichem Nutzen (innerhalb 10⁻⁹) kauft der Haushalt das kleinste Kaufziel.
* **Großpackung:** Der Bedarf des ersten Tages ist auf mindestens 1 gestutzt (Kauf am ersten Tag mit Bedarf). **Tag 1 läuft ohne Verbrauchsanstieg**, an den Tagen 2 bis H gilt
  die Rate λ · (1 + ε · Rest / m) mit der Größe m der **eigenen** Packung.
* **Zählungen** wie „in 12 von 12 Zellen“ gelten nur für das Raster, das dabei genannt wird; „Zelle“ ist eine Kombination aus Verderb σ, Aktionshäufigkeit q und Rabatt δ.
* **Zufallsraster und Rasterbreiten** sind Modellannahmen; Prozentzahlen daraus sagen nichts über Haushalte. Ein „Parametersatz“ des Zufallsrasters ist eine Kombination aus σ, q, δ, ε, λ und
  vier Lagerkosten, **kein Markt**.
* **Das Symbol q** hat je nach Stelle drei Bedeutungen: die Wahrscheinlichkeit einer Aktionswoche (Modell, Zellen), die Größe der Normalpackung (Großpackung) und die Bestellmenge q_t der Filiale.
"""


def erklaerung_politik(a: dict) -> str:
    hm = a["hm"]
    return f"""
**Was der Haushalt tut.** Jede Woche kennt er den Preis (regulär 1, in Aktionswochen {E.zahl(1 - hm.delta)}), sein Lager und die Regeln des Modells. Er wählt ein **Kaufziel**:
Er kauft so viel, dass sein Lager nach dem Kauf genau diesen Wert hat (nie mehr als die Lagergrenze {hm.lager}). Das Kaufziel hängt vom Lager und vom Preis ab; es ist die
**beste Politik im Modell** (Maximum des erwarteten abgezinsten Nutzens, Abzinsung {E.zahl(C.BETA)} je Woche, gerechnet mit exakter dynamischer Optimierung). Das ist **nicht**,
wie Haushalte tatsächlich kaufen; eine einfache Regel („bei Aktion bis S, sonst bis s“) gegen diese Politik ist nicht gemessen.

**Ein Haushaltstyp** ist ein Wert für die Lagerkosten h (Platz, gebundenes Geld). Wer wenig Lagerkosten hat, kauft bei der Aktion viel auf Vorrat; wer viel hat, kauft nur wenig Vorrat
(in der Standardzelle beim Typ h = 0,3: Kaufziel 2 statt 1 Stück bei leerem Lager). Die Tabelle zeigt, was jeder Typ der Auswahl bei **leerem Lager** in der Aktionswoche kauft (Kaufziel) und was das für Mehrabsatz und Abbau bedeutet.
"""


EXAKT_SIM = """
**Gleiche Größe, zwei Rechenwege.** Die App rechnet Mehrabsatz, Minderkauf und gedeckten Verbrauch **exakt** (Verteilungsfortschreibung des Lagers). Die **gepaarte Simulation**
würfelt dieselben Größen: je Wiederholung ein eigener Preispfad und 3000 Haushalte, die aus der stationären Verteilung starten; in Woche 0 einmal mit Aktion, einmal ohne,
danach dieselben Preise und dieselben Zufallszahlen (gemeinsame Zufallszahlen). Der Zufall ist ein plattformfester Generator (SplitMix64). Der Unterschied zwischen exakt und
Simulation sollte im Rahmen des Standardfehlers liegen (|z| ≲ 3); wegen der vielen Vergleiche in der Prüfsuite ist auch ein einzelner Wert um 2 bis 2,5 kein Befund.
Die Simulation gilt nur für den ersten der gewählten Haushaltstypen.
"""


def grenzen_text() -> str:
    z = F.raster_zaehlung()
    sch = F.schwelle_bereich(25)
    zu = F.zufall_auswertung()
    lz = F.lager_zaehlung()
    return f"""
**Was das Modell nicht hat.** Einen Nutzen aus dem Verbrauch (**bewusste Vereinfachung und Grenze der Aussage:** Ein Haushalt, der mehr verbraucht, hat davon im Modell keinen Wert; „Nutzen“ ist
nur der negative Wert von Kaufpreis, Lager- und Fehlmengenkosten); mehrere Artikel und Marken; neue Käufer und Markenwechsel; Preiserwartung und Aktionszyklus (Aktionen sind je Woche unabhängig, kein Warten auf die
nächste Aktion); gleiche Preise für alle Haushalte; gleiche Verbrauchsrate (λ = 1) für alle Typen; vier feste Typen mit gleichen Anteilen (außer in den Auswahlen der Ansicht);
Wettbewerb und Kannibalisierung; Hamsterkäufe (erwartete Knappheit, Zuteilung); echte Handelsdaten; Kosten der Aktion für die Filiale außer dem Einstandspreis; Sicherheitsbestand
der Filiale. Die Funktionsform des Verbrauchs (linear in Bestand/{C.IREF}) und der Wert von ε sind **freie Annahmen, nicht kalibriert**; eine Aussage „typisch“ gibt es nicht.

**Was das Modell zeigt, und womit.** Alle Zahlen sind **Erwartungen** der exakten Rechnung (keine Zufallszahl) oder, wo es dasteht, Läufe mit Zufalls-Seed.

* **Raster ε = 0, 0,25, 0,5, 1, 2** (12 Zellen aus σ, q, δ): Der Abbau nach {C.W_HORIZONT} Wochen fällt mit wachsendem ε in {z['fallend']} von {z['zellen']} Zellen; das gilt **nur auf diesem
  Fünf-Punkte-Raster** (feiner kann es lokale Anstiege geben, weil die beste Politik mit ε springt). Bei ε = 0 liegt der Abbau zwischen {E.prozent(z['abbau0_min'])} und
  {E.prozent(z['abbau0_max'])}.
* **Unter 25 % Abbau** fällt der Abbau in den vier Zellen der Schwellensuche (Verbrauchsrate 1, σ bis 0,1) erst bei ε = {E.kurz(sch[0])} bis {E.kurz(sch[1])} (Schritt 0,25); der
  Mehrabsatz ist dort auf 40 bis 69 % des Werts bei ε = 0 geschrumpft. Das gilt **nur für Verbrauchsrate 1 und σ ≤ 0,1**: ε wirkt als Verhältnis zum Verbrauch, bei höherer Verbrauchsrate oder mehr Verderb liegt die Schwelle
  niedriger. Im Zufallsraster ({zu['anzahl']} Parametersätze, ε bis 1,5) liegen {zu['anzahl_unter25']} von {zu['gueltig']} Parametersätzen mit Mehrabsatz unter 25 %.
  Die Marke „unter 25 %“ ist zur **Einordnung gewählt**, kein Literaturwert und kein Test.
* **Lagergrenze:** Die Grenze {C.LAGER_STANDARD} bindet beim Typ mit den niedrigsten Lagerkosten in {lz['vergleiche16'] - lz['unveraendert16']} von {lz['vergleiche16']} Vergleichen
  (σ, q, δ, ε in kleinen Werten); im breiteren Zufallsraster ({lz['breit']} Parametersätze, andere Verbrauchsraten und Rabatte) in {lz['binden_breit']} von {lz['breit']}. Der Mehrabsatz
  des Typs mit den niedrigsten Lagerkosten ist deshalb **nicht allgemein** unabhängig von der gewählten Grenze.
* **Filiale:** Eine Filiale, kein Wettbewerb; die Bestellregel hat keinen Sicherheitsbestand und ist nicht auf null begrenzt. Der Prognosefehler hängt von Regel, Kalender und
  Zufalls-Seed ab; die Tabelle der Ansicht zeigt vier Szenarien mit je {C.LAEUFE_TABELLE} Läufen.
* **Großpackung:** Gebundenes Geld, Lagerplatz, Fahrtkosten und Haltbarkeit nach dem Öffnen fehlen. ε nur in vier Fällen gegen Simulation geprüft.
* **Stückgrenze:** Fahrtkosten sind erfunden, das Modell hat keine erwartete Knappheit.

**Nicht gemessen:** der Kaufabstand (Zeit bis zum nächsten Kauf) als dritte Definition des Vorziehens; eine einfache Haushaltsregel gegen die beste Politik; ein Aktionszyklus;
die Anteile der Typen als Zufallsraster; Bestellregeln mit Nichtnegativität.
"""


MARKENWECHSEL = """
**Warum es keinen Regler „Markenwechsel“ gibt.** Stammt nur ein Teil s des beobachteten Mehrabsatzes von bestehenden Haushalten mit Vorrat, der Rest von Käufern, die sonst nicht
oder woanders gekauft hätten (Markenwechsel, neue Käufer, Ausweitung), und gilt für den ersten Teil der Abbau a des Haushaltsmodells, dann ist der Abbau am **gesamten** Mehrabsatz
das Produkt s · a. Das ist eine Rechenregel, keine Messung; ein Regler für s wäre ein erfundener Wert.
"""


PANGV = """
**Recht (kein Rechtsrat).** Für Preisermäßigungen gilt in Deutschland die Preisangabenverordnung. **§ 11 PAngV, Absatz 1:** Wer zur Angabe eines Gesamtpreises verpflichtet ist, hat bei jeder Bekanntgabe einer
Preisermäßigung für eine Ware gegenüber Verbrauchern den niedrigsten Gesamtpreis anzugeben, den er innerhalb der letzten 30 Tage vor der Anwendung der Preisermäßigung gegenüber Verbrauchern angewendet hat.
**Absatz 4** nimmt aus: individuelle Preisermäßigungen (Nummer 1) sowie Preisermäßigungen für schnell verderbliche Waren oder Waren mit kurzer Haltbarkeit, wenn der geforderte Preis wegen einer drohenden
Gefahr des Verderbs oder eines drohenden Ablaufs der Haltbarkeit herabgesetzt wird und dies für die Verbraucher in geeigneter Weise kenntlich gemacht wird (Nummer 2). Quelle: gesetze-im-internet.de; wie
Gerichte den Paragraphen auslegen, behandelt die Demo nicht. Das Modell kennt diese Regeln nicht.
"""

LITERATUR = [
    ("Bell, Chiang, Padmanabhan 1999: „The Decomposition of Promotional Response: An Empirical Generalization“, Marketing Science 18(4):504–526",
     "Autorenfassung (Repositorium der University of Pennsylvania)",
     "173 Marken in 13 Warengruppen: im Mittel 75 % der Preiselastizität aus dem Wechsel der Marke, 25 % aus zusätzlicher Nachfrage nach der Warengruppe (Kaufzeitpunkt und -menge). In Kaufdaten von 250 Haushalten "
     "Hinweise auf mehr Verbrauch bei Speck, Kartoffelchips, Softdrinks und Joghurt (Kaufmenge bei Aktion signifikant größer, Abstand bis zum nächsten Kauf nicht signifikant länger); bei Toilettenpapier, Kaffee, "
     "Waschmittel und Küchenrollen sind Menge und Abstand signifikant größer (Vorratskauf).",
     "Die 75 und 25 % sind Anteile an der Elastizität, nicht an Stückzahlen. Die Autoren nennen die Verbrauchsauswertung selbst nur vorläufig; eine Größe für ε folgt daraus nicht."),
    ("Hendel, Nevo: „Measuring the Implications of Sales and Consumer Inventory Behavior“, Econometrica 74(6):1637–1673 (2006)",
     "Autorenfassung März 2005 (Northwestern University)",
     "Dynamisches Modell für Waschmittel (Scannerdaten einer Großstadt im Mittleren Westen der USA, Juni 1991 bis Juni 1993), in dem die Haushalte Kaufmenge und Verbrauch wählen und Vorräte halten; "
     "Schätzungen ohne Vorratsverhalten überschätzen darin die Eigenpreiselastizität um etwa 30 %.",
     "Die Zahl gilt für dieses Modell und Waschmittel; sie ist kein Maß für das Loch nach einer Aktion."),
    ("O'Connell, de Paula, Smith 2020: „Preparing for a Pandemic: Spending Dynamics and Panic Buying during the COVID-19 First Wave“, IFS Working Paper W20/34 (Oktober 2020)",
     "Arbeitspapier des Institute for Fiscal Studies",
     "Großbritannien, Haushaltspanel, 17 093 Haushalte, Wochen vor dem Lockdown im März 2020: In den 30 Warengruppen mit dem stärksten Anstieg kamen im Mittel 70 % davon aus häufigerem Kaufen, vor allem daraus, "
     "dass mehr Haushalte als sonst die Warengruppe kauften; die Zahl der Einkaufsfahrten stieg nur wenig. Eine Grenze von zwei Stück je Einkauf hätte den mittleren Mengenanstieg dort von 44 % auf 34 % gesenkt, "
     "wenn die Haushalte nicht ausgewichen wären (die Autoren: obere Schranke der Wirkung).",
     "Eine Zeit der Knappheit in einem Land, kein Aktionsrabatt."),
    ("Lee, Padmanabhan, Whang 1997: „The Bullwhip Effect in Supply Chains“, MIT Sloan Management Review, Frühjahr 1997",
     "Artikel der Zeitschrift",
     "Vier Ursachen des Peitscheneffekts: mehrfaches Fortschreiben der Nachfrageprognose, Sammelbestellungen, Preisschwankungen, Rationierung mit taktischem Bestellen.",
     "Keine Zahl übernommen."),
]


def literatur_tabelle() -> list[dict]:
    return [{"Quelle": q, "Gelesene Fassung": s, "Was dort steht": a, "Was nicht": b} for q, s, a, b in LITERATUR]


GRENZEN_LITERATUR = """
**Zur Literatur:** Gelesen ist die Fassung, die die Spalte „Gelesene Fassung“ nennt; die Demo nutzt keine Literaturzahl zur Kalibrierung. Händler, Land und Zähleinheit der Quellen unterscheiden sich von denen
des Modells. Preisschwankungen sind nach Lee u. a. eine von vier Ursachen des Peitscheneffekts; hier wird nur **eine Stufe** gemessen, nicht eine Kette. Vorziehen, Nachfrageloch und Vorratsverhalten sind
bekannte Themen des Handelsmarketings: Neuheit gegenüber der Literatur wird nicht behauptet.
"""


# --- Mathematische Formulierung -------------------------------------------------------------------------------------------------------------
FORMEL_BELLMAN = (r"V(I,p)=\max_{I\le I_a\le K}\Big\{-c_p\,(I_a-I)-\bar r(I_a)+\beta\sum_{p'}\pi_{p'}\sum_{I'}T(I_a,I')\,V(I',p')\Big\}")
FORMEL_KOSTEN = (r"\bar r(I_a)=h\,\mathbb{E}\big[(I_a-C)^+\big]+f\,\mathbb{E}\big[(C-I_a)^+\big],\qquad C\sim\mathrm{Poisson}\Big(\lambda\big(1+\varepsilon\,\tfrac{I_a}{14}\big)\Big)")
FORMEL_UEBERGANG = (r"T(I_a,I')=\sum_{J}\Pr\big[(I_a-C)^+=J\big]\binom{J}{I'}(1-\sigma)^{I'}\sigma^{J-I'}")
# Die Bilanz steht in EINER Zeichenkette (ohne Zeilenumbruch im Quelltext), damit der Abgleich der Erklärseite (tools/explainer_drift.py) sie als Ganzes findet.
FORMEL_BILANZ = (r"\begin{aligned}U&=\underbrace{V_w}_{\text{Verschiebung}}+\underbrace{\Delta W_w}_{\text{Mehrverbrauch}}\;\underbrace{-\,\Delta F_w}_{\text{weniger Notkäufe}}\\&\quad+\underbrace{\Delta S_w}_{\text{Verderb}}+\underbrace{\Delta R_w}_{\text{Restbestand}}\end{aligned}")
FORMEL_PACK = (r"r^*=1-\frac{\mathbb{E}[C_m]/m}{\mathbb{E}[C_q]/q},\qquad \text{Kosten je verbrauchter Einheit: }\ \frac{(1-r)\,m}{\mathbb{E}[C_m]}\ \text{gegen}\ \frac{q}{\mathbb{E}[C_q]}")
FORMEL_STUECK = (r"\text{hart: }\ I_a-I\le g;\qquad \text{mit weiterer Fahrt: statt }\ -c_p\,(I_a-I)\ \text{steht im Maximum}\ -c_p\,(I_a-I)-c_F\Big(\Big\lceil\tfrac{I_a-I}{g}\Big\rceil-1\Big)^+")
FORMEL_BESTELLUNG = (r"q_t=d_{t-1}+(L+1)\,(\hat y_t-\hat y_{t-1});\qquad \text{bei bekanntem Kalender: }\ S_t=\sum_{j=0}^{L}\hat y_{t+j\mid t},\quad q_t=d_{t-1}+S_t-S_{t-1}")
FORMEL_KALENDER = (r"\hat y_t=\hat\gamma_0+\sum_{j=0}^{6}\hat\gamma_{j+1}\,a_{t-j}")
# Symbole der Formeln, die die Lesehilfe (am Anfang des Expanders, erzeugt aus der Spezifikation der Erklärseite) NICHT führt: Stückgrenze und Filiale.
# Alles, was die Lesehilfe schon erklärt (I, K, V(I,p), p, δ, q, C, λ, ε, h, f, r̄, σ, β, T, U, V_w, ΔW_w …, m, H, r*), steht nicht noch einmal hier.
SYMBOLE = [
    ("g, c_F", f"Stückgrenze: höchstens g Stück je Fahrt; Kosten jeder weiteren Fahrt (erfunden: {' / '.join(E.kurz(x) for x in C.CAP_FAHRT if x != 'hart')}), „hart“: keine weitere Fahrt"),
    ("t, d_t", f"Woche der Filiale und ihre Nachfrage (Summe der Käufe der {C.HAUSHALTE} Haushalte)"),
    ("ŷ_t", "Einwochenprognose von d_t aus den Wochen vor t"),
    ("L", "Vorlaufzeit der Bestellung in Wochen (ausgewertet: L = 1 und L = 2)"),
    ("q_t", "Bestellmenge der Woche t (nicht die Wahrscheinlichkeit q einer Aktionswoche)"),
    ("S_t, ŷ_{t+j|t}", "bei bekanntem Kalender: erwartete Nachfrage der Wochen t bis t + L; Prognose der Woche t + j mit den Nachfragen bis Woche t − 1 und dem Kalender bis t + L"),
    ("a_s, γ", f"Aktionsanzeiger der Woche s (1 in einer Aktionswoche, sonst 0); Koeffizienten der Kalenderregression (kleinste Quadrate über die {C.KAL_FENSTER} Wochen vor t; "
               f"Spalten: Konstante und a_t bis a_(t−{C.KAL_FOLGEWOCHEN}))"),
]
FESTWERTE = (f"**Festwerte des Modells:** Lagergrenze K = {C.LAGER_STANDARD} (einstellbar {', '.join(str(x) for x in C.LAGER_WERTE)}), Grundrate λ = 1, Fehlmengenkosten f = {E.zahl(C.FEHLMENGE, 1)}, "
             f"Abzinsung β = {E.zahl(C.BETA)}. Die {C.IREF} im Verbrauchsterm ist der feste Bezug von ε und bleibt bei jeder Lagergrenze {C.IREF}. Ein Nutzen aus dem Verbrauch kommt nicht vor (bewusste Vereinfachung, Grenze der Aussage): "
             "„Nutzen“ in der Bellman-Gleichung ist der negative Wert von Kaufpreis, Lagerkosten und Fehlmengenkosten; ein Haushalt, der mehr verbraucht, hat davon im Modell keinen Wert.")
BILANZ_HINWEIS = ("Die Bilanz gilt in jeder Zelle exakt (Rundungsfehler unter 10⁻¹²); „weniger Notkäufe“ (−ΔF) ist Absatz, der sonst außerhalb der Filiale stattfände. "
                  "Mehrverbrauch (ΔW) ist der Zuwachs des Verbrauchswunsches, nicht des gedeckten Verbrauchs; dieser steigt um ΔW − ΔF. "
                  "Die Beste-Politik-Gleichung ist die Bellman-Gleichung des Modells; gelöst wird sie mit Wertiteration bis 10⁻¹³.")


# --- Texte je Ansicht ---------------------------------------------------------------------------------------------------------------------------
STUECK_LITERATUR = """
**Was die Literatur dazu sagt (eine Quelle):** O'Connell, de Paula, Smith (IFS Working Paper W20/34, Oktober 2020): In Großbritannien kam der Anstieg der Käufe vor dem Lockdown im März 2020 in den am stärksten
betroffenen Warengruppen vor allem daraus, dass **mehr Haushalte** sie kauften, weniger aus größeren Mengen je Kauf; eine Grenze von zwei Stück je Einkauf hätte den mittleren Mengenanstieg dort von 44 % auf 34 %
gesenkt, wenn die Haushalte nicht ausgewichen wären (die Autoren: **obere Schranke** der Wirkung). Das ist eine Zeit der Knappheit in einem Land; das Modell hier hat keine erwartete Knappheit und sagt nichts über
Hamsterkäufe. Die Aussage „die Stückgrenze hilft (nicht) gegen Hamsterkäufe“ ist **nicht gemessen**.
"""
