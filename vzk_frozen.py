"""Gefrorene Tabellen lesen (erzeugt von tools/vzk_make_tabellen.py) und für Anzeige, Verdikte und Tests auswerten. Alle Zahlen sind Modellannahmen."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

import numpy as np

import vzk_constants as C

ORDNER = Path(__file__).resolve().parent
MIN_MEHRABSATZ = 0.05           # unter diesem Mehrabsatz (Stück je Haushalt) ist ein Anteil davon sinnlos (Nenner fast null)


@lru_cache(maxsize=None)
def _lade(name: str) -> dict:
    return json.loads((ORDNER / C.DATEIEN[name]).read_text(encoding="utf-8"))


def abbau_tabelle() -> dict:
    return _lade("abbau")


def zufall_tabelle() -> dict:
    return _lade("zufall")


def filiale_tabelle() -> dict:
    return _lade("filiale")


def grosspackung_tabelle() -> dict:
    return _lade("grosspackung")


def stueckgrenze_tabelle() -> dict:
    return _lade("stueckgrenze")


# --- Abbau-Raster ------------------------------------------------------------------------------------------------------------------------------
def raster_zeile(sigma: float, q: float, delta: float, eps: float) -> dict | None:
    return next((z for z in abbau_tabelle()["raster"] if (z["sigma"], z["q"], z["delta"], z["eps"]) == (sigma, q, delta, eps)), None)


def raster_zaehlung() -> dict:
    """Zählungen über die 60 Zeilen des Rasters (12 Zellen aus σ, q, δ, je fünf ε): Spannweite des Abbaus bei ε = 0, Zahl der Zellen, in denen der Abbau mit ε fällt,
    Zahl der Zellen unter 50 % und 25 % je ε, Mehrabsatz bei ε = 2 gegen ε = 0."""
    zeilen = abbau_tabelle()["raster"]
    zellen = sorted({(z["sigma"], z["q"], z["delta"]) for z in zeilen})
    eps_liste = sorted({z["eps"] for z in zeilen})
    fallend, unter50, unter25, u_kleiner = 0, {e: 0 for e in eps_liste}, {e: 0 for e in eps_liste}, 0
    for zelle in zellen:
        reihe = [raster_zeile(*zelle, e) for e in eps_liste]
        fallend += int(all(reihe[i + 1]["abbau26"] < reihe[i]["abbau26"] for i in range(len(reihe) - 1)))
        u_kleiner += int(reihe[-1]["U"] < reihe[0]["U"])
        for e, z in zip(eps_liste, reihe):
            unter50[e] += int(z["abbau26"] < 50)
            unter25[e] += int(z["abbau26"] < 25)
    abbau0 = [raster_zeile(*z, 0.0)["abbau26"] for z in zellen]
    return dict(zellen=len(zellen), eps=eps_liste, fallend=fallend, unter50=unter50, unter25=unter25, u_kleiner=u_kleiner,
                abbau0_min=min(abbau0), abbau0_max=max(abbau0))


def schwelle_ergebnis() -> list[dict]:
    """Je Zelle der Schwellensuche: erstes ε (Schritt 0,25 bis 8) mit Abbau nach 26 Wochen unter 50 / 25 / 10 %, und der Mehrabsatz dort in Prozent des Mehrabsatzes bei ε = 0."""
    out = []
    for z in abbau_tabelle()["schwelle"]:
        reihe = z["reihe"]
        u0 = reihe[0][2]
        zeile = dict(sigma=z["sigma"], q=z["q"], delta=z["delta"], u0=u0)
        for schwelle in (50, 25, 10):
            treffer = next((r for r in reihe if r[1] is not None and r[1] < schwelle), None)      # null: kein Mehrabsatz, kein Abbau
            zeile[f"eps{schwelle}"] = None if treffer is None else treffer[0]
            zeile[f"u_anteil{schwelle}"] = None if treffer is None else 100.0 * treffer[2] / u0
        out.append(zeile)
    return out


def schwelle_bereich(schwelle: int = 25) -> tuple[float, float] | None:
    werte = [z[f"eps{schwelle}"] for z in schwelle_ergebnis() if z[f"eps{schwelle}"] is not None]
    return (min(werte), max(werte)) if werte else None


# --- Zufallsraster -----------------------------------------------------------------------------------------------------------------------------
def _rang(x):
    return np.argsort(np.argsort(x))


def zufall_auswertung() -> dict:
    maerkte = zufall_tabelle()["maerkte"]
    gueltig = [m for m in maerkte if m["U"] >= MIN_MEHRABSATZ]
    a26 = np.array([m["abbau26"] for m in gueltig])
    a4 = np.array([m["abbau4"] for m in gueltig])
    eps = np.array([m["eps"] for m in gueltig])
    sigma = np.array([m["sigma"] for m in gueltig])
    baender = []
    for lo, hi in ((0.0, 0.5), (0.5, 1.0), (1.0, 1.5)):
        sel = (eps >= lo) & (eps < hi + 1e-9)
        baender.append(dict(von=lo, bis=hi, maerkte=int(sel.sum()), median=float(np.median(a26[sel]))))
    return dict(anzahl=len(maerkte), gueltig=len(gueltig), ohne_mehrabsatz=len(maerkte) - len(gueltig), median=float(np.median(a26)),
                q10=float(np.percentile(a26, 10)), q90=float(np.percentile(a26, 90)), minimum=float(a26.min()), maximum=float(a26.max()),
                median4=float(np.median(a4)), unter50=float((a26 < 50).mean()), unter25=float((a26 < 25).mean()), unter10=float((a26 < 10).mean()),
                anzahl_unter25=int((a26 < 25).sum()), rang_eps=float(np.corrcoef(_rang(eps), _rang(a26))[0, 1]),
                rang_sigma=float(np.corrcoef(_rang(sigma), _rang(a26))[0, 1]), baender=baender)


# --- Lagergrenze -------------------------------------------------------------------------------------------------------------------------------
def lager_zaehlung() -> dict:
    """Wie oft ändert die Lagergrenze 28 (statt 14) den Aktionskauf bei leerem Lager des Typs mit den niedrigsten Lagerkosten? Zeilen: 16 Vergleiche und breiteres Raster."""
    z16 = abbau_tabelle()["lager16"]
    breit = abbau_tabelle()["lager_breit"]
    binden16 = [z for z in z16 if z["kaufziel_28"] != z["kaufziel_14"]]
    binden_breit = [z for z in breit if z["kaufziel_28"] != z["kaufziel_14"]]
    faktoren = [z["U_28"] / z["U_14"] for z in binden_breit if z["U_14"] > 1e-9]
    return dict(vergleiche16=len(z16), unveraendert16=len(z16) - len(binden16), binden16=binden16, breit=len(breit), binden_breit=len(binden_breit),
                faktor_max=max(faktoren) if faktoren else None, faktor_min=min(faktoren) if faktoren else None)


# --- Haushalt gegen Filiale --------------------------------------------------------------------------------------------------------------------
def gewinn_zeilen(einstand: float) -> list[dict]:
    """16 Zeilen (σ, δ, ε): Ersparnis des Haushalts und Gewinnänderung der Filiale = Umsatzänderung − Einstandspreis · Nettomehrkauf (Wochen 0 bis 26, nicht abgezinst)."""
    return [dict(z, filiale=z["umsatz"] - einstand * z["netto"]) for z in abbau_tabelle()["gewinn"]]


def gewinn_zaehlung(einstand: float) -> dict:
    z = gewinn_zeilen(einstand)
    nicht_negativ = [x for x in z if x["filiale"] >= 0]
    return dict(zeilen=len(z), nicht_negativ=len(nicht_negativ), zeilen_nicht_negativ=nicht_negativ)


# --- Filiale -----------------------------------------------------------------------------------------------------------------------------------
def filiale_szenario(key: str) -> dict:
    return next(s for s in filiale_tabelle()["szenarien"] if s["key"] == key)


# --- Großpackung -------------------------------------------------------------------------------------------------------------------------------
def pack_breite(name: str) -> dict:
    return grosspackung_tabelle()["breiten"][name]


def pack_klasse_ab_schwelle(name: str) -> dict:
    """Die Klasse λH/m ≥ 1,5 eines Rasters: Fallzahl und Zahl der Fälle, in denen die Großpackung trotz Rabatt (ab 5 %) teurer war."""
    k = pack_breite(name)["klassen"][-1]
    return dict(faelle=k["faelle"], verluste=k["verluste"])


def pack_gitter_ab_schwelle() -> dict:
    """Feines Gitter (Normalpackung 1 Stück): größtes r* in den Klassen von λH/m ab 1,5 (Fallzahl und Zahl der Punkte mit r* über 5 %)."""
    klassen = [g for g in grosspackung_tabelle()["gitter"] if g["von"] >= 1.5]
    groesstes = max((g["groesstes"] for g in klassen), key=lambda x: x["rstar"])
    return dict(punkte=sum(g["punkte"] for g in klassen), ueber_5=sum(g["ueber_5_prozent"] for g in klassen), groesstes=groesstes)


# --- Stückgrenze -------------------------------------------------------------------------------------------------------------------------------
def stueck_zeile(eps: float, g: int | None, fahrt) -> dict | None:
    return next((z for z in stueckgrenze_tabelle()["zeilen"] if (z["eps"], z["g"], z["fahrt"]) == (eps, g, fahrt)), None)


def stueck_anteil(eps: float, g: int, fahrt) -> float:
    """Mehrabsatz mit Grenze in Prozent des Mehrabsatzes ohne Grenze (gleiches ε)."""
    return 100.0 * stueck_zeile(eps, g, fahrt)["U"] / stueck_zeile(eps, None, None)["U"]
