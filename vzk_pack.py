"""Großpackung gegen Normalpackung: Mindestrabatt r*, Verschwendung und die Raster der Schwellenfrage.

Modell (erfunden): Eine Packung mit m Einheiten wird am ersten Tag gekauft, an dem Bedarf besteht (Tag 1 = Kauftag; der Bedarf des Tages ist Poisson(λ),
auf mindestens 1 gestutzt). Sie verdirbt am Ende von Tag H. Tag 1 läuft ohne Verbrauchsanstieg; an den Tagen 2 bis H ist die Rate λ · (1 + ε · Rest / m),
dabei ist m die Größe der eigenen Packung (Konvention: Tag 1 ohne ε-Anstieg). Kosten je verbrauchter Einheit = Packungspreis / E[C]; E[C] = erwartete Zahl verbrauchter Einheiten.
Mindestrabatt r* = 1 − (E[C_groß] / m) / (E[C_normal] / q): bei größerem Rabatt ist die Großpackung je verbrauchter Einheit billiger."""

from __future__ import annotations

import numpy as np
from scipy.stats import poisson

import vzk_rng as R


def erwartet_verbraucht(m: int, lam: float, H: int, eps: float = 0.0) -> float:
    """E[C] einer Packung mit m Einheiten, Haltbarkeit H Tage, Bedarf Poisson(lam) je Tag: Verteilung der noch übrigen Einheiten, Tag für Tag."""
    d = np.arange(m + 1)
    p1 = poisson.pmf(d, lam)
    p1[0] = 0.0
    p1 = p1 / (1.0 - poisson.pmf(0, lam))               # Bedarf des ersten Tages, auf >= 1 gestutzt
    ueber = max(1.0 - p1[1:].sum(), 0.0)                 # Bedarf > m: alles verbraucht
    uebrig = np.zeros(m + 1)
    for bedarf in range(1, m + 1):
        uebrig[m - bedarf] += p1[bedarf]
    uebrig[0] += ueber
    Rm = np.zeros((m + 1, m + 1))                        # Übergang von j übrigen Einheiten am Tagesanfang auf die Zahl am Tagesende
    Rm[0, 0] = 1.0
    for j in range(1, m + 1):
        rate = lam * (1 + eps * j / m)
        pm = poisson.pmf(np.arange(j), rate)
        for bedarf in range(j):
            Rm[j, j - bedarf] += pm[bedarf]
        Rm[j, 0] += poisson.sf(j - 1, rate)
    for _ in range(H - 1):
        uebrig = uebrig @ Rm
    return float(m - (np.arange(m + 1) * uebrig).sum())


def mindestrabatt(q: int, m: int, lam: float, H: int, eps: float = 0.0) -> float:
    """r* = 1 − (E[C_m] / m) / (E[C_q] / q). Negativ heißt: Die Großpackung verschwendet weniger als die Normalpackung (der Rabatt dürfte negativ sein)."""
    return 1.0 - (erwartet_verbraucht(m, lam, H, eps) / m) / (erwartet_verbraucht(q, lam, H, eps) / q)


def kosten_je_einheit(q: int, m: int, lam: float, H: int, rabatt: float, eps: float = 0.0) -> tuple[float, float]:
    """(Normalpackung, Großpackung): Kosten je verbrauchter Einheit bei Preis 1 je Einheit; die Großpackung kostet (1 − rabatt) je Einheit."""
    normal = q / erwartet_verbraucht(q, lam, H, eps)
    gross = (1.0 - rabatt) * m / erwartet_verbraucht(m, lam, H, eps)
    return normal, gross


def verschwendung(m: int, lam: float, H: int, eps: float = 0.0) -> float:
    """Anteil der Einheiten einer Packung, die nicht verbraucht werden (verderben), im Mittel."""
    return 1.0 - erwartet_verbraucht(m, lam, H, eps) / m


