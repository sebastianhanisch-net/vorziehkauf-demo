"""Konstanten: feste Modellannahmen, Reglerwerte, Ansichten, Presets und Farben. Alle Zahlen sind erfunden (Modellannahmen), keine Handelsdaten."""

# --- feste Annahmen des Haushaltsmodells -------------------------------------------------------------------------------------------------------
IREF = 14                       # Bezugsbestand des Verbrauchsanstiegs: ε ist der Anstieg der Verbrauchsrate bei 14 Stück Vorrat gegenüber leerem Lager
BETA = 0.99                     # Abzinsung je Woche
FEHLMENGE = 1.5                 # Kosten je Stück Fehlmenge (Notkauf außerhalb der Filiale)
LAGER_STANDARD = 14             # Lagergrenze (Stück je Haushalt)
LAGER_WERTE = (7, 14, 21, 28)
HS_STANDARD = (0.01, 0.03, 0.1, 0.3)    # Lagerkosten je Stück und Woche der vier Haushaltstypen
W_HORIZONT = 26                 # Wochen nach der Aktion, über die der Abbau gezählt wird
TYP_MISCHUNGEN = {"alle": (1, 1, 1, 1), "vorrat": (1, 1, 0, 0), "hoch": (0, 0, 1, 1), "nur_h03": (0, 0, 0, 1)}
TYP_NAMEN = {
    "alle": "alle vier Typen, gleiche Anteile",
    "vorrat": "nur Vorratshaushalte (Lagerkosten 0,01 und 0,03)",
    "hoch": "nur hohe Lagerkosten (0,1 und 0,3)",
    "nur_h03": "nur der Typ mit Lagerkosten 0,3",
}

# --- Reglerwerte -------------------------------------------------------------------------------------------------------------------------------
DELTA_WERTE = (0.1, 0.2, 0.3, 0.4, 0.5)
Q_WERTE = (0.05, 0.1, 0.15, 0.2, 0.25, 0.3)
SIGMA_WERTE = (0.0, 0.05, 0.1, 0.15)
EPS_WERTE = (0.0, 0.25, 0.5, 0.75, 1.0, 1.25, 1.5, 1.75, 2.0, 2.5, 3.0)
EINSTAND_WERTE = (0.4, 0.5, 0.6, 0.7, 0.8)
REGELN = ("ma4", "ma52", "es", "kal")
REGEL_NAMEN = {
    "ma4": "gleitendes Mittel der letzten 4 Wochen",
    "ma52": "gleitendes Mittel der letzten 52 Wochen",
    "es": "exponentielle Glättung (α = 0,05)",
    "kal": "Regression auf den bekannten Aktionskalender",
}
SEED_MAX, DEFAULT_SEED = 999999, 2026

PK_LAMBDA_WERTE = (0.1, 0.25, 0.5, 0.75, 1.0, 1.5, 2.0, 3.0, 4.0)
PK_H_MIN, PK_H_MAX = 2, 60
PK_Q_MIN, PK_Q_MAX = 1, 6
PK_FAKTOREN = (2, 3, 4)
PK_RABATT_WERTE = (0.0, 0.05, 0.1, 0.15, 0.2, 0.25, 0.3, 0.4, 0.5)
PK_EPS_WERTE = (0.0, 0.5, 1.0, 2.0)

CAP_G_MIN, CAP_G_MAX = 1, 6
CAP_FAHRT = ("hart", 0.3, 0.1, 0.03)

ANSICHTEN = ("aktion", "filiale", "grosspackung", "stueckgrenze")
ANSICHT_NAMEN = {"aktion": "Aktion und Loch", "filiale": "Was die Filiale sieht", "grosspackung": "Großpackung",
                 "stueckgrenze": "Stückgrenze und Hamsterkäufe"}

# --- Prüfläufe der Filiale (Simulation mit SplitMix64) -----------------------------------------------------------------------------------------
HAUSHALTE = 400                 # Haushalte der Filiale (je Typ 100)
WOCHEN = 1040                   # simulierte Wochen
EINSCHWING = 104                # Wochen, die vor der Auswertung verworfen werden
AUSWERTUNG_AB = 260             # erste Woche der Auswertung (nach Einschwingzeit; die Regressionsregel braucht bis zu 208 Wochen Vorlauf)
LAEUFE_TABELLE = 20             # Läufe je Zelle der gefrorenen Filiale-Tabelle (Zufalls-Seeds 7000 bis 7019)
SEEDS_ABSTIMMUNG = tuple(range(9000, 9006))   # Zufalls-Seeds, auf denen die Prognoseregeln abgestimmt wurden (getrennt von der Bewertung)
SEEDS_BEWERTUNG = tuple(range(7000, 7000 + LAEUFE_TABELLE))
MA_LANG, ES_ALPHA, KAL_FENSTER, KAL_FOLGEWOCHEN = 52, 0.05, 208, 6

