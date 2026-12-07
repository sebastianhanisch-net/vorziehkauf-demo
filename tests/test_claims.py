"""Zahl -> Test: jede Zahl, die README, App-Texte oder Verdikte aus den Messungen der Demo nennen, steht hier als Prüfung.

Die Haushaltsrechnung ist exakt (kein Zufall) und plattformfest bis auf Rundung: Zahlen als gerundeter Wert mit Abstand zur Rundungsgrenze oder als Zählung. Filiale, Raster der
Großpackung und Zufallsraster stammen aus den gefrorenen Dateien (SplitMix64, bitgleich) und werden hier gelesen, nicht neu gewürfelt. Ein Satz der README, dessen Zahl hier nicht
vorkommt, ist ein Fehler; dazu prüft `test_readme_nennt_die_gemessenen_zahlen` Stichworte der README gegen die gerechneten Werte.

Die Handwerte (Brüche, Aufzählungen) stehen in test_handbeispiele.py, die Orakel in test_oracle_vorziehkauf.py."""

import math
import re
from pathlib import Path

import numpy as np
import pytest

import vzk_constants as C
import vzk_evaluation as E
import vzk_frozen as F
import vzk_model as M
import vzk_pack as P
import vzk_rng as R
import vzk_store as ST
import vzk_tabellen as TAB
import vzk_texts as T

ORDNER = Path(__file__).resolve().parent.parent
README = (ORDNER / "README.md").read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def standard():
    """Standardzelle: σ = 0, q = 5 %, δ = 30 %, vier Typen, ε = 0, 1, 2 (Wochen bis 52)."""
    return {eps: E.aktion(E.Haushaltsmodell(eps=eps)) for eps in (0.0, 0.25, 0.5, 1.0, 2.0)}


def _fast(x, ziel, tol=0.051):
    return abs(x - ziel) < tol


# --- E1: Mehrabsatz und Abbau ----------------------------------------------------------------------------------------------------------------------------
def test_zahl_standardzelle_mehrabsatz_und_abbau(standard):
    a = standard[0.0]
    assert _fast(a["U"], 4.31, 0.005) and _fast(a["basis"], 0.869, 0.0005) and _fast(100 * a["U"] / a["basis"], 496, 0.5)
    assert [round(a["abbau"][w], 1) for w in (4, 8, 26)] == [53.2, 79.7, 92.6]
    assert _fast(a["minderkauf52"], 3.99, 0.005)


def test_zahl_zwoelf_zellen_bei_eps0_spanne_des_abbaus():
    z = F.raster_zaehlung()
    assert z["zellen"] == 12 and _fast(z["abbau0_min"], 55.6) and _fast(z["abbau0_max"], 95.1)


# --- E2: Verbrauch reagiert auf Vorrat ----------------------------------------------------------------------------------------------------------------------
def test_zahl_abbau_und_mehrabsatz_je_eps(standard):
    erwartet = {0.0: (92.6, 4.31, 53.2), 0.25: (82.7, 3.71, 58.9), 0.5: (78.4, 2.98, 67.2), 1.0: (67.4, 2.37, 64.1), 2.0: (44.5, 2.17, 43.6)}
    for eps, (ab26, u, ab4) in erwartet.items():
        a = standard[eps]
        assert _fast(a["abbau"][26], ab26) and _fast(a["U"], u, 0.006) and _fast(a["abbau"][4], ab4), eps


def test_zahl_abbau_nach_vier_wochen_steigt_zunaechst_dann_faellt_er(standard):
    ab4 = [standard[e]["abbau"][4] for e in (0.0, 0.25, 0.5, 1.0, 2.0)]
    assert ab4[0] < ab4[1] < ab4[2] and ab4[3] < ab4[2] and ab4[4] < ab4[3]


def test_zahl_loch_in_52_wochen_je_eps(standard):
    assert [round(standard[e]["minderkauf52"], 2) for e in (0.0, 0.5, 1.0, 2.0)] == [3.99, 2.34, 1.60, 0.96]


def test_zahl_zerlegung_bei_eps_1_und_2_und_mit_verderb(standard):
    z1, z2 = standard[1.0]["zerl"], standard[2.0]["zerl"]
    assert (round(z1["verschiebung"], 1), round(z1["mehrverbrauch"], 1), round(z1["notkaeufe"], 1)) == (67.4, 14.1, 18.5)
    assert (round(z2["verschiebung"], 1), round(z2["mehrverbrauch"], 1), round(z2["notkaeufe"], 1)) == (44.5, 24.3, 31.2)
    z0 = standard[0.0]["zerl"]
    assert (round(z0["verschiebung"], 1), round(z0["notkaeufe"], 1)) == (92.6, 7.4) and abs(z0["mehrverbrauch"]) < 1e-9 and abs(z0["verderb"]) < 1e-9
    v = E.aktion(E.Haushaltsmodell(sigma=0.1))["zerl"]
    assert (round(v["verschiebung"], 1), round(v["notkaeufe"], 1), round(v["verderb"], 1)) == (66.8, 17.9, 15.2)
    for z in (z0, z1, z2, v):
        assert abs(sum(z.values()) - 100) < 1e-9                                            # die fünf Posten ergeben 100 %


def test_zahl_zerlegung_je_horizont_restbestand_ist_ein_lebender_posten(standard):
    rest = [M.zerlegung(standard[0.0]["mittel"], w)["rest"] for w in (2, 4, 8, 13, 26)]
    assert [round(x, 1) for x in rest[:4]] == [63.3, 40.8, 13.3, 1.8] and abs(rest[4]) < 0.01
    rest1 = [M.zerlegung(standard[1.0]["mittel"], w)["rest"] for w in (2, 4, 8)]
    assert [round(x, 1) for x in rest1] == [21.3, 3.8, 0.1]


def test_zahl_wochen_bis_50_90_99_prozent_des_lochs():
    profil = {p["eps"]: p for p in F.abbau_tabelle()["profil"]}
    assert profil[0.0]["wochen_50_90_99"] == [4, 9, 15] and profil[1.0]["wochen_50_90_99"] == [2, 4, 6]
    assert [round(x, 2) for x in profil[0.0]["minderkauf"][:8]] == [0.77, 0.60, 0.50, 0.42, 0.36, 0.31, 0.26, 0.21]


