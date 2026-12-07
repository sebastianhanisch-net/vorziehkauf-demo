"""Die Filiale sieht nur die Summe: Wochennachfrage von 400 Haushalten, Prognoseregeln, Prognosefehler und Bestellschwankung.

Laden (erfunden): 400 Haushalte (vier Typen zu je 100), 1040 Wochen, die ersten 104 werden verworfen. In jeder Woche gilt ein Preiszustand für alle (Aktion mit
Wahrscheinlichkeit q); jeder Haushalt folgt der besten Politik seines Typs (vzk_model.loesen). Die Filiale beobachtet nur die Summe der Käufe.
Prognoseregeln (Einwochenprognose der Wochennachfrage): gleitendes Mittel der letzten p Wochen, exponentielle Glättung, Regression der letzten k Wochen auf
[1, Aktion t, Aktion t−1, ..., Aktion t−g] mit bekanntem Kalender. Bestellregel (ohne Sicherheitsbestand, nicht auf ≥ 0 begrenzt):
q_t = d_{t−1} + (L+1) (ŷ_t − ŷ_{t−1}); Maß der Schwankung: Var(Bestellung) / Var(Nachfrage). Zufall: SplitMix64 (vzk_rng)."""

from __future__ import annotations

import numpy as np

import vzk_constants as C
import vzk_model as M
import vzk_rng as R
import vzk_sim as S


def modelle(sigma: float, eps: float, q: float, delta: float, imax: int = C.LAGER_STANDARD, lam: float = 1.0, hs=C.HS_STANDARD) -> list[dict]:
    tab = M.tabellen(lam, sigma, eps, imax)
    return [M.loesen(lam, h, sigma, eps, q, delta, imax, tab=tab) for h in hs]


