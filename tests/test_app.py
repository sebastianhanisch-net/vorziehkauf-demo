"""End-to-end Smoke-Test via Streamlits AppTest: lädt app.py in jeder Ansicht, klickt jeden Button, fährt jeden Regler an seine Grenzen und prüft, dass kein Python-Fehler
auftritt (insbesondere StreamlitDuplicateElementId bei mehreren Diagrammen ohne key= und StreamlitAPIException bei Reglern mit berechneten Grenzen). Dazu der
Worst-Case: alle Regler am Maximum der Rechenzeit."""

import os
import time

import pytest
from streamlit.testing.v1 import AppTest

import vzk_constants as C
import vzk_presets as P

APP_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app.py")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "300"))


def _app(ansicht="aktion", **werte) -> AppTest:
    at = AppTest.from_file(APP_PATH, default_timeout=TIMEOUT)
    at.query_params["ansicht"] = ansicht
    for k, v in werte.items():
        at.query_params[k] = str(v)
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    return at


@pytest.mark.parametrize("ansicht", C.ANSICHTEN)
def test_jede_ansicht_laedt_und_zeigt_ihre_bausteine(ansicht):
    at = _app(ansicht)
    assert at.session_state["vzk_ansicht"] == ansicht
    assert len(at.get("plotly_chart")) >= 1 and len(at.metric) >= 3
    assert any(m.value for m in at.info)
    assert any("Kernfragen" in m.value for m in at.markdown)


@pytest.mark.parametrize("ansicht", C.ANSICHTEN)
def test_jeder_regler_an_seinen_grenzen(ansicht):
    at = _app(ansicht)
    regler = [(w.key, "select_slider") for w in at.sidebar.select_slider] + [(w.key, "slider") for w in at.sidebar.slider] + \
             [(w.key, "selectbox") for w in at.sidebar.selectbox] + [(w.key, "number_input") for w in at.sidebar.number_input]
    assert regler
    for key, art in regler:
        spec = P.SETTING_SPECS[key]
        for rand in ("min", "max"):
            a = _app(ansicht)
            w = getattr(a.sidebar, art)(key=key)
            if spec.choices is not None:
                wert = spec.choices[0] if rand == "min" else spec.choices[-1]
            else:
                wert = spec.lo if rand == "min" else spec.hi
            w.set_value(wert).run()
            assert not a.exception, (key, rand, [str(e) for e in a.exception])


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_jedes_preset_laeuft_ohne_fehler(name):
    at = _app()
    at.sidebar.button(key=f"preset_{name}").click().run()
    assert not at.exception, [str(e) for e in at.exception]


def test_worst_case_aktion_alle_regler_am_maximum_der_rechenzeit():
    """Lagergrenze 28, ε = 3, Verderb 0,15, q 0,3, δ 0,5, alle vier Typen: Ansicht, Zerlegung für fünf ε-Werte, Kernfragen, Prüfsimulation."""
    t0 = time.time()
    at = _app("aktion", lager=28, eps=3.0, sigma=0.15, q=0.3, delta=0.5)
    at.button(key="exakt_start").click().run()
    assert not at.exception, [str(e) for e in at.exception]
    assert time.time() - t0 < 240


def test_worst_case_filiale_kalender_und_hohes_eps():
    t0 = time.time()
    at = _app("filiale", regel="kal", eps=3.0, sigma=0.15, q=0.3, delta=0.5)
    assert not at.exception and time.time() - t0 < 240


def test_worst_case_grosspackung_laengste_haltbarkeit_und_groesste_packung():
    t0 = time.time()
    at = _app("grosspackung", pk_h=60, pk_lam=4.0, pk_q=6, pk_faktor=4, pk_eps=2.0, pk_rabatt=0.5)
    assert not at.exception and time.time() - t0 < 120


def test_ohne_mehrabsatz_gibt_es_keine_anteile():
    """Typen mit hohen Lagerkosten nutzen eine Aktion von 10 % nicht: U ist 0, die App nennt keine Prozentzahl für den Abbau (Nenner null) und zeigt „–“."""
    at = _app("aktion", typen="hoch", delta=0.1)
    texte = " ".join(m.value for m in at.info)
    assert "praktisch keinen Mehrabsatz" in texte and "Ein Abbau in Prozent von U wird nicht gezeigt" in texte
    assert [m.value for m in at.metric if m.label.startswith("Abbau nach")] == ["–", "–", "–"]
    assert not any("nan" in m.value.lower() for m in at.metric)