def test_zahl_raster_zaehlungen_ueber_zwoelf_zellen():
    z = F.raster_zaehlung()
    assert z["eps"] == [0.0, 0.25, 0.5, 1.0, 2.0] and z["fallend"] == 12 and z["u_kleiner"] == 10
    assert [z["unter50"][e] for e in z["eps"]] == [0, 0, 2, 4, 12] and [z["unter25"][e] for e in z["eps"]] == [0, 0, 0, 0, 2]
    zeilen = [x for x in F.abbau_tabelle()["raster"] if x["eps"] == 2.0 and x["abbau26"] < 25]
    assert len(zeilen) == 2 and all(x["sigma"] == 0.1 and x["U"] < 0.3 for x in zeilen)             # beide mit Verderb, kleiner Mehrabsatz


def test_zahl_schwellensuche_erstes_eps_unter_50_25_10_prozent():
    erg = {(z["sigma"], z["q"]): z for z in F.schwelle_ergebnis()}
    assert [erg[(0.0, 0.05)][f"eps{s}"] for s in (50, 25, 10)] == [1.75, 3.0, 3.25]
    assert [erg[(0.1, 0.05)][f"eps{s}"] for s in (50, 25, 10)] == [0.75, 2.75, 3.0]
    assert [erg[(0.0, 0.2)][f"eps{s}"] for s in (50, 25, 10)] == [2.0, 3.25, 4.0]
    assert [erg[(0.1, 0.2)][f"eps{s}"] for s in (50, 25, 10)] == [1.25, 2.5, 3.0]
    assert F.schwelle_bereich(25) == (2.5, 3.25)
    anteile = [z["u_anteil25"] for z in erg.values()]
    assert 39 < min(anteile) < 40 and 68 < max(anteile) < 70                                         # Mehrabsatz dort: 40 bis 69 % des Werts bei ε = 0


def test_zahl_zufallsraster_300_parametersaetze():
    z = F.zufall_auswertung()
    assert (z["anzahl"], z["gueltig"], z["ohne_mehrabsatz"]) == (300, 298, 2)
    assert _fast(z["median"], 57.9) and _fast(z["q10"], 42.7) and _fast(z["q90"], 75.4) and _fast(z["minimum"], 15.3)
    assert _fast(100 * z["unter50"], 23.8) and _fast(100 * z["unter25"], 1.7) and z["anzahl_unter25"] == 5 and z["unter10"] == 0
    assert _fast(z["rang_eps"], -0.72, 0.006) and _fast(z["rang_sigma"], -0.52, 0.006)
    assert [round(b["median"], 1) for b in z["baender"]] == [67.7, 57.2, 46.1]


def test_zahl_haushaltstypen_in_der_standardzelle():
    typen = F.abbau_tabelle()["typen"]
    e0 = [t for t in typen if t["eps"] == 0.0]
    assert [round(t["U"], 2) for t in e0] == [8.46, 5.91, 1.90, 0.97] and [round(t["abbau26"], 1) for t in e0] == [98.2, 91.1, 89.1, 59.4]
    e1 = [t for t in typen if t["eps"] == 1.0]
    assert [round(t["U"], 2) for t in e1] == [3.74, 2.85, 1.92, 0.98] and [round(t["abbau26"], 1) for t in e1] == [73.6, 74.8, 52.7, 51.2]
    assert [t["kaufziel"] for t in e0] == [14, 9, 4, 2]
    assert round(100 * (e0[0]["U"] + e0[1]["U"]) / sum(t["U"] for t in e0)) == 83 and round(100 * (e1[0]["U"] + e1[1]["U"]) / sum(t["U"] for t in e1)) == 69


def test_zahl_lagergrenze_14_gegen_28():
    lz = F.lager_zaehlung()
    assert (lz["vergleiche16"], lz["unveraendert16"], lz["breit"], lz["binden_breit"]) == (16, 15, 80, 35)
    assert [(z["sigma"], z["q"], z["delta"], z["eps"]) for z in lz["binden16"]] == [(0.0, 0.05, 0.5, 0.0)]
    z = lz["binden16"][0]
    assert (z["kaufziel_14"], z["kaufziel_28"]) == (14, 21) and _fast(z["U_14"], 9.02, 0.006) and _fast(z["U_28"], 12.27, 0.006)
    assert _fast(lz["faktor_min"], 1.07, 0.006) and _fast(lz["faktor_max"], 2.29, 0.006)


# --- E3: Haushalt gegen Filiale ------------------------------------------------------------------------------------------------------------------------------
def test_zahl_haushalt_gegen_filiale(standard):
    g5, g7 = E.gewinn(standard[0.0], 0.5), E.gewinn(standard[0.0], 0.7)
    assert _fast(g5["haushalt"], 0.89, 0.006) and _fast(g5["filiale"], -1.04, 0.006) and _fast(g7["filiale"], -1.10, 0.006)
    g2 = E.gewinn(standard[2.0], 0.5)
    assert _fast(g2["haushalt"], 0.47, 0.006) and _fast(g2["filiale"], -0.20, 0.006)


def test_zahl_gewinnaenderung_in_sechzehn_zeilen():
    z5, z7 = F.gewinn_zaehlung(0.5), F.gewinn_zaehlung(0.7)
    assert (z5["zeilen"], z5["nicht_negativ"], z7["nicht_negativ"]) == (16, 4, 0)
    assert all(x["delta"] == 0.1 and (x["sigma"] == 0.1 or x["eps"] > 0) for x in z5["zeilen_nicht_negativ"])
    assert [round(x["filiale"], 3) for x in z5["zeilen_nicht_negativ"]] == [0.022, 0.001, 0.017, 0.043]


# --- E4: Filiale -----------------------------------------------------------------------------------------------------------------------------------------------------
def test_zahl_prognosefehler_im_basisszenario():
    s = F.filiale_szenario("basis")["regeln"]
    assert round(s["ma4"]["rmse"][0], 1) == 153.0 and round(s["ma4"]["boden"][0], 1) == 4.8 and round(s["ma4"]["rmse"][0] / s["ma4"]["boden"][0]) == 32
    assert round(s["ma52"]["rmse"][0], 1) == 133.5 and round(s["ma52"]["boden"][0], 1) == 4.4 and round(s["es"]["rmse"][0], 1) == 135.3
    assert round(s["kal"]["rmse"][0], 1) == 51.0 and s["kal"]["rmse"][0] > 10 * s["kal"]["boden"][0]              # der Boden ohne Aktionen wird auch mit Kalender nicht erreicht


