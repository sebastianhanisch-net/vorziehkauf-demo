"""Prüfsimulation des Haushaltsmodells (gepaart, mit gemeinsamen Zufallszahlen) gegen die exakte Ereignisstudie. Zufall: SplitMix64 (vzk_rng)."""

from __future__ import annotations

import numpy as np
from scipy.stats import binom, poisson

import vzk_constants as C
import vzk_model as M
import vzk_rng as R


def verteilungsfunktionen(lam: float, sigma: float, eps: float, imax: int) -> tuple[np.ndarray, np.ndarray]:
    """Stufentabellen für die Inversion. cdf_c[Ia, k] = P(C ≤ k) für k < Ia (sonst 2: zählt nie), C Poisson(λ(1 + ε Ia / 14)); die Zahl der Stufen k mit
    cdf_c[Ia, k] ≤ u ist min(C, Ia). cdf_b[J, k] = P(Überlebende ≤ k) für k < J, Überlebende Binomial(J, 1 − σ); die Zahl der Stufen ist die Zahl der Überlebenden."""
    n = imax + 1
    cdf_c = np.full((n, max(imax, 1)), 2.0)
    cdf_b = np.full((n, max(imax, 1)), 2.0)
    for Ia in range(1, n):
        cdf_c[Ia, :Ia] = poisson.cdf(np.arange(Ia), lam * (1 + eps * Ia / C.IREF))
        cdf_b[Ia, :Ia] = binom.cdf(np.arange(Ia), Ia, 1 - sigma)
    return cdf_c, cdf_b


def gepaarte_simulation(m: dict, W: int = C.PRUEF_WOCHEN, wiederholungen: int = C.PRUEF_WIEDERHOLUNGEN, haushalte: int = C.PRUEF_HAUSHALTE,
                        seed: int = C.DEFAULT_SEED) -> dict:
    """Je Wiederholung ein eigener Preispfad (Wochen 1..W) und `haushalte` Haushalte, die aus der stationären Verteilung starten; Woche 0 einmal mit Aktion (A),
    einmal regulär (B), danach dieselben Preise und dieselben Zufallszahlen. Verglichen werden Mehrabsatz U, Minderkauf V (Wochen 1..W) und die Differenz des gedeckten
    Verbrauchs mit der exakten Ereignisstudie `M.ereignisstudie(m, W)`. Rückgabe: je Größe (exakt, Simulation, Standardfehler, z)."""
    lam, h, sigma, eps, q, delta = m["params"]
    imax = m["imax"]
    ev = M.ereignisstudie(m, W)
    exakt_werte = dict(U=ev["U"], V=float(ev["cum"][W - 1]), cons=float(ev["kum"]["cons"][W]))
    mu = ev["mu"]
    cdf_mu = np.cumsum(mu)
    cdf_mu[-1] = 1.0
    cdf_c, cdf_b = verteilungsfunktionen(lam, sigma, eps, imax)
    pol = m["pol"]
    N = haushalte
    Us, Vs, Cs = [], [], []
    for rep in range(wiederholungen):
        u0 = R.gleich(R.schluessel(seed, rep, 0), N)
        I0 = R.stufen(u0, cdf_mu)
        preis = (R.gleich(R.schluessel(seed, rep, 1), W + 1) < q).astype(int)
        uc = R.gleich(R.schluessel(seed, rep, 2), (W + 1) * N).reshape(W + 1, N)
        us = R.gleich(R.schluessel(seed, rep, 3), (W + 1) * N).reshape(W + 1, N)

        def lauf(erstes):
            I = I0.copy()
            kauf, verbraucht = [], 0.0
            for w in range(W + 1):
                p = erstes if w == 0 else preis[w]
                Ia = pol[I, p]
                kauf.append(float((Ia - I).mean()))
                gedeckt = (uc[w][:, None] >= cdf_c[Ia]).sum(axis=1)
                verbraucht += float(gedeckt.mean())
                J = Ia - gedeckt
                I = (us[w][:, None] >= cdf_b[J]).sum(axis=1)
            return np.array(kauf), verbraucht

        a, ca = lauf(1)
        b, cb = lauf(0)
        Us.append(a[0] - b[0])
        Vs.append(float((b[1:] - a[1:]).sum()))
        Cs.append(ca - cb)
    out = {}
    for name, werte in (("U", Us), ("V", Vs), ("cons", Cs)):
        exakt = exakt_werte[name]
        x = np.asarray(werte)
        se = float(x.std(ddof=1) / np.sqrt(len(x)))
        out[name] = dict(exakt=float(exakt), simulation=float(x.mean()), se=se, z=float((x.mean() - exakt) / se) if se > 1e-12 else 0.0)
    out["wiederholungen"], out["haushalte"], out["wochen"] = wiederholungen, haushalte, W
    return out