def erwartet_verbraucht_simulation(m: int, lam: float, H: int, eps: float, n: int, seed: int) -> tuple[float, float]:
    """E[C] durch Simulation von n Packungen mit SplitMix64 (Inversion); Rückgabe (Mittel, Standardfehler). Nur zur Gegenprobe."""
    # Tag 1: gestutzter Bedarf, verbraucht wird min(D1, m)
    f0 = float(poisson.pmf(0, lam))
    f1 = (poisson.cdf(np.arange(1, m), lam) - f0) / (1.0 - f0)          # P(D1 <= d | D1 >= 1), d = 1..m-1
    u = R.gleich(R.schluessel(seed, 1), n)
    verbraucht = 1 + (u[:, None] >= f1[None, :]).sum(axis=1)             # = min(D1, m)
    uebrig = m - verbraucht
    # Tag 2..H: je Rest j die Verteilungsfunktion der Rate lam (1 + eps j / m); gezählt wird min(Bedarf, j)
    cdf = np.full((m + 1, m), 2.0)
    for j in range(1, m + 1):
        cdf[j, :j] = poisson.cdf(np.arange(j), lam * (1 + eps * j / m))
    for tag in range(2, H + 1):
        u = R.gleich(R.schluessel(seed, 2, tag), n)
        uebrig = uebrig - (u[:, None] >= cdf[uebrig]).sum(axis=1)
    c = (m - uebrig).astype(float)
    return float(c.mean()), float(c.std(ddof=1) / np.sqrt(n))


# --- Raster der Schwellenfrage (gefrorene Tabelle, tools/vzk_make_grosspackung.py) -------------------------------------------------------------
BREITEN = {"schmal": (0.5, 0.45), "vormessung": (1.0, 0.9), "breit": (1.5, 1.35)}     # Streuung (lognormal) von λ und H
RABATTE_RASTER = (0.05, 0.10, 0.15, 0.20, 0.30, 0.40)
SCHWELLE = 1.5                                                                         # λ·H/m, ab dem im Raster nie ein Verlust auftrat


def raster_faelle(breite: str, n: int = 6000, seed: int = 61) -> dict:
    """n zufällige Haushalte und Angebote: λ = 0,5 · exp(σλ · z), H = 14 · exp(σH · z) (gerundet), Normalpackung 2/4/6, Großpackung 2/3/4 mal so groß,
    Rabatt 5/10/15/20/30/40 %. Zufall aus SplitMix64 (exakte Normalzahlen), je Breite derselbe Zufalls-Seed (gleiche z, nur die Streuung ändert sich)."""
    s_lam, s_h = BREITEN[breite]
    gen = R.SplitMix64(seed)
    z1 = np.array([gen.normal() for _ in range(n)])
    z2 = np.array([gen.normal() for _ in range(n)])
    lam = np.clip(0.5 * np.exp(s_lam * z1), 0.05, 5.0)
    H = np.clip(np.rint(14 * np.exp(s_h * z2)), 2, 120).astype(int)
    q = np.array([(2, 4, 6)[gen.below(3)] for _ in range(n)])
    faktor = np.array([(2, 3, 4)[gen.below(3)] for _ in range(n)])
    rabatt = np.array([RABATTE_RASTER[gen.below(len(RABATTE_RASTER))] for _ in range(n)])
    return dict(lam=lam, H=H, q=q, m=q * faktor, rabatt=rabatt)


def raster_auswerten(f: dict) -> dict:
    """Je Fall: Kosten je verbrauchter Einheit beider Packungen; Verlustfall = Großpackung trotz Rabatt teurer."""
    n = len(f["lam"])
    cn = np.empty(n)
    cb = np.empty(n)
    for i in range(n):
        cn[i], cb[i] = kosten_je_einheit(int(f["q"][i]), int(f["m"][i]), float(f["lam"][i]), int(f["H"][i]), float(f["rabatt"][i]))
    verlust = cb > cn
    beste = np.minimum(cb, cn)
    rel = f["lam"] * f["H"] / f["m"]
    return dict(verlust=verlust, mehrkosten=cb / beste - 1.0, rel=rel)


def zaehlung(f: dict, a: dict) -> dict:
    """Kennzahlen eines Rasters: Verlustanteil, Mehrkosten der Regel „Aktion immer nehmen“, Verlustanteil je Klasse von λH/m (mit Fallzahl)."""
    klassen = ((0.0, 0.5), (0.5, 1.0), (1.0, 1.5), (1.5, 1e9))
    je_klasse = []
    for lo, hi in klassen:
        sel = (a["rel"] >= lo) & (a["rel"] < hi)
        je_klasse.append(dict(von=lo, bis=hi if hi < 1e8 else None, faelle=int(sel.sum()), verluste=int(a["verlust"][sel].sum())))
    return dict(faelle=int(len(a["rel"])), verlustanteil=float(a["verlust"].mean()), mehrkosten_alle=float(a["mehrkosten"].mean()),
                mehrkosten_verlustfaelle=float(a["mehrkosten"][a["verlust"]].mean()) if a["verlust"].any() else 0.0,
                anteil_rel_unter_1=float((a["rel"] < 1).mean()), klassen=je_klasse)