def test_zahl_boden_ohne_aktionen_liegt_zwischen_3_4_und_4_8_prozent_und_kalender_erreicht_ihn_nie():
    boeden, abstand = [], []
    for s in F.filiale_tabelle()["szenarien"]:
        for regel, x in s["regeln"].items():
            boeden.append(x["boden"][0])
        abstand.append(s["regeln"]["kal"]["rmse"][0] / s["regeln"]["kal"]["boden"][0])
    assert round(min(boeden), 1) == 3.4 and round(max(boeden), 1) == 4.8 and min(abstand) > 3


def test_zahl_prognosefehler_mit_kalender_in_den_szenarien():
    kal = {k: F.filiale_szenario(k)["regeln"]["kal"] for k in ("eps1", "verderb", "haeufig")}
    assert round(kal["eps1"]["rmse"][0], 1) == 16.5 and round(kal["verderb"]["rmse"][0], 1) == 14.1 and round(kal["haeufig"]["rmse"][0], 1) == 48.7
    assert round(F.filiale_szenario("eps1")["regeln"]["ma4"]["rmse"][0], 1) == 94.4


def test_zahl_bestellschwankung_haengt_an_der_regel():
    s = F.filiale_szenario("basis")["regeln"]
    assert (round(s["ma4"]["verh1_ohne"][0], 2), round(s["ma4"]["verh1"][0], 2)) == (2.51, 2.58)
    assert round(s["ma52"]["verh1"][0], 2) == round(s["ma52"]["verh1_ohne"][0], 2) == 1.08
    assert round(s["es"]["verh1"][0], 2) == round(s["es"]["verh1_ohne"][0], 2) == 1.21
    assert round(s["kal"]["verh1"][0], 2) == 5.25                                                       # Regelartefakt der Bestellregel der Vormessung
    assert (round(s["kal"]["kal_verh1"][0], 2), round(s["kal"]["kal_verh2"][0], 2), s["kal"]["kal_negativ"]) == (1.06, 1.08, 20)


# --- E5: Großpackung ---------------------------------------------------------------------------------------------------------------------------------------------
def test_zahl_mindestrabatt_im_beispiel():
    p = E.Packung(lam=0.5, H=14, q=4, faktor=3)
    r = [E.packung(E.Packung(lam=0.5, H=14, q=4, faktor=3, eps=e))["rstar"] for e in (0.0, 0.5, 1.0, 2.0)]
    assert [round(100 * x, 1) for x in r] == [35.2, 22.0, 13.2, 4.4] and _fast(E.packung(p)["rel"], 0.583, 0.0006)


def test_zahl_keine_verluste_ab_lambda_h_durch_m_1_5_im_raster():
    n = [F.pack_klasse_ab_schwelle(b) for b in ("schmal", "vormessung", "breit")]
    assert [(x["verluste"], x["faelle"]) for x in n] == [(0, 1067), (0, 1676), (0, 2006)]


def test_zahl_feines_gitter_ab_1_5_liegt_am_rand():
    g = F.pack_gitter_ab_schwelle()
    assert (g["punkte"], g["ueber_5"]) == (10039, 1) and round(100 * g["groesstes"]["rstar"], 2) == 5.01 and (g["groesstes"]["m"], g["groesstes"]["H"]) == (3, 2)


def test_zahl_immer_nehmen_haengt_an_der_rasterbreite():
    b = {n: F.pack_breite(n) for n in ("schmal", "vormessung", "breit")}
    assert [round(100 * b[n]["mehrkosten_alle"], 1) for n in b] == [40.8, 48.9, 53.2]
    assert [round(100 * b[n]["verlustanteil"], 1) for n in b] == [57.0, 54.0, 53.1]


def test_zahl_klassen_unter_lambda_h_durch_m_1_5():
    k = {n: F.pack_breite(n)["klassen"] for n in ("schmal", "vormessung", "breit")}
    for n in k:
        assert [x["faelle"] for x in k[n]] and k[n][0]["verluste"] / k[n][0]["faelle"] > 0.98          # unter 0,5: fast immer teurer
    assert [round(100 * k["vormessung"][2]["verluste"] / k["vormessung"][2]["faelle"], 1)] == [4.2]    # 1 bis 1,5: 28 von 661


# --- E6: Stückgrenze ----------------------------------------------------------------------------------------------------------------------------------------------
def test_zahl_harte_grenze_und_mit_ausweichen():
    anteil = {(g, f): round(F.stueck_anteil(0.0, g, f)) for g in (4, 2, 1) for f in ("hart", 0.1, 0.03)}
    assert [anteil[(g, "hart")] for g in (4, 2, 1)] == [54, 25, 5]
    assert [anteil[(g, 0.1)] for g in (4, 2, 1)] == [97, 88, 80] and [anteil[(g, 0.03)] for g in (4, 2, 1)] == [98, 96, 97]
    assert [round(F.stueck_zeile(0.0, g, "hart")["abbau26"], 1) for g in (4, 2, 1)] == [88.7, 85.7, 70.4]


def test_zahl_bei_eps_halb_liegt_der_mehrabsatz_mit_grenze_manchmal_ueber_dem_ohne_grenze():
    ueber = [z for z in F.stueckgrenze_tabelle()["zeilen"] if z["eps"] == 0.5 and z["g"] is not None and z["U"] > F.stueck_zeile(0.5, None, None)["U"]]
    assert len(ueber) == 6 and max(100 * z["U"] / F.stueck_zeile(0.5, None, None)["U"] for z in ueber) < 106
    assert not [z for z in F.stueckgrenze_tabelle()["zeilen"] if z["eps"] == 0.0 and z["g"] is not None and z["U"] > F.stueck_zeile(0.0, None, None)["U"]]