def simulieren(mods: list[dict], seed: int, mit_aktionen: bool = True, haushalte: int = C.HAUSHALTE, wochen: int = C.WOCHEN) -> tuple[np.ndarray, np.ndarray]:
    """Wochennachfrage des Ladens und Preiszustand (0/1), ohne die Einschwingzeit."""
    lam, h, sigma, eps, q, delta = mods[0]["params"]
    imax = mods[0]["imax"]
    typ = np.repeat(np.arange(len(mods)), haushalte // len(mods))
    pol = np.stack([m["pol"] for m in mods])                       # (Typ, Bestand, Preiszustand)
    cdf_c, cdf_b = S.verteilungsfunktionen(lam, sigma, eps, imax)
    u_preis = R.gleich(R.schluessel(seed, 10), wochen)
    uc = R.gleich(R.schluessel(seed, 11), wochen * len(typ)).reshape(wochen, len(typ))
    us = R.gleich(R.schluessel(seed, 12), wochen * len(typ)).reshape(wochen, len(typ))
    I = np.zeros(len(typ), int)
    d = np.zeros(wochen)
    pr = np.zeros(wochen, int)
    for t in range(wochen):
        p = 1 if (mit_aktionen and u_preis[t] < q) else 0
        pr[t] = p
        Ia = pol[typ, I, p]
        d[t] = float((Ia - I).sum())
        gedeckt = (uc[t][:, None] >= cdf_c[Ia]).sum(axis=1)
        I = (us[t][:, None] >= cdf_b[Ia - gedeckt]).sum(axis=1)
    return d[C.EINSCHWING:], pr[C.EINSCHWING:]


# --- Prognoseregeln: Einwochenprognose ŷ_t aus den Wochen vor t (und, bei „kal“, dem bekannten Kalender) ----------------------------------------
def prognose_ma(d: np.ndarray, p: int) -> np.ndarray:
    n = len(d)
    y = np.full(n, np.nan)
    c = np.concatenate([[0.0], np.cumsum(d)])
    for t in range(p, n):
        y[t] = (c[t] - c[t - p]) / p
    return y


def prognose_es(d: np.ndarray, alpha: float) -> np.ndarray:
    n = len(d)
    y = np.full(n, np.nan)
    niveau = d[:4].mean()
    for t in range(4, n):
        y[t] = niveau
        niveau = niveau + alpha * (d[t] - niveau)
    return y


def kalender_matrix(pr: np.ndarray, g: int) -> np.ndarray:
    n = len(pr)
    X = np.ones((n, g + 2))
    for j in range(g + 1):
        X[j:, 1 + j] = pr[: n - j]
        X[:j, 1 + j] = 0
    return X


def prognose_kal(d: np.ndarray, pr: np.ndarray, k: int, g: int) -> np.ndarray:
    n = len(d)
    y = np.full(n, np.nan)
    X = kalender_matrix(pr, g)
    for t in range(k, n):
        koef = np.linalg.lstsq(X[t - k:t], d[t - k:t], rcond=None)[0]
        y[t] = X[t] @ koef
    return y


def prognose(regel: str, d: np.ndarray, pr: np.ndarray) -> np.ndarray:
    if regel == "ma4":
        return prognose_ma(d, 4)
    if regel == "ma52":
        return prognose_ma(d, C.MA_LANG)
    if regel == "es":
        return prognose_es(d, C.ES_ALPHA)
    if regel == "kal":
        return prognose_kal(d, pr, C.KAL_FENSTER, C.KAL_FOLGEWOCHEN)
    raise ValueError(regel)


def rmse_prozent(d: np.ndarray, y: np.ndarray, start: int = C.AUSWERTUNG_AB) -> float:
    """Wurzel des mittleren quadratischen Prognosefehlers in Prozent der mittleren Wochennachfrage (Wochen ab `start`)."""
    e = d[start:] - y[start:]
    mittel = d[start:].mean()
    return float(100.0 * np.sqrt(np.mean(e ** 2)) / mittel) if mittel > 0 else float("nan")      # ohne Käufe gibt es keine Bezugsgröße


def bestellverhaeltnis(d: np.ndarray, y: np.ndarray, L: int, start: int = C.AUSWERTUNG_AB) -> float:
    """Var(Bestellung) / Var(Nachfrage) bei der Regel q_t = d_{t-1} + (L+1)(ŷ_t − ŷ_{t-1}) (Wochen ab `start`)."""
    bestellung = d[start - 1:-1] + (L + 1) * (y[start:] - y[start - 1:-1])
    v = np.var(d[start:], ddof=1)
    return float(np.var(bestellung, ddof=1) / v) if v > 0 else float("nan")


def bestellverhaeltnis_kalender(d: np.ndarray, pr: np.ndarray, L: int, start: int = C.AUSWERTUNG_AB) -> tuple[float, bool]:
    """Bestellung bei bekanntem Kalender über die bekannte Nachfrage der Vorlaufzeit: S_t = Σ_{j=0..L} ŷ_{t+j|t} (Regression der letzten Wochen, Kalender der Wochen t bis t+L bekannt),
    q_t = d_{t−1} + S_t − S_{t−1}. Rückgabe: (Var(q)/Var(d), ob mindestens eine Bestellung negativ war)."""
    n = len(d)
    X = kalender_matrix(pr, C.KAL_FOLGEWOCHEN)
    S_ = np.full(n, np.nan)
    for t in range(C.KAL_FENSTER, n - L):
        koef = np.linalg.lstsq(X[t - C.KAL_FENSTER:t], d[t - C.KAL_FENSTER:t], rcond=None)[0]
        S_[t] = sum(X[t + j] @ koef for j in range(L + 1))
    ts = np.arange(start, n - L)
    bestellung = d[ts - 1] + S_[ts] - S_[ts - 1]
    v = np.var(d[ts], ddof=1)
    return (float(np.var(bestellung, ddof=1) / v) if v > 0 else float("nan")), bool(bestellung.min() < 0)


def lauf(regel: str, sigma: float, eps: float, q: float, delta: float, seed: int, mods: list[dict] | None = None) -> dict:
    """Ein Lauf (400 Haushalte, 1040 Wochen) mit und ohne Aktionen (gleiche Zufalls-Seed-Ströme); Kennzahlen der gewählten Regel.
    Boden = Prognosefehler ohne Aktionen (dieselbe Regel; bei der Kalenderregression, die ohne Aktionen entartet, das gleitende Mittel der letzten 52 Wochen)."""
    mods = mods or modelle(sigma, eps, q, delta)
    d, pr = simulieren(mods, seed, True)
    d0, pr0 = simulieren(mods, seed, False)
    y = prognose(regel, d, pr)
    boden_regel = "ma52" if regel == "kal" else regel
    y0 = prognose(boden_regel, d0, pr0)
    out = dict(regel=regel, d=d, pr=pr, y=y, rmse=rmse_prozent(d, y), boden=rmse_prozent(d0, y0), boden_regel=boden_regel,
               verh1=bestellverhaeltnis(d, y, 1), verh2=bestellverhaeltnis(d, y, 2), verh1_ohne=bestellverhaeltnis(d0, y0, 1),
               verh2_ohne=bestellverhaeltnis(d0, y0, 2), mittel=float(d[C.AUSWERTUNG_AB:].mean()), mittel_ohne=float(d0[C.AUSWERTUNG_AB:].mean()),
               aktionswochen=int(pr[C.AUSWERTUNG_AB:].sum()))
    if regel == "kal":
        out["kal_verh1"], out["kal_neg1"] = bestellverhaeltnis_kalender(d, pr, 1)
        out["kal_verh2"], out["kal_neg2"] = bestellverhaeltnis_kalender(d, pr, 2)
    return out
