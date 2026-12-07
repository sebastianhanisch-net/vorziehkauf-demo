"""Orakel-Tests vorziehkauf-demo: jede Größe, die die Demo anzeigt, wird auf einem anderen Rechenweg bestimmt (ORACLE-PLAYBOOK §2).

1. Beste Politik: Politikiteration (lineares System) gegen die Wertiteration der Demo, Tabellen aus der Aufzählung aller Verbrauchswerte statt aus der Summe der P(C > k).
2. Ereignisstudie: eigene Verteilungsfortschreibung mit Matrizen und stationärer Verteilung aus den Eigenvektoren; die Bilanz aus den Flüssen je Woche.
3. Die 128 Zellen der Planungsrechnung (tests/data/h8a_haupt.json, erzeugt mit einem eigenen Programm der Planung) als Übernahmeprüfung.
4. Gepaarte Simulation (SplitMix64) gegen die exakte Ereignisstudie.
5. Abgezinste Ereignisstudie gegen die Wertfunktion: Σ abgezinste Ersparnis = μ · (V(·, Aktion) − V(·, regulär)).
6. Großpackung: E[C] aus der Faltung (ε = 0) bzw. aus einer unabhängigen Simulation (ε > 0) gegen die Tag-für-Tag-Verteilung der Demo.
7. Stückgrenze: Politik mit Grenze gegen Aufzählung aller Kaufpläne (Verbrauch Poisson, ein Zustand), Grenzfall g ≥ Lagergrenze = ohne Grenze.
"""

import json
import math
from pathlib import Path

import numpy as np
import pytest
from scipy.stats import binom, poisson

import vzk_constants as C
import vzk_model as M
import vzk_pack as P
import vzk_sim as S

DATEN = Path(__file__).resolve().parent / "data"
ZELLEN = [  # (σ, ε, q, δ, h, Lagergrenze)
    (0.0, 0.0, 0.05, 0.3, 0.01, 14), (0.0, 0.0, 0.05, 0.3, 0.3, 14), (0.1, 0.0, 0.05, 0.3, 0.03, 14), (0.0, 1.0, 0.05, 0.3, 0.1, 14),
    (0.1, 0.5, 0.2, 0.5, 0.01, 14), (0.0, 0.0, 0.05, 0.5, 0.01, 28), (0.05, 2.0, 0.1, 0.2, 0.03, 21), (0.0, 0.5, 0.3, 0.1, 0.01, 7),
]


# --- eigene Tabellen aus der Aufzählung aller Verbrauchswerte -----------------------------------------------------------------------------------------
def tabellen_aufzaehlung(lam, sigma, eps, imax, cmax=300):
    c = np.arange(cmax + 1)
    n = imax + 1
    cons, wish, T = np.zeros(n), np.zeros(n), np.zeros((n, n))
    for Ia in range(n):
        pmf = poisson.pmf(c, lam * (1 + eps * Ia / 14))
        assert abs(pmf.sum() - 1) < 1e-12
        cons[Ia] = float((pmf * np.minimum(c, Ia)).sum())
        wish[Ia] = float((pmf * c).sum())
        J = np.maximum(Ia - c, 0)
        for i2 in range(n):
            T[Ia, i2] = float((pmf * binom.pmf(i2, J, 1 - sigma)).sum())
    return dict(cons=cons, wish=wish, T=T)