# --- Korrigierte Aussagen nach der unabhängigen Aussagenprüfung (Zählung und Messung, nicht nur Wortlaut) ---------------------------------------------------
def test_feldwerte_nur_bei_hohem_eps_oder_hohem_verderb_und_mehrabsatz_nicht_klein():
    """Unter 25 % Abbau: in den vier Schwellenzellen erst bei ε ab 2,5, im Zufallsraster nur mit hohem Verderb; der Mehrabsatz ist absolut nicht klein."""
    u = []
    for z in F.abbau_tabelle()["schwelle"]:
        eps, abbau, mehrabsatz = next(r for r in z["reihe"] if r[1] is not None and r[1] < 25)
        assert eps >= 2.5
        u.append(mehrabsatz)
    assert round(min(u), 2) == 1.15 and round(max(u), 2) == 1.70                                       # absolut 1,15 bis 1,70 Stück je Haushalt
    unter = [m for m in F.zufall_tabelle()["maerkte"] if m["U"] >= 0.05 and m["abbau26"] < 25]
    assert len(unter) == 5 and round(min(m["sigma"] for m in unter), 3) == 0.109                       # alle fünf mit Verderb σ ≥ 0,109
    assert sorted(round(m["eps"], 2) for m in unter) == [0.27, 1.16, 1.42, 1.48, 1.5]                  # einer nur mit ε = 0,27
    assert 0.4 < min(m["U"] for m in unter) < 0.5 and 2.2 < max(m["U"] for m in unter) < 2.3           # Mehrabsatz 0,42 bis 2,22
    for text in ("1,15 bis 1,70 Stück", "σ ≥ 0,109", "nicht klein", "nicht gemessen"):
        assert text in README, text


def test_typ_mit_hohen_lagerkosten_kauft_mehr_als_sonst_nur_viel_weniger_als_die_anderen_typen():
    a = E.aktion(E.Haushaltsmodell(mischung="nur_h03"))
    assert round(100 * a["U"] / a["basis"]) == 149 and round(a["U"], 2) == 0.97                          # +149 % der eigenen Wochenmenge 0,65, nicht „kaum mehr“
    m = M.loesen(1.0, 0.3, 0.0, 0.0, 0.05, 0.3, 14)
    assert (int(m["pol"][0, 0]), int(m["pol"][0, 1])) == (1, 2)                                          # Kaufziel bei leerem Lager: 1 regulär, 2 in der Aktion
    assert "Kaufziel 2 statt 1" in T.erklaerung_politik(E.aktion(E.Haushaltsmodell())) and "kaum mehr als" not in T.erklaerung_politik(E.aktion(E.Haushaltsmodell()))


def test_prognoseregeln_sind_fest_und_liegen_am_rand_des_abstimmungsrasters():
    """Die „abgestimmte“ Fassung wird nirgends ausgewertet; gezählt wird, wie die festen Werte auf den Abstimmungs-Seeds abschneiden."""
    sz = F.filiale_tabelle()["szenarien"]
    assert len(sz) == 4
    assert all(s["abstimmung"][f]["beste"] == s["abstimmung"][f]["fest"] for s in sz for f in ("MA", "ES"))        # 52 und 0,05: in 4 von 4 der beste Kandidat
    besser = [s for s in sz if s["abstimmung"]["KAL"]["beste"] != s["abstimmung"]["KAL"]["fest"]]
    assert len(besser) == 3 and all(s["abstimmung"]["KAL"]["beste"] == {"k": 208, "g": 4} for s in besser)        # Folgewochen 4 statt 6 in 3 von 4
    assert (C.MA_LANG, C.ES_ALPHA, C.KAL_FENSTER, C.KAL_FOLGEWOCHEN) == (52, 0.05, 208, 6)
    assert "**fest**" in README and "3 von 4 Szenarien" in README and "abgestimmte Fassung wird nicht ausgewertet" in README


def test_gegenprobe_gilt_nur_fuer_den_ersten_typ_und_das_gitter_hat_seine_grenzen():
    assert "nur für den ersten der gewählten Haushaltstypen" in T.EXAKT_SIM and "für den ersten der gewählten Haushaltstypen" in README
    assert (TAB.GRUND_M[0], TAB.GRUND_M[-1]) == (2, 24) and (TAB.GRUND_H[0], TAB.GRUND_H[-1]) == (2, 40)
    assert (round(TAB.GRUND_LAMBDA[0], 2), round(TAB.GRUND_LAMBDA[-1], 2)) == (0.25, 4.0)
    assert "Normalpackung 1 Stück, Großpackung 2 bis 24 Einheiten, λ 0,25 bis 4, H 2 bis 40" in README
    assert "Großpackung 2 bis 24 Einheiten, λ 0,25 bis 4, H 2 bis 40" in E.verdict_schwelle()[1]


def test_stueckgrenze_billiges_ausweichen_laesst_96_bis_98_prozent_und_bei_eps_halb_ueber_dem_wert():
    rest = [round(F.stueck_anteil(0.0, g, 0.03)) for g in (4, 2, 1)]
    assert (min(rest), max(rest)) == (96, 98) and "bleiben 96 bis 98 %" in README and "Bei ε = 0 wirkt die Grenze als Obergrenze" in README
    assert "Eine Grenze wirkt als Obergrenze; sobald" not in README


def test_gewinnverdikt_nennt_die_voraussetzungen_und_die_abhaengigkeit_von_rabatt_und_einstandspreis(standard):
    a = standard[0.0]
    text = E.verdict_gewinn(E.gewinn(a, 0.5), a, F.gewinn_zaehlung(0.5))[1]
    assert "Rabatt und Einstandspreis" in text and "ohne neue Käufer" in text and "4 Zeilen nicht negativ" in text


def test_zerlegung_bei_eps_0_ist_nur_in_der_standardzelle_fast_alles_verschiebung(standard):
    z = F.raster_zaehlung()
    assert round(standard[0.0]["zerl"]["verschiebung"], 1) == 92.6 and round(z["abbau0_min"], 1) == 55.6 and round(z["abbau0_max"], 1) == 95.1
    assert "in der Standardzelle fast alles Verschiebung (92,6 %)" in (Path(__file__).resolve().parent.parent / "app.py").read_text(encoding="utf-8")


# --- README gegen die Rechnung -----------------------------------------------------------------------------------------------------------------------------------
def test_readme_hat_keine_todo_marken():
    assert "TODO" not in README


def test_readme_nennt_die_gemessenen_zahlen(standard):
    """Stichworte der README, jeweils aus der Rechnung formatiert (dieselben Funktionen wie die App)."""
    a0, a1, a2 = standard[0.0], standard[1.0], standard[2.0]
    for text in (E.zahl(a0["U"]), E.prozent(a0["abbau"][26]), E.prozent(a0["abbau"][4]), E.prozent(a1["abbau"][26]), E.prozent(a2["abbau"][26]),
                 E.zahl(a2["U"]), E.zahl(a1["U"]), E.prozent(a1["zerl"]["mehrverbrauch"]), E.prozent(a2["zerl"]["notkaeufe"])):
        assert text in README, text
    z = F.zufall_auswertung()
    assert E.prozent(z["median"]) in README and E.prozent(100 * z["unter25"]) in README
    g = E.gewinn(a0, 0.5)
    assert E.zahl(g["haushalt"]) in README and E.zahl(-g["filiale"]) in README


