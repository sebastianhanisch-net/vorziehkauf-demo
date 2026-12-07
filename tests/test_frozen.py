"""Gefrorene Tabellen (vzk_tab_*.json): Form, Zählungen und Stichproben, die mit dem Code der App neu gerechnet werden.

Die vollständige Neurechnung aller fünf Dateien (`python tools/vzk_make_tabellen.py --check`, rund vier Minuten) steht in der README; hier laufen die kleinen Dateien ganz
(Stückgrenze, Großpackung) und von den großen je eine Stichprobe."""

import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

import vzk_constants as C
import vzk_evaluation as ev
import vzk_frozen as F
import vzk_model as M
import vzk_rng as R
import vzk_store as ST
import vzk_tabellen as T

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import vzk_make_tabellen as MK  # noqa: E402


def test_alle_dateien_sind_da_und_gueltiges_json():
    for name, datei in C.DATEIEN.items():
        daten = json.loads((ROOT / datei).read_text(encoding="utf-8"))
        assert "parameter" in daten, name


def test_formen_der_tabellen():
    t = F.abbau_tabelle()
    assert len(t["raster"]) == 60 and len(t["schwelle"]) == 4 and len(t["lager16"]) == 16 and len(t["lager_breit"]) == 80 and len(t["gewinn"]) == 16
    assert all(len(z["reihe"]) == 33 for z in t["schwelle"])                                  # ε von 0 bis 8 in Schritten von 0,25
    assert len(F.zufall_tabelle()["maerkte"]) == 300
    f = F.filiale_tabelle()
    assert [s["key"] for s in f["szenarien"]] == ["basis", "eps1", "verderb", "haeufig"] and f["parameter"]["laeufe"] == C.LAEUFE_TABELLE == 20
    assert set(f["szenarien"][0]["regeln"]) == set(C.REGELN)
    g = F.grosspackung_tabelle()
    assert set(g["breiten"]) == {"schmal", "vormessung", "breit"} and all(b["faelle"] == 6000 and sum(k["faelle"] for k in b["klassen"]) == 6000 for b in g["breiten"].values())
    assert len(F.stueckgrenze_tabelle()["zeilen"]) == 2 * (1 + 4 * 4)


def test_keine_nan_und_keine_unendlichen_werte_in_den_dateien():
    def laufen(x, pfad=""):
        if isinstance(x, dict):
            for k, v in x.items():
                laufen(v, f"{pfad}/{k}")
        elif isinstance(x, list):
            for i, v in enumerate(x):
                laufen(v, f"{pfad}[{i}]")
        elif isinstance(x, float):
            assert math.isfinite(x), pfad

    for name in C.DATEIEN:
        laufen(json.loads((ROOT / C.DATEIEN[name]).read_text(encoding="utf-8")), name)


def test_stueckgrenze_vollstaendig_neu_gerechnet():
    assert not MK.unterschiede(json.loads((ROOT / C.DATEIEN["stueckgrenze"]).read_text(encoding="utf-8")), json.loads(json.dumps(T.tab_stueckgrenze())))


def test_grosspackung_vollstaendig_neu_gerechnet():
    assert not MK.unterschiede(json.loads((ROOT / C.DATEIEN["grosspackung"]).read_text(encoding="utf-8")), json.loads(json.dumps(T.tab_grosspackung())))


def test_raster_zeilen_gleich_live_rechnung():
    for sigma, q, delta, eps in ((0.0, 0.05, 0.3, 1.0), (0.1, 0.2, 0.5, 2.0), (0.0, 0.2, 0.1, 0.25)):
        z = F.raster_zeile(sigma, q, delta, eps)
        a = ev.aktion(ev.Haushaltsmodell(delta=delta, q=q, sigma=sigma, eps=eps))
        assert abs(z["U"] - a["U"]) < 1e-9 and abs(z["abbau26"] - a["abbau"][26]) < 1e-7 and abs(z["verschiebung"] - a["zerl"]["verschiebung"]) < 1e-7