def politikiteration(lam, h, sigma, eps, q, delta, imax):
    """Beste Politik als Politikiteration: lineares System für die Bewertung, Verbesserung mit Gleichstand auf das kleinste Kaufziel."""
    tb = tabellen_aufzaehlung(lam, sigma, eps, imax)
    n = imax + 1
    ia = np.arange(n)
    r = -h * (ia - tb["cons"]) - C.FEHLMENGE * (tb["wish"] - tb["cons"])
    preise, pi = np.array([1.0, 1.0 - delta]), np.array([1 - q, q])
    pol = np.tile(ia[:, None], (1, 2))                                  # Anfang: nie kaufen
    for _ in range(100):
        # Unbekannte V[I, p] an der Stelle I * 2 + p
        A = np.eye(2 * n)
        b = np.zeros(2 * n)
        for i in range(n):
            for p in range(2):
                a = pol[i, p]
                b[2 * i + p] = -preise[p] * (a - i) + r[a]
                for i2 in range(n):
                    for p2 in range(2):
                        A[2 * i + p, 2 * i2 + p2] -= C.BETA * tb["T"][a, i2] * pi[p2]
        V = np.linalg.solve(A, b).reshape(n, 2)
        W = r + C.BETA * (tb["T"] @ (V @ pi))
        neu = pol.copy()
        for p in range(2):
            for i in range(n):
                werte = np.full(n, -np.inf)
                werte[i:] = -preise[p] * (ia[i:] - i) + W[i:]
                neu[i, p] = int(np.argmax(werte >= werte.max() - 1e-9))
        if (neu == pol).all():
            break
        pol = neu
    return V, pol, W, preise


@pytest.mark.parametrize("sigma,eps,q,delta,h,imax", ZELLEN)
def test_wertiteration_gleich_politikiteration(sigma, eps, q, delta, h, imax):
    m = M.loesen(1.0, h, sigma, eps, q, delta, imax)
    V, pol, W, preise = politikiteration(1.0, h, sigma, eps, q, delta, imax)
    assert np.abs(V - m["V"]).max() < 1e-8
    n = imax + 1
    ia = np.arange(n)
    for p in range(2):                                                    # die Politik der Demo ist unter dem Orakel optimal (kein Zustand mit möglicher Verbesserung)
        for i in range(n):
            q_demo = -preise[p] * (m["pol"][i, p] - i) + W[m["pol"][i, p]]
            assert q_demo >= (-preise[p] * (ia[i:] - i) + W[i:]).max() - 1e-8
    assert (m["pol"] == pol).all()                                        # und stimmt mit der Politik des Orakels (kleinstes Kaufziel bei Gleichstand) überein


@pytest.mark.parametrize("sigma,eps,imax", [(0.0, 0.0, 14), (0.1, 1.0, 14), (0.05, 2.5, 28)])
def test_tabellen_gleich_aufzaehlung(sigma, eps, imax):
    tb = M.tabellen(1.0, sigma, eps, imax)
    o = tabellen_aufzaehlung(1.0, sigma, eps, imax)
    assert np.abs(tb["cons"] - o["cons"]).max() < 1e-12
    assert np.abs(tb["wish"] - o["wish"]).max() < 1e-12
    assert np.abs(tb["T"] - o["T"]).max() < 1e-12
    assert np.allclose(tb["T"].sum(axis=1), 1.0, atol=1e-12)


# --- unabhängige Ereignisstudie ------------------------------------------------------------------------------------------------------------------
def ereignis_unabhaengig(sigma, eps, q, delta, h, imax, W=30):
    lam = 1.0
    V, pol, _, _ = politikiteration(lam, h, sigma, eps, q, delta, imax)
    tb = tabellen_aufzaehlung(lam, sigma, eps, imax)
    n = imax + 1
    ia = np.arange(n)
    pi = np.array([1 - q, q])
    Pp = [tb["T"][pol[:, p]] for p in range(2)]
    buy = [(pol[:, p] - ia).astype(float) for p in range(2)]
    P_mix = pi[0] * Pp[0] + pi[1] * Pp[1]
    w, v = np.linalg.eig(P_mix.T)
    mu = np.real(v[:, np.argmin(np.abs(w - 1))])
    mu = mu / mu.sum()
    assert np.abs(mu @ P_mix - mu).max() < 1e-10

    def lauf(erstes):
        dist = mu.copy()
        f = dict(buy=[], wish=[], cons=[], spoil=[], stock=[float(dist @ ia)])
        for k in range(W + 1):
            zust = [(erstes, 1.0)] if k == 0 else [(0, pi[0]), (1, pi[1])]
            neu = np.zeros(n)
            acc = dict(buy=0.0, wish=0.0, cons=0.0, spoil=0.0)
            for p, g in zust:
                a = pol[:, p]
                acc["buy"] += g * float(dist @ buy[p])
                acc["wish"] += g * float(dist @ tb["wish"][a])
                acc["cons"] += g * float(dist @ tb["cons"][a])
                acc["spoil"] += g * float(dist @ (sigma * (a - tb["cons"][a])))
                neu += g * (dist @ Pp[p])
            for key in acc:
                f[key].append(acc[key])
            f["stock"].append(float(neu @ ia))
            dist = neu
        return {k: np.array(x) for k, x in f.items()}

    return lauf(1), lauf(0)