def test_app_text_nennt_die_schwelle_aus_derselben_tabelle():
    text = T.grenzen_text()
    lo, hi = F.schwelle_bereich(25)
    assert f"{E.kurz(lo)} bis {E.kurz(hi)}" in text


# --- Definitionen und Aufzählungen der README (Nachtrag nach der Liste der Auffälligkeiten zur Erklärseite, 2026-12-07) ------------------------------------
def test_die_14_im_verbrauchsterm_ist_ein_fester_bezug_und_keine_lagergrenze():
    """Die Rate λ · (1 + ε · Iₐ / 14) hängt nicht von der Lagergrenze K ab: bei K = 28 und ε = 1 ist sie beim vollen Lager das Dreifache der Grundrate."""
    for imax in (7, 14, 28):
        tb = M.tabellen(1.0, 0.0, 1.0, imax)
        assert tb["wish"][imax] == pytest.approx(1 + imax / 14)
        assert tb["wish"][7] == pytest.approx(1.5)
    assert tb["wish"][28] == pytest.approx(3.0) and tb["wish"][14] == pytest.approx(2.0)
    assert E.tabelle_verbrauch(1.0, 28)[-1] == dict(Vorrat=28, Verbrauchsrate="3,00")
    for text in ("feste Bezug von ε", "keine Lagergrenze", "K = 7, 21 und 28", "dreimal die Grundrate"):
        assert text in README, text
    assert "keine Lagergrenze" in T.KONVENTIONEN and "Lagergrenze 14 (Voreinstellung" not in T.KONVENTIONEN


def test_modell_kennt_keinen_nutzen_aus_dem_verbrauch():
    """Die Bellman-Gleichung des Modells enthält nur Kaufpreis, Lagerkosten und Fehlmengenkosten; ε wirkt über C auf Lager- und Fehlmengenkosten."""
    tb = M.tabellen(1.0, 0.1, 1.0)
    m = M.loesen(1.0, 0.1, 0.1, 1.0, 0.05, 0.3)
    assert np.allclose(m["r"], -0.1 * tb["end"] - C.FEHLMENGE * tb["short"])               # Ertrag nach dem Kauf = −(Lager- + Fehlmengenkosten), kein Verbrauchsterm
    assert "Einen eigenen Nutzen aus dem Verbrauch gibt es im Modell nicht" in README and "Ein eigener Nutzen aus dem" in T.KONVENTIONEN


def test_fehlender_verbrauchsnutzen_ist_als_bewusste_vereinfachung_und_grenze_der_aussage_genannt():
    """Entscheidung des Nutzers 2026-12-07: README, Konventionen, Grenzen und Festwerte sagen, dass mehr Verbrauch im Modell keinen Wert hat."""
    for text in ("bewusste Vereinfachung und Grenze der Aussage", "Ein Haushalt, der mehr verbraucht, hat davon im Modell keinen Wert", "kein Maß für den Wert der Aktion für den Haushalt"):
        assert text in README, text
    for text in ("bewusste Vereinfachung und Grenze der Aussage", "Ein Haushalt, der mehr verbraucht, hat davon im Modell **keinen Wert**"):
        assert text in T.KONVENTIONEN, text
    assert "bewusste Vereinfachung und Grenze der Aussage" in T.grenzen_text() and "ein Haushalt, der mehr verbraucht, hat davon im Modell keinen Wert" in T.FESTWERTE
    assert "ist nicht gemessen" in README.split("Kein Nutzen aus dem Verbrauch (bewusste Vereinfachung und Grenze der Aussage).")[1].split("\n")[0]


def test_quellentafel_nennt_titel_fundstelle_und_lesestufe_und_stimmt_mit_der_readme_ueberein():
    """Jede Quelle der Tafel hat Titel, Zeitschrift und Band/Seiten (oder Arbeitspapier-Nummer) und eine Lesestufe; dieselben Fundstellen stehen in der README. Marke „unter 25 %“ mit Quelle."""
    erwartet = {  # Fundstelle (wie in der Tafel) -> erwartete Lesestufe (Beginn)
        "International Journal of Research in Marketing 25(3):201–214": "K",
        "Marketing Science 23(3):317–334": "K",
        "Journal of Marketing Research 37(3):383–395": "K",
        "Journal of Marketing Research 35(3):390–398": "K/S",
        "Marketing Science 18(4):504–526": "K",
        "Econometrica 74(6):1637–1673": "V",
        "Journal of Consumer Research 50(4):663–682": "T",
        "IFS Working Paper W20/34": "V",
        "Management Science 43(4):546–558": "K",
    }
    tafel = T.literatur_tabelle()
    assert len(tafel) == len(erwartet)
    for fundstelle, stufe in erwartet.items():
        zeile = [z for z in tafel if fundstelle in z["Quelle"]]
        assert len(zeile) == 1, fundstelle
        assert "„" in zeile[0]["Quelle"] and zeile[0]["Lesestufe"].startswith(stufe), fundstelle        # Titel in Anführungszeichen, Lesestufe ehrlich
        assert fundstelle in README, fundstelle
    van_heerde_2000 = [z for z in tafel if "37(3):383–395" in z["Quelle"]][0]
    assert "Vorfassung" in van_heerde_2000["Lesestufe"] and "99B36" in van_heerde_2000["Quelle"] and "99B36" in README
    assert "37(3):383–395" in T.grenzen_text() and "Einordnung, kein Test" in T.grenzen_text()           # Quelle der Marke „unter 25 %“
    assert "Die Marke ist deshalb eine Einordnung, kein Test" in README and "obere Grenze der zweiten Spanne" in README
    assert "25(3):201–214" in T.MARKENWECHSEL