def test_schwelle_und_gewinn_zeilen_gleich_live_rechnung():
    z = F.abbau_tabelle()["schwelle"][1]
    for eps, abbau, U in z["reihe"][::8]:
        mi, _ = M.zelle(z["sigma"], eps, z["q"], z["delta"])
        assert abs(mi["U"] - U) < 1e-9
        if abbau is None:
            assert M.abbau(mi, 26) != M.abbau(mi, 26)                      # nan: kein Mehrabsatz
        else:
            assert abs(M.abbau(mi, 26) - abbau) < 1e-7
    zeile = F.abbau_tabelle()["gewinn"][6]
    a = ev.aktion(ev.Haushaltsmodell(delta=zeile["delta"], sigma=zeile["sigma"], eps=zeile["eps"]))
    g = ev.gewinn(a, 0.5)
    assert abs(g["haushalt"] - zeile["ersparnis"]) < 1e-9 and abs(g["filiale"] - F.gewinn_zeilen(0.5)[6]["filiale"]) < 1e-9


def test_zufallsmaerkte_gleich_neuer_ziehung_mit_demselben_zufalls_seed():
    gen = R.SplitMix64(T.ZUFALL_SEED)
    for i in range(6):
        mk = T.zufall_markt(gen)
        mi, _ = M.zelle(mk["sigma"], mk["eps"], mk["q"], mk["delta"], lam=mk["lam"], hs=mk["hs"])
        fest = F.zufall_tabelle()["maerkte"][i]
        assert all(abs(mk[k] - fest[k]) < 1e-12 for k in ("sigma", "q", "delta", "eps", "lam")) and abs(mi["U"] - fest["U"]) < 1e-9
        assert abs(M.abbau(mi, 26) - fest["abbau26"]) < 1e-7


@pytest.mark.parametrize("key", ["basis", "eps1"])
def test_filiale_stichprobe_gleich_neuer_rechnung(key):
    s = F.filiale_szenario(key)
    mods = ST.modelle(s["sigma"], s["eps"], s["q"], s["delta"])
    rmse, boden = [], []
    for seed in C.SEEDS_BEWERTUNG[:3]:
        d, pr = ST.simulieren(mods, seed, True)
        d0, pr0 = ST.simulieren(mods, seed, False)
        rmse.append(ST.rmse_prozent(d, ST.prognose("ma52", d, pr)))
        boden.append(ST.rmse_prozent(d0, ST.prognose("ma52", d0, pr0)))
    mittel_alle = s["regeln"]["ma52"]["rmse"]
    # die ersten drei Läufe liegen in der Streuung der 20 Läufe des gefrorenen Mittels (Standardfehler · √20 · 4 als großzügiges Band)
    assert abs(np.mean(rmse) - mittel_alle[0]) < 4 * mittel_alle[1] * math.sqrt(20) / math.sqrt(3)
    assert abs(np.mean(boden) - s["regeln"]["ma52"]["boden"][0]) < 4 * s["regeln"]["ma52"]["boden"][1] * math.sqrt(20) / math.sqrt(3) + 1e-9


def test_make_skript_vergleicht_mit_toleranz():
    assert MK.unterschiede({"a": 1.0, "b": [1, 2]}, {"a": 1.0 + 1e-9, "b": [1, 2]}) == []
    assert MK.unterschiede({"a": 1.0}, {"a": 1.1}) and MK.unterschiede({"a": [1]}, {"a": [1, 2]}) and MK.unterschiede({"a": 1}, {"b": 1})


def test_make_skript_laeuft_als_programm_mit_pruefung_der_kleinen_datei():
    py = sys.executable
    r = subprocess.run([py, "-X", "utf8", str(ROOT / "tools" / "vzk_make_tabellen.py"), "--check", "stueckgrenze"], capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=300)
    assert r.returncode == 0 and "stueckgrenze: gleich" in r.stdout, r.stdout + r.stderr