@pytest.mark.parametrize("sigma,eps,q,delta,h,imax", ZELLEN[:6])
def test_ereignisstudie_und_bilanz_gleich_unabhaengiger_rechnung(sigma, eps, q, delta, h, imax):
    m = M.loesen(1.0, h, sigma, eps, q, delta, imax)
    ev = M.ereignisstudie(m, 26)
    A, B = ereignis_unabhaengig(sigma, eps, q, delta, h, imax)
    U = A["buy"][0] - B["buy"][0]
    assert abs(U - ev["U"]) < 1e-9
    cum = np.cumsum(B["buy"][1:27] - A["buy"][1:27])
    assert np.abs(cum - ev["cum"]).max() < 1e-9
    # Bilanz aus den Flüssen: U − Minderkauf = Δ gedeckter Verbrauch + Δ Verderb + Δ Restbestand (Lager zu Beginn der Woche w + 1)
    for w in (3, 7, 25):
        links = float((A["buy"][: w + 1] - B["buy"][: w + 1]).sum())
        rechts = float((A["cons"][: w + 1] - B["cons"][: w + 1]).sum() + (A["spoil"][: w + 1] - B["spoil"][: w + 1]).sum() + A["stock"][w + 1] - B["stock"][w + 1])
        assert abs(links - rechts) < 1e-9
        z = M.zerlegung(dict(U=ev["U"], cum=ev["cum"], kum_wish=ev["kum"]["wish"], kum_short=ev["kum"]["short"], kum_cons=ev["kum"]["cons"], kum_spoil=ev["kum"]["spoil"],
                             kum_cash=ev["kum"]["cash"], kum_end=ev["kum_end"], kum_net=ev["kum_net"], kum_ersparnis=ev["kum_ersparnis"],
                             kum_ersparnis_abgezinst=ev["kum_ersparnis_abgezinst"]), w + 1)
        if ev["U"] > 1e-9:
            assert abs(z["mehrverbrauch"] - 100 * float((A["wish"][: w + 2] - B["wish"][: w + 2]).sum()) / ev["U"]) < 1e-6
            assert abs(sum(z.values()) - 100.0) < 1e-6
    assert ev["bilanz_fehler"] < 1e-12


def test_bilanzfehler_in_allen_zellen_der_ansichten():
    """Die Bilanz geht auf in den Zellen aus den Reglerbereichen (Ecken und Mitte) und mit Stückgrenze."""
    for sigma in (0.0, 0.15):
        for eps in (0.0, 1.0, 3.0):
            for delta, q, h in ((0.1, 0.05, 0.01), (0.5, 0.3, 0.3), (0.3, 0.15, 0.1)):
                mi, je = M.zelle(sigma, eps, q, delta)
                assert mi["bil"] < 1e-12, (sigma, eps, delta, q)
    mi, _ = M.zelle(0.0, 0.5, 0.05, 0.3, g=2, fahrt=0.1)
    assert mi["bil"] < 1e-12