def test_mehrverbrauch_ist_der_zuwachs_des_verbrauchswunsches_nicht_des_gedeckten_verbrauchs(standard):
    """Der gedeckte Verbrauch steigt um ΔW − ΔF, also um Mehrverbrauch plus weniger Notkäufe."""
    for eps in (1.0, 2.0):
        a = standard[eps]
        hz, z = a["hz"], a["zerl"]
        assert hz["dcons"] == pytest.approx(hz["dwish"] - hz["dshort"], abs=1e-12)
        assert z["mehrverbrauch"] + z["notkaeufe"] == pytest.approx(100 * hz["dcons"] / hz["U"], abs=1e-9)
        assert z["notkaeufe"] > 0 and z["mehrverbrauch"] < 100 * hz["dcons"] / hz["U"]      # der gedeckte Verbrauch steigt stärker als der Verbrauchswunsch
    for text in ("Zuwachs des Verbrauchswunsches (ΔW), nicht des gedeckten Verbrauchs", "um ΔW_w − ΔF_w, also um Mehrverbrauch plus weniger Notkäufe"):
        assert text in README, text


def test_formel_bilanz_steht_in_einer_zeichenkette_im_quelltext():
    """Der Abgleich der Erklärseite (explainer_drift) sucht jede Formel als Ganzes im Quelltext; zwei Teilstücke fänden sie nicht."""
    quelltext = re.sub(r"\s+", "", (ORDNER / "vzk_texts.py").read_text(encoding="utf-8"))
    assert "\n" not in T.FORMEL_BILANZ and "\\begin{aligned}" in T.FORMEL_BILANZ and "\\end{aligned}" in T.FORMEL_BILANZ
    assert re.sub(r"\s+", "", T.FORMEL_BILANZ) in quelltext
    for teil in ("V_w", "\\Delta W_w", "-\\,\\Delta F_w", "\\Delta S_w", "\\Delta R_w"):
        assert teil in T.FORMEL_BILANZ
    assert "%" not in "".join([T.FORMEL_BELLMAN, T.FORMEL_KOSTEN, T.FORMEL_UEBERGANG, T.FORMEL_BILANZ, T.FORMEL_PACK, T.FORMEL_STUECK, T.FORMEL_BESTELLUNG, T.FORMEL_KALENDER])


def test_symbole_unter_den_formeln_doppeln_die_lesehilfe_nicht():
    """Die Lesehilfe (Anfang des 📐-Expanders, aus der Spezifikation der Erklärseite erzeugt) führt die Symbole der Haupt-Formeln; `T.SYMBOLE` nur den Rest."""
    app = (ORDNER / "app.py").read_text(encoding="utf-8")
    block = app.split("# erklaerseite:lesehilfe:start")[1].split("# erklaerseite:lesehilfe:end")[0] if "# erklaerseite:lesehilfe:start" in app else ""
    if block:                                                                                        # der Block steht erst nach `set_demo_explainer.py --apply` in der App
        for symbol in ("$I$", "$K$", "$\\delta$", "$h$", "$\\sigma$", "$U$", "$V_w$", "$m$"):
            assert symbol in block, symbol
    zellen = [s for s, _ in T.SYMBOLE]
    for alt in ("I, Iₐ", "K", "p, c_p", "δ, q, π", "C, λ, ε", "h, f", "σ, β", "U", "m, q, H, r*"):
        assert alt not in zellen, alt
    assert not any("V_w" in z or "ΔW_w" in z for z in zellen)
    assert "T.FORMEL_ERTRAG" not in app and "T.FORMEL_KOSTEN" in app and app.count("st.dataframe([{\"Symbol\"") == 1


def test_zufallsraster_ziehung_bereiche_verteilung_und_zufalls_seed():
    tab = F.zufall_tabelle()
    assert (tab["parameter"]["zufalls_seed"], tab["parameter"]["anzahl"], len(tab["maerkte"])) == (2026, 300, 300)
    bereiche = dict(sigma=(0.0, 0.15), q=(0.03, 0.3), delta=(0.1, 0.5), eps=(0.0, 1.5), lam=(0.5, 2.0))
    for k, (lo, hi) in bereiche.items():
        w = [m[k] for m in tab["maerkte"]]
        assert lo <= min(w) and max(w) <= hi, k
        assert abs(sum(w) / len(w) - (lo + hi) / 2) < 0.1 * (hi - lo), k                                # gleichverteilt: Mittel nahe der Mitte
    alle_h = [h for m in tab["maerkte"] for h in m["hs"]]
    assert all(m["hs"] == sorted(m["hs"]) and len(m["hs"]) == 4 for m in tab["maerkte"]) and 0.01 <= min(alle_h) and max(alle_h) <= 0.3
    mitte = (math.log(0.01) + math.log(0.3)) / 2                                                        # log-gleichverteilt: Mittel des Logarithmus nahe der Mitte
    assert abs(sum(math.log(h) for h in alle_h) / len(alle_h) - mitte) < 0.05 * (math.log(0.3) - math.log(0.01))
    erster = TAB.zufall_markt(R.SplitMix64(2026))                                                       # Reihenfolge der Ziehung: σ, q, δ, ε, λ, dann vier Lagerkosten
    for k in (*bereiche, "hs"):
        assert tab["maerkte"][0][k] == pytest.approx(erster[k])
    # breiteres Zufallsraster der Lagergrenze: Zufalls-Seed 2027, 80 Parametersätze
    breit = F.abbau_tabelle()["lager_breit"]
    assert len(breit) == 80
    gen = R.SplitMix64(2027)
    sigma, q, delta, eps, lam = (0.05 * gen.random(), 0.02 + 0.18 * gen.random(), 0.2 + 0.5 * gen.random(), 0.5 * gen.random(), 0.5 + 2.5 * gen.random())
    z0 = breit[0]
    assert (z0["sigma"], z0["q"], z0["delta"], z0["eps"], z0["lam"]) == pytest.approx((sigma, q, delta, eps, lam))
    for k, (lo, hi) in dict(sigma=(0, 0.05), q=(0.02, 0.2), delta=(0.2, 0.7), eps=(0, 0.5), lam=(0.5, 3)).items():
        assert lo <= min(z[k] for z in breit) and max(z[k] for z in breit) <= hi, k
    for text in ("Zufalls-Seed 2026", "σ aus [0; 0,15]", "q aus [0,03; 0,3]", "δ aus [0,1; 0,5]", "ε aus [0; 1,5]", "λ aus [0,5; 2]", "log-gleichverteilt aus [0,01; 0,3]",
                 "80 Parametersätze (Zufalls-Seed 2027)", "σ aus [0; 0,05]", "q aus [0,02; 0,2]", "δ aus [0,2; 0,7]", "ε aus [0; 0,5]", "λ aus [0,5; 3]"):
        assert text in README, text


