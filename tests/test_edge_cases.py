"""Randfälle, an denen Kernroutinen erfahrungsgemäß brechen (DEMO-PLAYBOOK §12): ε an der Obergrenze, U unter 0,05, σ = 0, q = 0, Lagergrenzen, Regler-Grenzen, ungültiger Permalink,
Gleichstand, Filiale ohne Käufe bei regulärem Preis."""

import math

import numpy as np
from streamlit.testing.v1 import AppTest

import vzk_constants as C
import vzk_evaluation as ev
import vzk_model as M
import vzk_store as ST

APP = str(__import__("pathlib").Path(__file__).resolve().parent.parent / "app.py")


def test_eps_an_der_obergrenze_hat_endliche_werte_und_eine_bilanz_von_100_prozent():
    for sigma in (0.0, 0.15):
        a = ev.aktion(ev.Haushaltsmodell(eps=max(C.EPS_WERTE), sigma=sigma))
        assert math.isfinite(a["U"]) and a["U"] >= 0 and a["mittel"]["bil"] < 1e-12
        if a["U"] >= ev.MIN_U:
            assert abs(sum(a["zerl"].values()) - 100.0) < 1e-6


def test_ohne_mehrabsatz_ist_der_anteil_nicht_definiert_und_der_text_sagt_es():
    a = ev.aktion(ev.Haushaltsmodell(mischung="hoch", delta=0.1))
    assert abs(a["U"]) < ev.MIN_U
    assert all(math.isnan(v) for v in a["zerl"].values()) and math.isnan(a["abbau"][26])
    for verdikt in (ev.verdict_loch(a), ev.kern_loch(a), ev.kern_rest(a)):
        assert "nan" not in verdikt[1].lower()
    assert "praktisch keinen Mehrabsatz" in ev.verdict_loch(a)[1]


def test_sigma_null_und_eps_null_geben_exakt_null_fuer_verderb_und_mehrverbrauch():
    a = ev.aktion(ev.Haushaltsmodell())
    assert abs(a["zerl"]["verderb"]) < 1e-12 and abs(a["zerl"]["mehrverbrauch"]) < 1e-9
    assert ev.prozent(a["zerl"]["mehrverbrauch"]) == "0,0 %"                       # kein „−0,0 %“ aus Rundungsrauschen


def test_q_null_wird_nicht_angeboten_aber_die_rechnung_bleibt_definiert():
    assert min(C.Q_WERTE) > 0
    m = M.loesen(1.0, 0.03, 0.0, 0.0, 0.0, 0.3)
    ev_ = M.ereignisstudie(m, 12)
    assert math.isfinite(ev_["U"]) and ev_["bilanz_fehler"] < 1e-12


def test_lagergrenzen():
    for imax in C.LAGER_WERTE:
        mi, je = M.zelle(0.0, 0.0, 0.05, 0.3, imax=imax)
        assert all(p["kaufziel"] <= imax for p in je) and mi["bil"] < 1e-12
    klein = M.zelle(0.0, 0.0, 0.05, 0.3, imax=7)[0]["U"]
    gross = M.zelle(0.0, 0.0, 0.05, 0.3, imax=28)[0]["U"]
    assert klein < gross + 1e-12                                                # mehr Platz kann den Mehrabsatz nicht verkleinern


def test_regler_grenzen_geben_ergebnisse_ohne_nan():
    for delta in (min(C.DELTA_WERTE), max(C.DELTA_WERTE)):
        for q in (min(C.Q_WERTE), max(C.Q_WERTE)):
            a = ev.aktion(ev.Haushaltsmodell(delta=delta, q=q))
            assert math.isfinite(a["U"]) and a["U"] >= 0 and a["basis"] > 0