# --- die 128 Zellen der Planungsrechnung --------------------------------------------------------------------------------------------------------------------
def test_128_zellen_der_planungsrechnung():
    zellen = json.loads((DATEN / "h8a_haupt.json").read_text(encoding="utf-8"))
    assert len(zellen) == 128
    tab = {}
    for z in zellen:
        key = (z["sigma"], z["eps"])
        tab.setdefault(key, M.tabellen(1.0, z["sigma"], z["eps"], 14))
        m = M.loesen(1.0, z["h"], z["sigma"], z["eps"], z["q"], z["delta"], 14, tab=tab[key])
        ev = M.ereignisstudie(m, 26)
        assert abs(ev["U"] - z["U"]) < 1e-9, z
        assert abs(ev["basis"] - z["base_rate"]) < 1e-9, z
        assert abs(float(ev["cum"][3]) - z["shift4"]) < 1e-9 and abs(float(ev["cum"][7]) - z["shift8"]) < 1e-9 and abs(float(ev["cum"][25]) - z["shift26"]) < 1e-9, z
        assert int(m["pol"][0, 1]) == z["maxstock_promo"], z


# --- gepaarte Simulation gegen die exakte Rechnung ---------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("sigma,eps,q,delta,h,imax", [ZELLEN[2], ZELLEN[3], ZELLEN[4], ZELLEN[5], ZELLEN[6]])
def test_gepaarte_simulation_im_band(sigma, eps, q, delta, h, imax):
    m = M.loesen(1.0, h, sigma, eps, q, delta, imax)
    out = S.gepaarte_simulation(m, C.PRUEF_WOCHEN, C.PRUEF_WIEDERHOLUNGEN, C.PRUEF_HAUSHALTE, 2026)
    for name in ("U", "V", "cons"):
        d = out[name]
        assert abs(d["simulation"] - d["exakt"]) <= 3.5 * max(d["se"], 1e-9) + 1e-9, (name, d)


def test_simulation_ist_reproduzierbar_und_vom_zufalls_seed_abhaengig():
    m = M.loesen(1.0, 0.03, 0.0, 0.0, 0.05, 0.3)
    a = S.gepaarte_simulation(m, 4, 8, 400, 7)
    b = S.gepaarte_simulation(m, 4, 8, 400, 7)
    c = S.gepaarte_simulation(m, 4, 8, 400, 8)
    assert a == b and a["U"]["simulation"] != c["U"]["simulation"]


# --- abgezinste Ereignisstudie gegen die Wertfunktion ---------------------------------------------------------------------------------------------
@pytest.mark.parametrize("sigma,eps,q,delta,h,imax", [ZELLEN[0], ZELLEN[2], ZELLEN[3], ZELLEN[4]])
def test_abgezinste_ersparnis_gleich_wertdifferenz(sigma, eps, q, delta, h, imax):
    m = M.loesen(1.0, h, sigma, eps, q, delta, imax)
    ev = M.ereignisstudie(m, 150)
    mu = ev["mu"]
    wert = float(mu @ (m["V"][:, 1] - m["V"][:, 0]))
    assert abs(float(ev["kum_ersparnis_abgezinst"][-1]) - wert) < 1e-7


# --- Großpackung ---------------------------------------------------------------------------------------------------------------------------------
def erwartet_verbraucht_faltung(m, lam, H):
    """E[min(m, D1 + S)]: D1 Bedarf des ersten Tages (Poisson, mindestens 1), S Bedarf der Tage 2 bis H (Poisson mit Mittel λ(H−1)); gültig für ε = 0."""
    d1 = np.arange(1, 400)
    w1 = poisson.pmf(d1, lam) / (1 - poisson.pmf(0, lam))
    s = np.arange(0, 800)
    ws = poisson.pmf(s, lam * (H - 1))
    gesamt = d1[:, None] + s[None, :]
    return float((w1[:, None] * ws[None, :] * np.minimum(m, gesamt)).sum())


@pytest.mark.parametrize("m", [1, 2, 5, 12, 24])
@pytest.mark.parametrize("lam,H", [(0.25, 14), (1.0, 2), (1.0, 7), (2.5, 30), (4.0, 3)])
def test_grosspackung_tag_fuer_tag_gleich_faltung(m, lam, H):
    assert abs(P.erwartet_verbraucht(m, lam, H) - erwartet_verbraucht_faltung(m, lam, H)) < 1e-9