def test_zellen_und_zeilen_der_befunde_sind_aufgezaehlt():
    t = F.abbau_tabelle()
    zellen = {(z["sigma"], z["q"], z["delta"]) for z in t["raster"]}
    assert len(t["raster"]) == 60 and len(zellen) == 12
    assert zellen == {(s, q, d) for s in (0.0, 0.1) for q in (0.05, 0.2) for d in (0.1, 0.3, 0.5)} and {z["eps"] for z in t["raster"]} == {0.0, 0.25, 0.5, 1.0, 2.0}
    assert {(z["sigma"], z["q"], z["delta"]) for z in t["schwelle"]} == {(s, q, 0.3) for s in (0.0, 0.1) for q in (0.05, 0.2)}
    assert all(z["reihe"][0][0] == 0.0 and z["reihe"][-1][0] == 8.0 and z["reihe"][1][0] == 0.25 for z in t["schwelle"])
    assert {(z["sigma"], z["delta"], z["eps"]) for z in t["gewinn"]} == {(s, d, e) for s in (0.0, 0.1) for d in (0.1, 0.3) for e in (0.0, 0.5, 1.0, 2.0)} and len(t["gewinn"]) == 16
    assert {(z["sigma"], z["q"], z["delta"], z["eps"]) for z in t["lager16"]} == {(s, q, d, e) for s in (0.0, 0.1) for q in (0.05, 0.2) for d in (0.3, 0.5) for e in (0.0, 0.5)}
    stueck = [z for z in F.stueckgrenze_tabelle()["zeilen"] if z["eps"] == 0.5 and z["g"] is not None]
    assert len(stueck) == 16 and {z["g"] for z in stueck} == {6, 4, 2, 1} and {z["fahrt"] for z in stueck} == {"hart", 0.3, 0.1, 0.03}
    for text in ("Die **12 Zellen** sind σ = 0 / 10 % × q = 5 / 20 % × δ = 10 / 30 / 50 %", "Die **16 Zeilen** der Gewinnänderung sind σ = 0 / 10 % × δ = 10 / 30 % × ε = 0 / 0,5 / 1 / 2 bei q = 5 %",
                 "σ = 0 / 10 % × q = 5 / 20 % × δ = 30 / 50 % × ε = 0 / 0,5", "g = 6 / 4 / 2 / 1 × (hart oder weitere Fahrt zu 0,3 / 0,1 / 0,03)"):
        assert text in README, text


def test_mittlere_wochenmenge_ist_der_stationaere_erwartete_kauf_je_haushalt_und_woche(standard):
    """Im stationären Zustand ist der erwartete Kauf gleich Verbrauch plus Verderb (Bilanz des Lagers); Mittel über die vier Typen."""
    a = standard[0.0]
    kauf = []
    for h in C.HS_STANDARD:
        m = M.loesen(1.0, h, 0.0, 0.0, 0.05, 0.3)
        mu = M.stationaer(m)
        g = [M.wochengroessen(m, p) for p in (0, 1)]
        kauf.append(sum(m["pp"][p] * float(mu @ (g[p]["cons"] + g[p]["spoil"])) for p in (0, 1)))
    assert np.mean(kauf) == pytest.approx(a["basis"], abs=1e-9) and round(a["basis"], 3) == 0.869
    assert "(U geteilt durch 0,869, mal 100)" in README


def test_grosspackung_tag_1_ohne_anstieg_rate_mit_rest_durch_m_und_rest_verdirbt_am_ende_von_tag_h():
    """Von Hand für m = 2: Bedarf des ersten Tages auf ≥ 1 bedingt, Tag 2 mit Rate λ · (1 + ε · Rest / m), nach Tag H wird nichts mehr verbraucht."""
    lam, eps = 0.8, 1.5
    p1 = lam * math.exp(-lam) / (1 - math.exp(-lam))                    # P(Bedarf = 1 | Bedarf ≥ 1)
    tag1 = p1 * 1 + (1 - p1) * 2                                        # verbraucht min(Bedarf, 2)
    tag2 = p1 * (1 - math.exp(-lam * (1 + eps * 1 / 2)))                # Rest 1 von m = 2: verbraucht min(Bedarf, 1), Rate mit Rest / m
    assert P.erwartet_verbraucht(2, lam, 1, eps) == pytest.approx(tag1, abs=1e-12)                                  # H = 1: nur der Kauftag, ohne ε
    assert P.erwartet_verbraucht(2, lam, 1, eps) == pytest.approx(P.erwartet_verbraucht(2, lam, 1, 0.0), abs=1e-15)    # Tag 1 läuft ohne Verbrauchsanstieg
    assert P.erwartet_verbraucht(2, lam, 2, eps) == pytest.approx(tag1 + tag2, abs=1e-12)                           # H = 2: der Rest verdirbt am Ende von Tag 2
    for text in ("**Tag 1 läuft ohne Verbrauchsanstieg;**", "λ · (1 + ε · Rest / m)", "**Am Ende von Tag H verdirbt der Rest.**", "der Größe der **eigenen** Packung"):
        assert text in README, text


def test_gewinn_der_filiale_ist_umsatz_minus_einstandspreis_mal_menge_und_die_ersparnis_ist_nicht_abgezinst(standard):
    a = standard[0.0]
    hz = a["hz"]
    for c in (0.5, 0.7):
        g = E.gewinn(a, c)
        assert g["filiale"] == pytest.approx(hz["dcash"] - c * hz["net"], abs=1e-12)
    assert E.gewinn(a, 0.5)["filiale"] - E.gewinn(a, 0.7)["filiale"] == pytest.approx(0.2 * hz["net"], abs=1e-12)    # linear im Einstandspreis, Faktor = Nettomehrkauf
    m = M.loesen(1.0, 0.1, 0.0, 0.0, 0.05, 0.3)
    ev = M.ereignisstudie(m)
    assert ev["A"]["cash"][0] == pytest.approx(0.7 * ev["A"]["buy"][0]) and ev["B"]["cash"][0] == pytest.approx(1.0 * ev["B"]["buy"][0])    # Umsatz = Preis · Menge
    assert ev["kum_ersparnis"][26] == pytest.approx(-(ev["kum"]["cash"][26] + ev["kum"]["hcost"][26]))                                    # Ersparnis = Ausgaben + Lager- und Fehlmengenkosten
    assert ev["kum_ersparnis"][26] != pytest.approx(ev["kum_ersparnis_abgezinst"][26], abs=1e-3)                                            # die abgezinste Reihe ist eine andere Zahl
    assert hz["ersparnis"] > 0 > E.gewinn(a, 0.5)["filiale"] and E.gewinn(a, 0.5)["haushalt"] == hz["ersparnis"]                            # Ersparnis positiv, Gewinnänderung negativ
    for text in ("Gewinnänderung der Filiale** = Umsatzänderung − Einstandspreis · Nettomehrkauf", "in „bei ε = 2: 0,47 und −0,20“ ist 0,47 die Ersparnis des Haushalts", "**Nicht abgezinst,**"):
        assert text in README, text