def test_gleichstand_waehlt_das_kleinste_kaufziel():
    """Aktionspreis gleich regulärem Preis (δ = 0): beide Preiszustände haben dieselbe Politik, und bei jedem Lager ist das gewählte Ziel das kleinste unter den gleich guten."""
    m = M.loesen(1.0, 0.03, 0.0, 0.0, 0.2, 0.0)
    assert (m["pol"][:, 0] == m["pol"][:, 1]).all()
    n = m["imax"] + 1
    W = m["r"] + C.BETA * (m["tab"]["T"] @ (m["V"] @ m["pp"]))
    for i in range(n):
        werte = np.array([-(a - i) + W[a] for a in range(i, n)])
        erstes = int(np.argmax(werte >= werte.max() - 1e-9)) + i
        assert m["pol"][i, 0] == erstes


def test_filiale_ohne_aktionen_hat_gleiche_zahlen_mit_und_ohne():
    mods = ST.modelle(0.0, 0.0, 0.0, 0.3)
    r = ST.lauf("ma4", 0.0, 0.0, 0.0, 0.3, 5, mods)
    assert r["rmse"] == r["boden"] and r["verh1"] == r["verh1_ohne"] and r["aktionswochen"] == 0


def test_filiale_ohne_kaeufe_bei_regulaerem_preis_hat_keinen_boden():
    r = ST.lauf("ma4", 0.15, 3.0, 0.3, 0.5, 2026)
    assert math.isnan(r["boden"]) and r["mittel_ohne"] == 0.0
    text = ev.verdict_filiale(r, 2026, 3.0)[1]
    assert "kein Haushalt im Laden" in text and "nan" not in text.lower()


def test_gleicher_zufalls_seed_gleiche_zahlen_anderer_seed_andere():
    mods = ST.modelle(0.0, 0.0, 0.1, 0.3)
    a, b, c = (ST.lauf("ma52", 0.0, 0.0, 0.1, 0.3, s, mods) for s in (11, 11, 12))
    assert a["rmse"] == b["rmse"] and np.array_equal(a["d"], b["d"]) and a["rmse"] != c["rmse"]


def test_ungueltiger_permalink_faellt_auf_die_voreinstellung_zurueck():
    at = AppTest.from_file(APP, default_timeout=300)
    for k, v in (("ansicht", "xyz"), ("eps", "7"), ("typen", "zzz"), ("delta", "abc"), ("lager", "99"), ("seed", "-1"), ("cap_fahrt", "gratis")):
        at.query_params[k] = v
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    s = at.session_state
    assert s["vzk_ansicht"] == "aktion" and s["eps_select"] == 0.0 and s["mischung_select"] == "alle" and s["delta_select"] == 0.3
    assert s["lager_select"] == C.LAGER_STANDARD and s["seed_input"] == 0 and s["cap_fahrt_select"] == "hart"


def test_packung_mit_extremwerten_ist_endlich():
    for p in (ev.Packung(lam=0.1, H=2, q=6, faktor=4, rabatt=0.5, eps=2.0), ev.Packung(lam=4.0, H=60, q=1, faktor=2, rabatt=0.0, eps=0.0)):
        e = ev.packung(p)
        assert all(math.isfinite(e[k]) for k in ("rstar", "kosten_normal", "kosten_gross", "rel"))
        assert 0 <= e["verschwendung_normal"] <= 1 and 0 <= e["verschwendung_gross"] <= 1


def test_stueckgrenze_ab_der_lagergrenze_aendert_nichts():
    hm = ev.Haushaltsmodell()
    s = ev.stueckgrenze(hm, C.LAGER_STANDARD, "hart")
    assert abs(s["U"] - s["U_basis"]) < 1e-12 and abs(s["abbau"] - s["abbau_basis"]) < 1e-9


def test_nur_eine_haushaltstyp_auswahl_ohne_nullgewichte():
    for mischung in C.TYP_MISCHUNGEN:
        w = M.gewichte(mischung)
        assert abs(w.sum() - 1) < 1e-12 and (w >= 0).all()
        a = ev.aktion(ev.Haushaltsmodell(mischung=mischung))
        assert len(a["je_typ"]) == int((w > 0).sum())