# --- Prüfsimulation des Haushaltsmodells -------------------------------------------------------------------------------------------------------
PRUEF_WIEDERHOLUNGEN = 160      # Preispfade
PRUEF_HAUSHALTE = 3000          # Haushalte je Preispfad
PRUEF_WOCHEN = 12               # Folgewochen

# --- gefrorene Tabellen (tools/vzk_make_tabellen.py) ----------------------------------------------------------------------------------------------
DATEIEN = {
    "abbau": "vzk_tab_abbau.json",
    "zufall": "vzk_tab_zufall.json",
    "filiale": "vzk_tab_filiale.json",
    "grosspackung": "vzk_tab_grosspackung.json",
    "stueckgrenze": "vzk_tab_stueckgrenze.json",
}

# --- Farben ------------------------------------------------------------------------------------------------------------------------------------
COLOR_AKTION = "#C0562B"
COLOR_REGULAER = "#6C7A89"
COLOR_VERSCHIEBUNG = "#2F6B65"
COLOR_MEHRVERBRAUCH = "#C9A227"
COLOR_NOTKAUF = "#4C78A8"
COLOR_VERDERB = "#8E5BA8"
COLOR_REST = "#B0B0B0"
COLOR_LINE = "#4C78A8"

# --- Presets (Schnellstart) ----------------------------------------------------------------------------------------------------------------------
# Angegeben sind nur die Werte, die vom Standard abweichen. Voreinstellung ist das erste Preset („Verbrauch fest“).
PRESETS = {
    "Verbrauch fest": {},
    "Verbrauch reagiert (ε 1)": {"eps": 1.0},
    "Verbrauch reagiert stark (ε 2)": {"eps": 2.0},
    "Mit Verderb": {"sigma": 0.1},
    "Nur Vorratshaushalte": {"mischung": "vorrat"},
    "Nur hohe Lagerkosten": {"mischung": "nur_h03"},
    "Kalender bekannt": {"ansicht": "filiale", "regel": "kal"},
    "Großpackung, kurze Haltbarkeit": {"ansicht": "grosspackung", "pk_h": 7, "pk_rabatt": 0.2},
    "Stückgrenze 2": {"ansicht": "stueckgrenze", "cap_g": 2},
}
PRESET_HELP = {
    "Verbrauch fest": "Voreinstellung: der Verbrauch hängt nicht vom Vorrat ab (ε = 0), 30 % Rabatt in 5 % der Wochen, vier Haushaltstypen, kein Verderb. "
                                   "Das Loch nach der Aktion ist hier zum Teil Konstruktion.",
    "Verbrauch reagiert (ε 1)": "Die Verbrauchsrate verdoppelt sich bei vollem Lager (ε = 1): Das Loch wird kleiner. Der Wert von ε ist nicht gemessen.",
    "Verbrauch reagiert stark (ε 2)": "Die Verbrauchsrate verdreifacht sich bei vollem Lager (ε = 2). Der Wert von ε ist nicht gemessen.",
    "Mit Verderb": "Jedes Stück im Lager verdirbt mit 10 % je Woche: Ein Teil des Mehrabsatzes wird nie verbraucht.",
    "Nur Vorratshaushalte": "Nur die zwei Typen mit den niedrigsten Lagerkosten (0,01 und 0,03): Gegenfall, hier ist der Mehrabsatz am größten.",
    "Nur hohe Lagerkosten": "Nur der Typ mit Lagerkosten 0,3 je Stück und Woche: Gegenfall, der Mehrabsatz ist klein im Vergleich zu den Typen mit niedrigeren Lagerkosten.",
    "Kalender bekannt": "Ansicht „Was die Filiale sieht“: Die Prognose kennt den Aktionskalender (Regression auf Aktion und sechs Folgewochen).",
    "Großpackung, kurze Haltbarkeit": "Ansicht „Großpackung“: Haltbarkeit 7 Tage, Rabatt 20 % auf die Großpackung.",
    "Stückgrenze 2": "Ansicht „Stückgrenze“: höchstens 2 Stück je Fahrt, keine weitere Fahrt möglich.",
}