def _simulation_packung(m, lam, H, eps, n, seed):
    rng = np.random.default_rng(seed)
    d1 = rng.poisson(lam, n)
    while (d1 == 0).any():
        zu = d1 == 0
        d1[zu] = rng.poisson(lam, int(zu.sum()))
    verbraucht = np.minimum(d1, m)
    rest = m - verbraucht
    for _ in range(H - 1):
        d = rng.poisson(lam * (1 + eps * rest / m))
        benutzt = np.minimum(d, rest)
        verbraucht = verbraucht + benutzt
        rest = rest - benutzt
    return float(verbraucht.mean()), float(verbraucht.std(ddof=1) / math.sqrt(n))


@pytest.mark.parametrize("m,lam,H,eps", [(12, 0.5, 14, 0.5), (12, 0.5, 14, 2.0), (4, 1.0, 7, 1.0), (24, 0.25, 30, 2.0), (6, 2.0, 5, 0.5)])
def test_grosspackung_mit_eps_gleich_unabhaengiger_simulation(m, lam, H, eps):
    exakt = P.erwartet_verbraucht(m, lam, H, eps)
    sim, se = _simulation_packung(m, lam, H, eps, 300000, 11)
    assert abs(sim - exakt) <= 4 * se + 1e-9


def test_mindestrabatt_eigenschaften():
    # der Mindestrabatt macht die Kosten je verbrauchter Einheit gleich
    for q, m, lam, H, eps in ((4, 12, 0.5, 14, 0.0), (1, 3, 2.25, 2, 0.0), (4, 12, 0.25, 14, 1.0)):
        r = P.mindestrabatt(q, m, lam, H, eps)
        kn, kg = P.kosten_je_einheit(q, m, lam, H, r, eps)
        assert abs(kn - kg) < 1e-12
        assert P.kosten_je_einheit(q, m, lam, H, r + 0.01, eps)[1] < kn < P.kosten_je_einheit(q, m, lam, H, r - 0.01, eps)[1]
    assert P.mindestrabatt(4, 4, 1.0, 7) == 0.0                         # gleiche Packung: kein Rabatt nötig
    assert P.mindestrabatt(4, 12, 1.0, 14) > P.mindestrabatt(4, 12, 1.0, 30) > 0       # längere Haltbarkeit: weniger Rabatt


# --- Stückgrenze ---------------------------------------------------------------------------------------------------------------------------------
def test_stueckgrenze_ohne_wirkung_wenn_grenze_nicht_bindet():
    """Eine Grenze ab der Lagergrenze (g = 14) ändert die Politik nicht; mit hartem g = 1 ist das Kaufziel höchstens Lager + 1."""
    ohne = M.loesen(1.0, 0.03, 0.0, 0.0, 0.05, 0.3)
    mit = M.loesen(1.0, 0.03, 0.0, 0.0, 0.05, 0.3, g=14, fahrt="hart")
    assert (ohne["pol"] == mit["pol"]).all()
    hart = M.loesen(1.0, 0.03, 0.0, 0.0, 0.05, 0.3, g=1, fahrt="hart")
    assert ((hart["pol"] - np.arange(15)[:, None]) <= 1).all()
    vorher = M.loesen(1.0, 0.03, 0.0, 0.0, 0.05, 0.3, g=2, fahrt=0.1)
    assert (vorher["V"] <= ohne["V"] + 1e-12).all()                      # Einschränkung kann den Nutzen nie erhöhen


def test_stueckgrenze_gegen_einzelrechnung():
    """Mit zusätzlichen Fahrten zu den Kosten f: ein Kauf von k Stück kostet Preis · k + f · (⌈k/g⌉ − 1); die Politik wählt unter allen Käufen das Maximum (Handrechnung)."""
    m = M.loesen(1.0, 0.03, 0.0, 0.0, 0.05, 0.3, g=2, fahrt=0.1)
    tb = m["tab"]
    n = 15
    W = m["r"] + C.BETA * (tb["T"] @ (m["V"] @ m["pp"]))
    for p in range(2):
        for i in range(n):
            werte = [-(m["preise"][p]) * (a - i) - 0.1 * max(math.ceil((a - i) / 2) - 1, 0) + W[a] for a in range(i, n)]
            assert abs(max(werte) - m["V"][i, p]) < 1e-9
