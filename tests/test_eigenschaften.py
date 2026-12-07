"""Eigenschaften an 20 bis 50 festen Zufallsinstanzen (Zufall: SplitMix64, fester Zufalls-Seed) und der Zweig-Test der Bilanz."""

import math

import numpy as np

import vzk_constants as C
import vzk_evaluation as ev
import vzk_model as M
import vzk_rng as R


def _zellen(n, seed, eps_max=2.0, sigma_max=0.15):
    gen = R.SplitMix64(seed)
    out = []
    for _ in range(n):
        out.append(dict(sigma=sigma_max * gen.random(), eps=eps_max * gen.random(), q=0.03 + 0.27 * gen.random(), delta=0.1 + 0.4 * gen.random(),
                        h=float(np.exp(np.log(0.01) + (np.log(0.3) - np.log(0.01)) * gen.random())), lam=0.5 + 1.5 * gen.random()))
    return out


def _ereignis(z, **kw):
    p = dict(z, **kw)
    m = M.loesen(p["lam"], p["h"], p["sigma"], p["eps"], p["q"], p["delta"])
    return m, M.ereignisstudie(m, 26)


def test_ohne_verderb_und_ohne_verbrauchsanstieg_sind_mehrverbrauch_und_verderb_null():
    for z in _zellen(20, 101):
        m, e = _ereignis(z, sigma=0.0, eps=0.0)
        assert abs(e["kum"]["wish"][26]) < 1e-9 and abs(e["kum"]["spoil"][26]) < 1e-12


def test_ohne_rabatt_gibt_es_keinen_mehrabsatz_und_keine_posten():
    for z in _zellen(20, 102):
        m, e = _ereignis(z, delta=0.0)
        assert abs(e["U"]) < 1e-9 and np.abs(e["cum"]).max() < 1e-9 and abs(e["kum_net"][26]) < 1e-9


def test_mehrabsatz_ist_nie_negativ_und_die_bilanz_geht_auf():
    for z in _zellen(50, 103):
        m, e = _ereignis(z)
        assert e["U"] >= -1e-12 and e["bilanz_fehler"] < 1e-11


def test_hoehere_lagerkosten_senken_das_kaufziel_bei_aktion_und_leerem_lager():
    for z in _zellen(20, 104, eps_max=1.0):
        ziele = [M.loesen(z["lam"], h, z["sigma"], z["eps"], z["q"], z["delta"])["pol"][0, 1] for h in C.HS_STANDARD]
        assert all(a >= b for a, b in zip(ziele, ziele[1:])), (z, ziele)


def test_das_kaufziel_bei_aktion_ist_nie_kleiner_als_bei_regulaerem_preis():
    for z in _zellen(20, 105):
        m = M.loesen(z["lam"], z["h"], z["sigma"], z["eps"], z["q"], z["delta"])
        assert (m["pol"][:, 1] >= m["pol"][:, 0]).all()


def test_stationaere_verteilung_ist_eine_verteilung_und_stationaer():
    for z in _zellen(20, 106):
        m = M.loesen(z["lam"], z["h"], z["sigma"], z["eps"], z["q"], z["delta"])
        mu = M.stationaer(m)
        P_mix = sum(m["pp"][p] * m["tab"]["T"][m["pol"][:, p]] for p in range(2))
        assert abs(mu.sum() - 1) < 1e-12 and (mu >= 0).all() and np.abs(mu @ P_mix - mu).max() < 1e-9


def test_jeder_posten_der_bilanz_weicht_in_mindestens_einer_zelle_von_null_ab():
    """Zweig-Test: Mehrverbrauch (ε > 0), Verderb (σ > 0), weniger Notkäufe, Restbestand (bei kurzem Horizont); bei 26 Wochen ist der Restbestand in diesen Zellen unter 0,01 %."""
    a = ev.aktion(ev.Haushaltsmodell(eps=1.0, sigma=0.1))
    z = a["zerl"]
    assert z["mehrverbrauch"] > 1 and z["verderb"] > 1 and z["notkaeufe"] > 1 and abs(z["rest"]) < 0.01
    standard = ev.aktion(ev.Haushaltsmodell())["mittel"]
    assert M.zerlegung(standard, 4)["rest"] > 10 and M.zerlegung(standard, 8)["rest"] > 1
    for eps in (0.0, 1.0):
        for sigma in (0.0, 0.1):
            for q in (0.05, 0.2):
                for delta in (0.1, 0.3, 0.5):
                    mi, _ = M.zelle(sigma, eps, q, delta)
                    if mi["U"] >= ev.MIN_U:
                        assert abs(M.zerlegung(mi, 26)["rest"]) < 0.01, (eps, sigma, q, delta)


def test_summe_der_posten_ist_100_prozent_ueber_viele_zellen_und_horizonte():
    for z in _zellen(20, 107):
        m, e = _ereignis(z)
        mi = dict(U=e["U"], cum=e["cum"], kum_wish=e["kum"]["wish"], kum_short=e["kum"]["short"], kum_cons=e["kum"]["cons"], kum_spoil=e["kum"]["spoil"],
                  kum_cash=e["kum"]["cash"], kum_end=e["kum_end"], kum_net=e["kum_net"], kum_ersparnis=e["kum_ersparnis"],
                  kum_ersparnis_abgezinst=e["kum_ersparnis_abgezinst"])
        if e["U"] >= ev.MIN_U:
            for w in (2, 8, 26):
                assert abs(sum(M.zerlegung(mi, w).values()) - 100.0) < 1e-6


def test_abbau_ist_in_den_ersten_wochen_nicht_kleiner_als_null_und_waechst_mit_dem_horizont_bei_festem_verbrauch():
    a = ev.aktion(ev.Haushaltsmodell())
    assert 0 < a["abbau"][4] < a["abbau"][8] < a["abbau"][26] < 100.0 + 1e-9
    assert all(math.isfinite(v) for v in a["abbau"].values())


def test_gewinn_der_filiale_ist_umsatz_minus_einstand_mal_nettomehrkauf():
    a = ev.aktion(ev.Haushaltsmodell())
    for c in C.EINSTAND_WERTE:
        g = ev.gewinn(a, c)
        assert abs(g["filiale"] - (g["umsatz"] - c * g["netto"])) < 1e-12 and abs(g["haushalt"] - a["hz"]["ersparnis"]) < 1e-12
    # höherer Einstandspreis, kleinerer Gewinn
    gewinne = [ev.gewinn(a, c)["filiale"] for c in C.EINSTAND_WERTE]
    assert a["hz"]["net"] > 0 and all(x > y for x, y in zip(gewinne, gewinne[1:]))