def test_mehrkosten_sind_je_fall_gegen_die_billigere_packung_und_der_mittelwert_geht_ueber_alle_faelle():
    f = P.raster_faelle("schmal", n=120)
    a = P.raster_auswerten(f)
    for i in range(120):
        cn, cb = P.kosten_je_einheit(int(f["q"][i]), int(f["m"][i]), float(f["lam"][i]), int(f["H"][i]), float(f["rabatt"][i]))
        assert a["mehrkosten"][i] == pytest.approx(max(cb / cn, 1.0) - 1.0, abs=1e-12) and bool(a["verlust"][i]) == (cb > cn)
    z = P.zaehlung(f, a)
    assert z["mehrkosten_alle"] == pytest.approx(a["mehrkosten"].mean()) and 0 < z["mehrkosten_alle"] < z["mehrkosten_verlustfaelle"]
    assert "gemittelt über **alle** 6000 Fälle des Rasters, nicht nur über die Verlustfälle" in README


def test_stueckgrenze_hart_ist_nebenbedingung_und_jede_weitere_fahrt_kostet():
    """Hart: Iₐ − I ≤ g. Weitere Fahrt: Kosten c_F je Fahrt über die erste hinaus; unendlich teuer gleich hart, kostenlos gleich ohne Grenze."""
    I = np.arange(15)
    frei = M.loesen(1.0, 0.03, 0.0, 0.0, 0.05, 0.3, 14)
    assert (frei["pol"][:, 1] - I).max() > 3                                             # ohne Grenze kauft der Haushalt bei Aktion mehr als 3 auf einmal
    for g in (1, 3):
        hart = M.loesen(1.0, 0.03, 0.0, 0.0, 0.05, 0.3, 14, g=g, fahrt="hart")
        assert all((hart["pol"][:, p] - I).max() <= g for p in (0, 1))
        assert (M.loesen(1.0, 0.03, 0.0, 0.0, 0.05, 0.3, 14, g=g, fahrt=1000.0)["pol"] == hart["pol"]).all()
        assert (M.loesen(1.0, 0.03, 0.0, 0.0, 0.05, 0.3, 14, g=g, fahrt=0.0)["pol"] == frei["pol"]).all()
    for text in ("**Hart:** Iₐ − I ≤ g, nur eine Fahrt je Woche", "⌈(Iₐ − I)/g⌉ − 1 Fahrten", "c_F (0,3 / 0,1 / 0,03)"):
        assert text in README, text
    assert "c_F" in T.FORMEL_STUECK and "I_a-I\\le g" in T.FORMEL_STUECK and "\\lceil" in T.FORMEL_STUECK


def test_bestellregel_und_bestellung_ueber_die_bekannte_nachfrage_der_vorlaufzeit():
    rng = np.random.default_rng(7)
    n = 700
    d = rng.poisson(50, n).astype(float)
    y = rng.normal(50, 5, n)
    for L in (1, 2):
        start = 260
        q = np.array([d[t - 1] + (L + 1) * (y[t] - y[t - 1]) for t in range(start, n)])
        assert ST.bestellverhaeltnis(d, y, L, start) == pytest.approx(np.var(q, ddof=1) / np.var(d[start:], ddof=1), abs=1e-12)
    # Kalenderregression: Konstante und a_t bis a_(t−6); bei exakter Abhängigkeit trifft die Prognose die Nachfrage, und S_t = d_t + ... + d_(t+L) macht q_t = d_(t+L)
    pr = (rng.random(n) < 0.15).astype(int)
    X = ST.kalender_matrix(pr, C.KAL_FOLGEWOCHEN)
    assert X.shape == (n, C.KAL_FOLGEWOCHEN + 2) and (X[:, 0] == 1).all() and (X[:, 1] == pr).all() and (X[10:, 3] == pr[8:-2]).all()
    d = X @ np.array([40.0, 30.0, 12.0, 5.0, 3.0, 2.0, 1.0, 1.0])
    y = ST.prognose_kal(d, pr, C.KAL_FENSTER, C.KAL_FOLGEWOCHEN)
    assert np.allclose(y[C.KAL_FENSTER:], d[C.KAL_FENSTER:], atol=1e-6)
    for L in (1, 2):
        v, negativ = ST.bestellverhaeltnis_kalender(d, pr, L)
        ts = np.arange(260, n - L)
        assert v == pytest.approx(np.var(d[ts + L], ddof=1) / np.var(d[ts], ddof=1), abs=1e-6) and not negativ
    assert (C.KAL_FENSTER, C.KAL_FOLGEWOCHEN) == (208, 6)
    for text in ("S_t = Σ_{j=0..L} ŷ_{t+j|t} und q_t = d_{t−1} + S_t − S_{t−1}", "Kleinste Quadrate der Wochennachfrage der letzten 208 Wochen vor t", "a_s, a_{s−1}, …, a_{s−6}"):
        assert text in README, text


def test_keine_internen_begriffe_und_keine_maerkte_in_readme_und_app_texten():
    quellen = [README] + [(ORDNER / n).read_text(encoding="utf-8") for n in ("app.py", "vzk_texts.py", "vzk_evaluation.py", "vzk_constants.py", "vzk_visualization.py")]
    for text in quellen:
        assert "Vormessung" not in text and "Märkten" not in text and "erfundene Märkte" not in text
    assert "kein Markt" in T.KONVENTIONEN and "keine Märkte" in README
    assert "Vormessung" not in "".join(C.REGEL_NAMEN.values()) + "".join(C.PRESETS) + F.filiale_tabelle()["szenarien"][0]["name"]
